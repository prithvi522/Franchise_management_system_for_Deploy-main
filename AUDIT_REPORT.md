# Franchise Management System audit and repair report

**Review date:** 26 December 2026<br>
**Feature branch:** `hostinger-production-audit`<br>
**Deployment state:** source-only changes; no production database, live SMTP mailbox, Hostinger account, or deployment was accessed.

## Email failure diagnosis

The application reads Gmail SMTP credentials from backend environment variables. `EMAIL_HOST_PASSWORD` defaults to an empty value, so a deployment that omits the Google App Password cannot authenticate. The repository does not include the live Render environment or logs, so the exact SMTP exception cannot be verified here. The error sentence in the supplied recording is absent from this branch's frontend source, indicating a deployment/source mismatch. Render Free web services block outbound Gmail SMTP on port 587, so a timeout is expected on that plan.

The staff API and UI now agree on `send_credentials`. Staff and login records commit before email is attempted, and SMTP failures preserve the created profile. The API persists `not_requested`, `sent`, or `failed`. `sent` records SMTP backend acceptance only; it is not proof that a message reached an inbox. See [`EMAIL_DELIVERY_DIAGNOSIS.md`](EMAIL_DELIVERY_DIAGNOSIS.md) for the safe staging procedure.

The screenshot's duplicate-name/email error is handled separately from SMTP. Staff names and contact emails may repeat. User email remains unique because it is the login identifier; when a contact address is already attached to another login, the staff profile is still created without a second login. If the email checkbox was selected in that case, the response is `failed` with `staff_login_unavailable` because there is no new account/password to send.

## Changes made

- Moved staff credentials delivery to a plain-text plus HTML message with the required subject, official sender, staff name, login email, role, franchise, sign-in URL, and a secure one-time password setup link. Passwords are not placed in the email or API response.
- Added safe SMTP failure categories and structured logs for missing configuration, Gmail authentication, connection timeout/failure, TLS configuration, sender rejection, and recipient rejection. Message bodies, passwords, App Passwords, and raw SMTP details are not returned to the frontend.
- Stored delivery status on the staff record and added an admin-only resend endpoint. A failed resend keeps the staff record and existing account password; an accepted retry invalidates the prior setup token and sends a fresh one-time password setup link.
- Allowed staff profiles without a franchise and allowed duplicate staff contact names/emails. The User table's unique login email remains intact.
- Added one-use password setup links for email-created staff logins and throttled, generic-response password reset endpoints with expiring Django tokens.
- Removed baked-in Render hostnames from Django settings. Production now requires explicit `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, and PostgreSQL `DATABASE_URL`; local SQLite remains available only with debug enabled. Added HTTPS security settings and configurable media root.
- Restricted global franchise dashboard statistics to authenticated admins, removed a hard-coded franchise password fallback, and stopped returning raw franchise deletion exceptions or printing staff/franchise identifiers.
- Fixed monthly attendance summaries to filter by both month and year.
- Added root and backend environment examples and a Hostinger VPS deployment guide. No real secret is included.
- Expanded CI to check migrations and run test modules across the installed app packages.

## Module review

| Area | Current result |
|---|---|
| Accounts and authentication | Role-based login and JWT are present. Initial credential accounts are required to change their password; login and reset endpoints are throttled. The default cache is process-local unless deployment configures shared caching, and browser tokens remain in local storage. |
| Franchise management | Listing and mutation permissions are role-scoped; global stats are now admin-only. Franchise deletion still cascades to related records and must be treated as a destructive operation. |
| Staff | Franchise assignment is optional for admins. Duplicate staff contact names/emails are allowed; duplicate login emails do not create a second User account. Email results are persisted and can be retried by admins. |
| Students | Course and batch are nullable, so admission can happen before assignment. Existing fee validation and franchise/batch consistency checks remain. Student franchise is still a text field, not a normalized foreign key. |
| Courses and batches | Existing admin/franchise permissions remain. Batch records do not have a Course foreign key, so a batch/course pairing cannot be fully validated at the database level. |
| Attendance | Existing role and franchise scoping remains. Monthly summaries now filter by year as well as month. |
| Events | Authenticated users can read the event list; admins retain write access. Event franchise ownership is not modeled, so event visibility is not per-franchise. |
| Notifications | Existing admin notification endpoints remain protected. The model is system-wide and does not target a franchise or staff recipient. |
| Payments and billing | The current pages summarize student fee totals and paid balances. There is no transaction ledger, receipt, refund, or online-payment API. |
| Feedback and certificates | No persistent feedback workflow or certificate-generation backend exists in this repository. |
| Deployment | Hostinger VPS is the supported target for this Django/PostgreSQL stack. Production domains and actual VPS plan remain placeholders pending the user's account/domain choices. |

## Environment variables

For a backend production service, configure the following. `EMAIL_HOST_PASSWORD` must contain the Google App Password and must be stored as a backend secret.

```ini
DJANGO_DEBUG=False
SECRET_KEY=<fresh random Django secret>
ALLOWED_HOSTS=BACKEND_DOMAIN_PLACEHOLDER
CORS_ALLOWED_ORIGINS=https://FRONTEND_DOMAIN_PLACEHOLDER
CSRF_TRUSTED_ORIGINS=https://FRONTEND_DOMAIN_PLACEHOLDER,https://BACKEND_DOMAIN_PLACEHOLDER
DATABASE_URL=postgresql://DB_USER:DB_PASSWORD@127.0.0.1:5432/DB_NAME
DB_CONN_MAX_AGE=60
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
FRONTEND_URL=https://FRONTEND_DOMAIN_PLACEHOLDER
PASSWORD_RESET_URL=https://FRONTEND_DOMAIN_PLACEHOLDER/reset-password
PASSWORD_RESET_TIMEOUT=86400
SUPPORT_EMAIL=shoratinnovations@gmail.com
```

The React build only needs `VITE_API_URL=https://BACKEND_DOMAIN_PLACEHOLDER`. No SMTP or database secret belongs in a frontend variable.

## Verification

- `python manage.py check`: passed in local and production-mode settings checks. The production-mode check used placeholder values and did not connect to PostgreSQL.
- `python manage.py makemigrations --check --dry-run`: passed with no model changes missing a migration.
- `migrate` followed by `migrate --check`: passed using an in-memory SQLite database only.
- Backend test suite: **34 tests passed** across accounts, franchise, staff, students, attendance, batches, courses, events, notifications, and profiles. Credential email tests use Django's in-memory backend; no real email was sent.
- Frontend `npm run build`: passed. Vite reported a 1.59 MB main chunk and stale Browserslist data; neither blocked the build.
- Frontend `npm run lint`: passed.
- GitHub Actions checks on PR #3: backend and frontend jobs completed successfully.
- No real SMTP delivery, Hostinger/VPS connectivity, production PostgreSQL connectivity, live migration, merge, or deploy was performed.

## Deployment and review notes

Use [`DEPLOYMENT_HOSTINGER.md`](DEPLOYMENT_HOSTINGER.md). Back up PostgreSQL, inspect `migrate --plan`, and apply migrations only during a reviewed deployment window. The current workspace's tests use an isolated test database; no production records were modified.

The Hostinger VPS guide is ready for review, but no plan or domains have been selected. A real staging inbox verification still requires a staging backend with the App Password configured and a controlled recipient mailbox. Do not describe the email as delivered based on CI or API status alone.
