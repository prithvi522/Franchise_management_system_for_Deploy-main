# Hostinger deployment guide

## Hosting requirement

Use a Hostinger **VPS**. The project needs a long-running Django/Gunicorn service and PostgreSQL; Hostinger's shared Web and Cloud hosting plans do not support the Django/PostgreSQL stack required here. The exact VPS SKU is intentionally left open because the account plan and expected workload are not known yet. Production domain names are placeholders below.

Hostinger's current references: [supported frameworks](https://www.hostinger.com/support/which-programming-languages-and-frameworks-are-supported-at-hostinger/), [supported databases](https://www.hostinger.com/support/which-databases-and-data-tools-are-supported-at-hostinger/), and [self-managed VPS details](https://www.hostinger.com/support/8852150-what-is-a-self-managed-vps-at-hostinger/). Hostinger currently documents VPS outbound connectivity as open except ports 0 and 25; see [supported connectivity](https://www.hostinger.com/support/which-web-standards-and-connectivity-features-are-supported-at-hostinger/). Gmail SMTP STARTTLS uses port 587 per [Google's SMTP guidance](https://developers.google.com/workspace/gmail/imap/imap-smtp). Google App Password requirements are documented [here](https://support.google.com/accounts/answer/185833).

Keep these values separate until the domains are selected:

- `FRONTEND_DOMAIN_PLACEHOLDER`: public React application origin.
- `BACKEND_DOMAIN_PLACEHOLDER`: public Django API origin.
- `YOUR_VPS_IP`: Hostinger VPS public address.

Do not configure production DNS or deploy until these are replaced with the real domain and VPS values.

## Architecture

- Ubuntu VPS, Nginx, and TLS certificates.
- React production files served by Nginx from `frontend/shorat-connect/dist`.
- Django served by Gunicorn on `127.0.0.1:8000`, managed by systemd.
- PostgreSQL available only on the VPS loopback interface unless a separate managed database is deliberately chosen.
- Django static files collected to `backend/staticfiles`; user uploads stored in a persistent directory outside the release checkout.
- Gmail SMTP over STARTTLS on port 587.

## 1. Prepare the VPS

Install an Ubuntu LTS image from the Hostinger VPS panel, then connect as a sudo-capable user. Update packages and install the runtime packages:

```bash
sudo apt update
sudo apt upgrade
sudo apt install -y git nginx postgresql postgresql-contrib python3 python3-venv python3-pip build-essential libpq-dev nodejs npm certbot python3-certbot-nginx
```

Create a dedicated application account and checkout directory. Use the approved feature branch or reviewed release commit; do not deploy an unreviewed working tree.

```bash
sudo adduser --system --group --home /opt/franchise-app franchiseapp
sudo mkdir -p /opt/franchise-app /var/lib/franchise-app/media
sudo chown -R franchiseapp:franchiseapp /opt/franchise-app /var/lib/franchise-app
```

Clone the reviewed code into `/opt/franchise-app` as `franchiseapp`. Create the Python virtual environment and install the pinned dependencies:

```bash
cd /opt/franchise-app/backend
sudo -u franchiseapp python3 -m venv venv
sudo -u franchiseapp ./venv/bin/pip install --upgrade pip
sudo -u franchiseapp ./venv/bin/pip install -r requirements.txt
```

Install Node 20 or newer if the Ubuntu package is older than the CI version, then use `npm ci` for the frontend dependencies.

## 2. Create PostgreSQL database

Keep PostgreSQL bound to localhost. Create a dedicated database and least-privilege application role from the PostgreSQL prompt. Use a generated password and do not put it in shell history or this guide.

```bash
sudo -u postgres psql
```

At the `psql` prompt, replace the placeholders and enter:

```sql
CREATE ROLE DB_USER LOGIN;
\password DB_USER
CREATE DATABASE DB_NAME OWNER DB_USER;
\q
```

Enter the generated password only at PostgreSQL's interactive password prompt.

Set `DATABASE_URL` to the local PostgreSQL URL in the backend environment. URL-encode special characters in the database username/password. The application rejects SQLite when `DJANGO_DEBUG=False`; local development still uses SQLite when `DJANGO_DEBUG=True` and `DATABASE_URL` is blank.

## 3. Configure backend secrets

Create `/opt/franchise-app/backend/.env` using the names in [`backend/.env.production.example`](backend/.env.production.example). Replace all placeholders, set permissions, and do not copy the sample placeholder secret into production:

```bash
sudo -u franchiseapp cp /opt/franchise-app/backend/.env.production.example /opt/franchise-app/backend/.env
sudo chmod 600 /opt/franchise-app/backend/.env
```

Set these exact Gmail values:

```ini
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_USE_SSL=False
EMAIL_TIMEOUT=30
EMAIL_HOST_USER=shoratinnovations@gmail.com
EMAIL_HOST_PASSWORD=<Google App Password>
DEFAULT_FROM_EMAIL=shoratinnovations@gmail.com
SERVER_EMAIL=shoratinnovations@gmail.com
```

Create a Google App Password for `shoratinnovations@gmail.com` after enabling two-step verification. Do not use the account's normal password. Store it only in the backend environment file or a secret manager. Never create a frontend variable named `VITE_EMAIL_HOST_PASSWORD` or expose any SMTP value to the browser.

Set the remaining backend values:

```ini
DJANGO_DEBUG=False
SECRET_KEY=<fresh randomly generated Django secret>
ALLOWED_HOSTS=BACKEND_DOMAIN_PLACEHOLDER
CORS_ALLOWED_ORIGINS=https://FRONTEND_DOMAIN_PLACEHOLDER
CSRF_TRUSTED_ORIGINS=https://FRONTEND_DOMAIN_PLACEHOLDER,https://BACKEND_DOMAIN_PLACEHOLDER
DATABASE_URL=postgresql://DB_USER:DB_PASSWORD@127.0.0.1:5432/DB_NAME
DB_CONN_MAX_AGE=60
FRONTEND_URL=https://FRONTEND_DOMAIN_PLACEHOLDER
PASSWORD_RESET_URL=https://FRONTEND_DOMAIN_PLACEHOLDER/reset-password
SUPPORT_EMAIL=shoratinnovations@gmail.com
SECURE_SSL_REDIRECT=True
SECURE_HSTS_SECONDS=31536000
```

`ALLOWED_HOSTS` contains hostnames only, without `https://`. CORS and CSRF values contain full origins. The source has no production domain defaults; the placeholders must be replaced.

## 4. Configure the systemd backend service

Create `/etc/systemd/system/franchise-app.service`:

```ini
[Unit]
Description=Franchise Management Django API
After=network.target postgresql.service
Requires=postgresql.service

[Service]
User=franchiseapp
Group=franchiseapp
WorkingDirectory=/opt/franchise-app/backend
EnvironmentFile=/opt/franchise-app/backend/.env
ExecStart=/opt/franchise-app/backend/venv/bin/gunicorn backend_project.wsgi:application --bind 127.0.0.1:8000 --workers 2 --timeout 120
Restart=on-failure
RestartSec=5
PrivateTmp=true
ProtectSystem=full
ReadWritePaths=/opt/franchise-app/backend/staticfiles /var/lib/franchise-app/media

[Install]
WantedBy=multi-user.target
```

Ensure `MEDIA_ROOT=/var/lib/franchise-app/media` is set in the backend environment. Then check configuration and migration plan before applying any migration:

```bash
cd /opt/franchise-app/backend
sudo -u franchiseapp ./venv/bin/python manage.py check
sudo -u franchiseapp ./venv/bin/python manage.py makemigrations --check --dry-run
sudo -u franchiseapp ./venv/bin/python manage.py migrate --plan
```

Before `migrate`, take a PostgreSQL backup and confirm the plan. Apply migrations during a planned deployment window:

```bash
sudo install -d -o postgres -g postgres -m 700 /var/backups/franchise-app
sudo -u postgres pg_dump -Fc -f /var/backups/franchise-app/before-release.dump DB_NAME
sudo -u franchiseapp ./venv/bin/python manage.py migrate --noinput
sudo -u franchiseapp ./venv/bin/python manage.py collectstatic --noinput
sudo systemctl daemon-reload
sudo systemctl enable --now franchise-app
sudo systemctl restart franchise-app
sudo systemctl status franchise-app
```

The backup path should be owned by a protected backup account and copied off the VPS according to the chosen retention policy. Confirm an actual restore in staging before relying on a backup. This guide does not run any migration on a live database.

## 5. Configure Nginx and TLS

Create separate Nginx server blocks for the frontend and backend domains. Basic HTTP blocks before Certbot can look like this:

```nginx
server {
    listen 80;
    server_name FRONTEND_DOMAIN_PLACEHOLDER;
    root /var/www/franchise-frontend;
    index index.html;
    location / { try_files $uri $uri/ /index.html; }
}

server {
    listen 80;
    server_name BACKEND_DOMAIN_PLACEHOLDER;
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    location /media/ { alias /var/lib/franchise-app/media/; }
}
```

The frontend block serves the Vite `dist` directory and falls back to `index.html` for React routes. The backend block proxies the API and Django admin to Gunicorn. Django's WhiteNoise middleware serves collected static files. The Django settings trust `X-Forwarded-Proto` for HTTPS detection.

Point both DNS records at `YOUR_VPS_IP`. Open inbound TCP ports 22, 80, and 443 in the Hostinger firewall and UFW; keep PostgreSQL and Gunicorn bound to localhost. After DNS resolves, obtain certificates:

```bash
sudo certbot --nginx -d FRONTEND_DOMAIN_PLACEHOLDER
sudo certbot --nginx -d BACKEND_DOMAIN_PLACEHOLDER
```

Use HTTPS for both origins. The app enables HSTS in production, so do not turn it on until both hostnames and every covered subdomain are served over HTTPS.

## 6. Build and publish the frontend

The frontend needs only the public API origin. Build it with the real backend URL and copy the generated `dist` directory to the Nginx frontend root:

```bash
cd /opt/franchise-app/frontend/shorat-connect
npm ci
VITE_API_URL=https://BACKEND_DOMAIN_PLACEHOLDER npm run build
sudo mkdir -p /var/www/franchise-frontend
sudo rsync -a --delete dist/ /var/www/franchise-frontend/
```

Do not put SMTP credentials, `SECRET_KEY`, or `DATABASE_URL` into the frontend build environment. `.env.production.example` contains only `VITE_API_URL`.

## 7. Verify Gmail SMTP from staging

Hostinger documents outbound connectivity on VPS plans except ports 0 and 25; Gmail STARTTLS uses port 587. Check network reachability without displaying secrets:

```bash
nc -vz smtp.gmail.com 587
```

Then use the staging procedure in [`EMAIL_DELIVERY_DIAGNOSIS.md`](EMAIL_DELIVERY_DIAGNOSIS.md). A successful API status means Gmail's SMTP server accepted the message, not that the message reached the inbox. Check spam and the sender account's delivery notices as well.

## 8. Health and rollback

- Verify `https://BACKEND_DOMAIN_PLACEHOLDER/api/health/` returns `{"status":"ok"}`.
- Verify the frontend login page loads, CORS permits the frontend origin, and sign-in uses the API domain.
- Confirm that creating staff with email unchecked returns `not_requested` and sends nothing.
- Confirm a staging email with the box checked returns `sent`, then verify the actual inbox and forced first-login password change.
- Review `journalctl -u franchise-app` and Nginx logs for service errors. Do not paste environment files into issue reports.
- Keep the previous reviewed code release and the pre-release PostgreSQL backup available. Roll back code only after checking migration compatibility; restoring a database backup is a separate, data-affecting recovery action.

The existing `backend/Procfile` is a legacy Render startup file. Hostinger uses the systemd service above, so it does not run migrations automatically on every Gunicorn restart.
