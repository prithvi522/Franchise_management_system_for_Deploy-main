# Environment reference

The Hostinger production procedure is in [`DEPLOYMENT_HOSTINGER.md`](DEPLOYMENT_HOSTINGER.md). Use a VPS for Django and PostgreSQL; this system is not configured for Hostinger shared Web/Cloud hosting.

## Local development

Copy `backend/.env.example` to `backend/.env` for backend settings. A root `.env` file remains supported as a fallback for existing local setups and contains a local Vite API URL. Django settings prefer `backend/.env` when both files define the same value.

Local backend defaults use `DJANGO_DEBUG=True` and SQLite when `DATABASE_URL` is empty. SMTP remains optional until an admin selects the staff credentials email checkbox. If testing email locally, use a Google App Password in `EMAIL_HOST_PASSWORD` and keep the file ignored by Git.

### First administrator on a fresh database

A freshly migrated database has no login accounts. Create the first admin with the existing bootstrap command. In PowerShell, from `backend/`:

```powershell
$env:BOOTSTRAP_ADMIN_EMAIL = Read-Host "Admin login email"
$adminPassword = Read-Host -AsSecureString "New admin password"
$env:BOOTSTRAP_ADMIN_PASSWORD = [System.Net.NetworkCredential]::new("", $adminPassword).Password
.\venv\Scripts\python.exe manage.py bootstrap_admin
Remove-Item Env:BOOTSTRAP_ADMIN_EMAIL, Env:BOOTSTRAP_ADMIN_PASSWORD
```

The command creates the account or resets the password for an existing matching email. Choose the intended admin login email before running it.

## Production

Use `backend/.env.production.example` as the backend-only variable reference and `.env.production.example` for the public frontend `VITE_API_URL`. Replace all domain and database placeholders before building or starting services.

```ini
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_USE_SSL=False
EMAIL_TIMEOUT=30
EMAIL_HOST_USER=shoratinnovations@gmail.com
EMAIL_HOST_PASSWORD=<Google App Password; backend secret>
DEFAULT_FROM_EMAIL=shoratinnovations@gmail.com
SERVER_EMAIL=shoratinnovations@gmail.com
PASSWORD_RESET_TIMEOUT=86400
```

The App Password belongs only in the backend runtime environment. The frontend receives only the backend API origin. Production requires `DJANGO_DEBUG=False`, a unique `SECRET_KEY`, explicit `ALLOWED_HOSTS`, CORS/CSRF origins, and a PostgreSQL `DATABASE_URL`. Render Free web services block outbound SMTP on ports 465 and 587; use a paid instance for Gmail SMTP, or an email provider's HTTPS API.

`backend/Procfile` remains for the earlier Render configuration. Hostinger uses the systemd process described in the Hostinger guide; apply migrations only after reviewing the plan and taking a database backup.
