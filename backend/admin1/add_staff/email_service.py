import logging
import smtplib
import socket
import ssl
from html import escape

from django.conf import settings
from django.core.mail import EmailMultiAlternatives

logger = logging.getLogger(__name__)

SMTP_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
IN_MEMORY_BACKEND = "django.core.mail.backends.locmem.EmailBackend"


class StaffCredentialsEmailError(Exception):
    """A safe, non-sensitive failure code for the credentials email API response."""

    def __init__(self, code):
        self.code = code
        super().__init__(code)


def _log_failure(staff, code, exception=None):
    logger.error(
        "Staff credentials email failed (staff_id=%s, category=%s, exception_type=%s)",
        staff.pk,
        code,
        type(exception).__name__ if exception else "configuration",
    )


def _raise_delivery_error(staff, code, exception=None):
    _log_failure(staff, code, exception)
    raise StaffCredentialsEmailError(code) from None


def send_staff_credentials_email(staff, initial_password):
    """Send credentials after account creation and report only backend acceptance."""
    if not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:
        _raise_delivery_error(staff, "smtp_not_configured")

    if settings.EMAIL_BACKEND != SMTP_BACKEND:
        is_explicit_test_backend = (
            settings.EMAIL_BACKEND == IN_MEMORY_BACKEND
            and getattr(settings, "STAFF_CREDENTIALS_EMAIL_TEST_MODE", False)
        )
        if not is_explicit_test_backend:
            _raise_delivery_error(staff, "smtp_not_configured")

    if (
        settings.EMAIL_HOST.lower() != "smtp.gmail.com"
        or settings.EMAIL_PORT != 587
        or not settings.EMAIL_USE_TLS
        or settings.EMAIL_USE_SSL
    ):
        _raise_delivery_error(staff, "smtp_tls_configuration_error")

    if (
        not settings.EMAIL_HOST_USER.strip()
        or not settings.DEFAULT_FROM_EMAIL.strip()
        or settings.EMAIL_HOST_USER.casefold() != settings.DEFAULT_FROM_EMAIL.casefold()
    ):
        _raise_delivery_error(staff, "smtp_sender_configuration_error")

    login_email = staff.user.email if staff.user_id else staff.email
    franchise_name = staff.franchise.name if staff.franchise else "Unassigned"
    role_name = staff.user.get_role_display() if staff.user_id else staff.role
    login_url = getattr(settings, "FRONTEND_URL", "http://localhost:5173").rstrip("/")
    message = (
        f"Hello {staff.name},\n\n"
        "Your Shorat Innovations staff account has been created.\n\n"
        f"Login email: {login_email}\n"
        f"Initial password: {initial_password}\n"
        f"Role: {role_name}\n"
        f"Franchise: {franchise_name}\n\n"
        f"Sign in at {login_url} with your login email and initial password. "
        "Change the initial password immediately after signing in.\n\n"
        f"For help, contact {settings.SUPPORT_EMAIL}.\n"
    )
    html_message = f"""<!doctype html>
<html><body style="margin:0;background:#f4f6f8;font-family:Arial,sans-serif;color:#243247">
<main style="max-width:600px;margin:24px auto;padding:28px;background:#fff;border:1px solid #e2e8f0;border-radius:10px">
<h1 style="font-size:22px">Your Shorat Innovations staff account</h1>
<p>Hello {escape(staff.name)},</p>
<p>Your staff account has been created. Use these details to sign in:</p>
<table style="border-collapse:collapse;width:100%">
<tr><td style="padding:8px;border-bottom:1px solid #e2e8f0"><b>Login email</b></td><td style="padding:8px;border-bottom:1px solid #e2e8f0">{escape(login_email)}</td></tr>
<tr><td style="padding:8px;border-bottom:1px solid #e2e8f0"><b>Initial password</b></td><td style="padding:8px;border-bottom:1px solid #e2e8f0">{escape(initial_password)}</td></tr>
<tr><td style="padding:8px;border-bottom:1px solid #e2e8f0"><b>Role</b></td><td style="padding:8px;border-bottom:1px solid #e2e8f0">{escape(role_name)}</td></tr>
<tr><td style="padding:8px"><b>Franchise</b></td><td style="padding:8px">{escape(franchise_name)}</td></tr>
</table>
<p style="margin-top:20px"><a href="{escape(login_url, quote=True)}" style="display:inline-block;padding:12px 18px;background:#d71920;color:#fff;text-decoration:none;border-radius:6px">Sign in</a></p>
<p>Change the initial password immediately after signing in. For help, contact <a href="mailto:{escape(settings.SUPPORT_EMAIL, quote=True)}">{escape(settings.SUPPORT_EMAIL)}</a>.</p>
</main></body></html>"""

    try:
        email = EmailMultiAlternatives(
            subject="Your Shorat Innovations Staff Login Credentials",
            body=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[login_email],
        )
        email.attach_alternative(html_message, "text/html")
        sent = email.send(fail_silently=False)
    except smtplib.SMTPAuthenticationError as exc:
        _raise_delivery_error(staff, "smtp_authentication_failed", exc)
    except smtplib.SMTPRecipientsRefused as exc:
        _raise_delivery_error(staff, "smtp_recipient_rejected", exc)
    except smtplib.SMTPSenderRefused as exc:
        _raise_delivery_error(staff, "smtp_sender_rejected", exc)
    except (socket.timeout, TimeoutError) as exc:
        _raise_delivery_error(staff, "smtp_connection_timeout", exc)
    except ssl.SSLError as exc:
        _raise_delivery_error(staff, "smtp_tls_configuration_error", exc)
    except smtplib.SMTPNotSupportedError as exc:
        _raise_delivery_error(staff, "smtp_tls_configuration_error", exc)
    except (smtplib.SMTPConnectError, smtplib.SMTPServerDisconnected, ConnectionError, OSError) as exc:
        _raise_delivery_error(staff, "smtp_connection_failed", exc)
    except smtplib.SMTPException as exc:
        _raise_delivery_error(staff, "smtp_delivery_failed", exc)
    except Exception as exc:
        _raise_delivery_error(staff, "smtp_delivery_failed", exc)

    if sent != 1:
        _raise_delivery_error(staff, "smtp_backend_rejected_message")

    logger.info("Staff credentials email accepted (staff_id=%s)", staff.pk)
    return sent
