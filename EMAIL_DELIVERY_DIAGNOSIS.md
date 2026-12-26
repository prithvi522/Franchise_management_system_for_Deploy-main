# Staff credential email diagnosis

## Findings

The staff form sends `send_credentials: true` when checked. The staff serializer creates and commits the login and staff profile before it attempts email delivery. It returns a persisted `not_requested`, `sent`, or `failed` state; `sent` means Django's SMTP backend accepted one message, not that it reached the inbox. The recipient is `staff.user.email`, created from the staff email field.

The error sentence shown in the supplied recording is not present in this branch's frontend source. That is evidence that the deployed frontend and this branch do not match. The live Render environment variables and service logs are not available to this workspace, so the exact exception from that deployment cannot be claimed from the recording's generic toast alone. Render's current outbound network rules also block ports 465 and 587 on Free web services; if this backend is on a Free instance, Gmail SMTP on port 587 will time out even with valid credentials.

Code-level fixes in this branch use the required official sender, log a safe SMTP category plus SMTP response code (when available), and send an expiring, one-use password setup link instead of putting a password in email. SMTP failure leaves the created account and staff profile in place. Admin resend rotates the account's inaccessible temporary secret and issues a fresh setup link without creating another staff row.

## Render environment variables

Set these on the **backend web service** in Render's Environment page. Do not add SMTP values to frontend `VITE_*` variables:

```ini
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_USE_SSL=False
EMAIL_TIMEOUT=30
EMAIL_HOST_USER=shoratinnovations@gmail.com
EMAIL_HOST_PASSWORD=<Google App Password for shoratinnovations@gmail.com>
DEFAULT_FROM_EMAIL=shoratinnovations@gmail.com
SERVER_EMAIL=shoratinnovations@gmail.com
FRONTEND_URL=https://<frontend-domain>
PASSWORD_RESET_URL=https://<frontend-domain>/reset-password
PASSWORD_RESET_TIMEOUT=86400
```

The password must be an App Password generated for the same Gmail account after two-step verification is enabled. Never use a normal Gmail password. `EMAIL_HOST_USER` and `DEFAULT_FROM_EMAIL` must both be the official address. The App Password must stay in Render's backend secret environment.

Render Free web services cannot open outbound SMTP connections on port 587. A timeout category on Free is therefore a platform restriction; use a paid Render instance for SMTP or choose an email provider's HTTPS API. On a paid Render service, the Gmail SMTP settings above can use STARTTLS on 587.

## Safe verification

1. In Render, confirm the service is deploying this feature branch/commit and check its plan. The error sentence from the recording must disappear after the frontend is rebuilt from the updated source.
2. In the backend Environment page, verify each variable above is present. Do not print or share `EMAIL_HOST_PASSWORD`.
3. In Render Logs, reproduce once with a test staff address you control. Read the `Staff credentials email failed` category: `smtp_authentication_failed` indicates credentials/provider auth; `smtp_connection_timeout` indicates an outbound network/port issue; `smtp_sender_rejected` indicates sender authorization; `smtp_recipient_rejected` indicates recipient rejection; `smtp_tls_configuration_error` indicates TLS settings.
4. Create a uniquely named staging staff record using a mailbox you control and check **Send login credentials by email**. Confirm the response has `credentials_email_status: "sent"` and the email arrives from the official address at the staff email address.
5. Open the password setup link, choose a password, verify sign-in, then try the same link again and confirm it is rejected. The setup link expires after 24 hours by default.
6. Force a safe SMTP configuration failure in a non-production environment and verify the staff record remains. Use **Resend credentials** after restoring SMTP; verify one staff row and a fresh setup link.
7. Create another staff contact using an email already attached to a login. Confirm the profile is allowed and the response explains that no second login or setup email was created.

CI tests use Django's in-memory email backend and do not send real messages. Inbox receipt must be verified against a real staging mailbox.
