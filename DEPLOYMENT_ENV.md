# Render deployment and optional staff email

## Admin staff credentials email

The Admin → Staff Management form has an optional **Send login credentials by email** checkbox.

- Unchecked (default): staff account is created; no email is sent.
- Checked: the API emails the staff member's login email, initial password, role, and franchise from `shoratinnovations@gmail.com`.
- SMTP delivery is attempted after the staff account commits. A delivery failure does not remove the account. The API returns `credentials_email_status: "failed"` with a safe `credentials_email_error_code`; the UI displays a matching administrator message.
- `credentials_email_status` is `not_requested`, `sent`, or `failed`. `sent` means Django's configured SMTP backend accepted the message; it does not guarantee inbox placement.
- Only administrators can request credential emails. The option is unchecked by default.
- The email contains the initial password in plain text. Use a unique initial password and instruct the staff member to change it immediately after first sign-in. Do not reuse an admin or personal password. The application currently advises a password change but does not yet enforce a first-login password reset.

### Gmail SMTP setup

1. Sign in to the Google account `shoratinnovations@gmail.com`.
2. Enable 2-Step Verification for that Google account.
3. Create a Google **App Password** for this application (if the account/Workspace policy permits App Passwords).
4. In Render, open the backend Web Service → Environment and add:

```ini
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_USE_SSL=False
EMAIL_TIMEOUT=20
EMAIL_HOST_USER=shoratinnovations@gmail.com
EMAIL_HOST_PASSWORD=<Google App Password; backend secret>
DEFAULT_FROM_EMAIL=shoratinnovations@gmail.com
```

Enter the App Password only in the backend service's secret environment field. Do not use the Gmail account's normal password, and do not add any of these values to `VITE_*` frontend variables.

| Variable | Value |
|---|---|
| `EMAIL_HOST` | `smtp.gmail.com` |
| `EMAIL_PORT` | `587` |
| `EMAIL_USE_TLS` | `True` |
| `EMAIL_USE_SSL` | `False` |
| `EMAIL_HOST_USER` | `shoratinnovations@gmail.com` |
| `EMAIL_HOST_PASSWORD` | The Google App Password (secret; do not commit it) |
| `DEFAULT_FROM_EMAIL` | `shoratinnovations@gmail.com` |
| `EMAIL_TIMEOUT` | `20` |

Do not put the Gmail account password or App Password in source code, GitHub, screenshots, or frontend variables. The SMTP secret belongs only in the backend service's environment.

**Render plan requirement:** Render Free web services block outbound SMTP ports `25`, `465`, and `587`. A Free service using Gmail SMTP on port `587` will generally time out even when the Google App Password is correct. Direct Gmail SMTP therefore requires a paid Render compute plan. The required sender and Gmail SMTP settings remain unchanged.

This repository does not contain a `render.yaml`; set these values in the Render backend Web Service environment. The existing `backend/Procfile` migrates the configured PostgreSQL database before starting Gunicorn and is unchanged by the mail fix.

If the sender is changed later, update `EMAIL_HOST_USER` and `DEFAULT_FROM_EMAIL` together and verify the mailbox is authorized to send through Gmail SMTP.

## Database configuration

The Django settings use:

- SQLite only for local development when `DJANGO_DEBUG=True` and `DATABASE_URL` is absent.
- PostgreSQL for production. Production startup now fails clearly if `DATABASE_URL` is missing or is not a PostgreSQL URL.
- PostgreSQL connections use SSL by default for non-local hosts, connection health checks, and a configurable `DB_CONN_MAX_AGE` (default 60 seconds).

### Required Render backend environment

| Variable | Value |
|---|---|
| `DJANGO_DEBUG` | `False` |
| `SECRET_KEY` | A newly generated, long random Django secret |
| `DATABASE_URL` | The Render PostgreSQL **Internal Database URL** when the database and web service are in the same region |
| `DB_CONN_MAX_AGE` | `60` |
| `EMAIL_HOST_USER` | `shoratinnovations@gmail.com` |
| `EMAIL_HOST_PASSWORD` | Gmail App Password (optional until credentials email is used) |
| `DEFAULT_FROM_EMAIL` | `shoratinnovations@gmail.com` |

Keep the existing service-specific `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, and `CORS_ALLOWED_ORIGINS` values aligned with the deployed frontend/backend domains. Do not copy a public database URL into the frontend.

### Frontend Render environment

Set `VITE_API_URL` to the backend service's HTTPS origin, without an extra `/api` suffix, for example:

```text
VITE_API_URL=https://<your-backend-service>.onrender.com
```

The frontend API client appends `/api/` itself.

## Deployment order

1. Configure the backend environment variables in Render.
2. Confirm the PostgreSQL database is available and `DATABASE_URL` is the correct connection URL.
3. Deploy the backend. Its existing startup command runs `python manage.py migrate --noinput` before Gunicorn.
4. Deploy the frontend with the correct `VITE_API_URL`.
5. Log in as admin and create a test staff account with the email option unchecked.
6. Create another test staff account with the email option checked and verify delivery from `shoratinnovations@gmail.com`.
7. Check Render backend logs if the response reports `credentials_email_status: "failed"`. Logs include the failure category and exception type without message contents or credentials. The staff account will still exist; correct SMTP configuration before retrying email.

## Database facts and limits

The repository's settings can validate the *presence and format* of `DATABASE_URL`, but the actual Render environment values and live database connectivity cannot be read from GitHub source. Confirm the real Render environment and run a staging database check before deploying. Never paste database credentials into this document or GitHub issues.
