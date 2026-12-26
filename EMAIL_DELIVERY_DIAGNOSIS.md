# Staff credential email diagnosis

## Finding

The backend SMTP password is intentionally read from `EMAIL_HOST_PASSWORD` and defaults to an empty value. A deployment that does not configure that backend secret cannot authenticate to Gmail. The repository does not contain the live Hostinger or former Render environment, so it cannot establish whether the actual service is missing the App Password, has a network restriction, or is using a different configuration. A real staging inbox delivery has not been performed from this workspace.

The add-staff UI sends `send_credentials: true` only when the admin checks the option. The serializer validates the request, commits the staff/login records, and then calls the mail service. Delivery failure therefore does not remove the new staff record. The configured recipient is the login email on the linked staff user. Staff credentials and password reset messages use the backend's `DEFAULT_FROM_EMAIL` sender.

The staff message subject is `Your Shorat Innovations Staff Login Credentials`. Password reset messages also use `DEFAULT_FROM_EMAIL`.

## Result contract

- `not_requested`: the checkbox was unchecked; the system did not call the email backend.
- `sent`: Django's SMTP backend accepted one message. This does not prove inbox placement or reading.
- `failed`: the message was not accepted, the SMTP configuration failed, or the contact email already belongs to a different login account and cannot receive a second set of credentials.

Delivery state and the safe error category are saved on the staff record. Passwords and SMTP exception text are not returned to the browser. The admin can retry for a linked account; a retry creates a fresh temporary password and changes it only if the mail backend accepts the email. Staff contact records may reuse a name or email. Since account email is the unique login identifier, a duplicate contact email creates the staff profile without creating a second login.

## Gmail configuration

Configure these on the backend process only:

```ini
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_USE_SSL=False
EMAIL_TIMEOUT=30
EMAIL_HOST_USER=prithvirajgavali044@gmail.com
EMAIL_HOST_PASSWORD=<Google App Password>
DEFAULT_FROM_EMAIL=prithvirajgavali044@gmail.com
SERVER_EMAIL=prithvirajgavali044@gmail.com
```

Use an App Password generated for the configured Gmail account after enabling Google's two-step verification. Do not use the account password. Keep the App Password in the backend environment or a permissions-restricted backend `.env` file; never add it to a `VITE_*` variable, Git, a frontend build environment, screenshots, or an API response.

## Safe staging verification

1. Configure the backend environment using the deployment guide and restart the backend service.
2. Check that Django starts cleanly and that the email settings are present without printing the password. Do not use a production staff address for the first send.
3. Sign in as an admin and create a uniquely named staging staff record addressed to a mailbox you control. Select **Send login credentials by email**.
4. Confirm the API response reports `credentials_email_status: "sent"`, and that the message appears in the destination inbox with the expected sender, subject, recipient, role, franchise, and login URL. The response alone proves only backend acceptance.
5. Sign in with the temporary password, confirm the first-login password-change screen is required, change the password, then confirm normal role-scoped pages work.
6. For a failure, inspect backend logs for the safe category: authentication failure, connection timeout/failure, sender rejection, recipient rejection, TLS configuration, missing SMTP configuration, or general delivery failure. Logs never include the message body or SMTP password.
7. Correct the environment and use **Resend credentials** on that staging record. Verify the fresh temporary password works and the original staff record remains singular.

CI uses Django's in-memory email backend. The tests validate message construction and delivery outcomes without contacting Gmail. They are not a staging inbox test.
