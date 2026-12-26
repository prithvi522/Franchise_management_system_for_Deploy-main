import logging
import smtplib
import socket
import ssl
from html import escape
from urllib.parse import urlencode, urlsplit

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import EmailMultiAlternatives
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

logger = logging.getLogger(__name__)

OFFICIAL_SENDER_ADDRESS = "shoratinnovations@gmail.com"
SMTP_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
IN_MEMORY_BACKEND = "django.core.mail.backends.locmem.EmailBackend"


class StaffCredentialsEmailError(Exception):
    """A safe, non-sensitive failure code for the credentials email API response."""

    def __init__(self, code):
        self.code = code
        super().__init__(code)


def _log_failure(staff, code, exception=None):
    smtp_code = getattr(exception, "smtp_code", None) if exception else None
    refused_count = len(getattr(exception, "recipients", {})) if isinstance(
        exception, smtplib.SMTPRecipientsRefused
    ) else 0
    logger.error(
        "Staff credentials email failed (staff_id=%s, category=%s, exception_type=%s, smtp_code=%s, refused_count=%s)",
        staff.pk,
        code,
        type(exception).__name__ if exception else "configuration",
        smtp_code,
        refused_count,
    )


def _raise_delivery_error(staff, code, exception=None):
    _log_failure(staff, code, exception)
    raise StaffCredentialsEmailError(code) from None


def send_staff_credentials_email(staff):
    """Send a one-time password setup link and report backend acceptance."""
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
        settings.EMAIL_HOST_USER.casefold() != OFFICIAL_SENDER_ADDRESS
        or settings.DEFAULT_FROM_EMAIL.casefold() != OFFICIAL_SENDER_ADDRESS
    ):
        _raise_delivery_error(staff, "smtp_sender_configuration_error")

    if not staff.user_id:
        _raise_delivery_error(staff, "staff_login_unavailable")

    login_email = staff.user.email
    franchise_name = staff.franchise.name if staff.franchise else "Unassigned"
    role_name = staff.user.get_role_display()
    login_url = getattr(settings, "FRONTEND_URL", "http://localhost:5173").rstrip("/")
    reset_url = settings.PASSWORD_RESET_URL
    uid = urlsafe_base64_encode(force_bytes(staff.user.pk))
    token = default_token_generator.make_token(staff.user)
    query = urlencode({"uid": uid, "token": token})
    separator = "&" if urlsplit(reset_url).query else "?"
    setup_url = f"{reset_url}{separator}{query}"
    expiry_hours = max(1, settings.PASSWORD_RESET_TIMEOUT // 3600)
    expiry_label = "hour" if expiry_hours == 1 else "hours"
    message = (
        f"Hello {staff.name},\n\n"
        "Your Shorat Innovations staff account has been created.\n\n"
        f"Login email: {login_email}\n"
        f"Role: {role_name}\n"
        f"Franchise: {franchise_name}\n\n"
        f"Set your password using this one-time link (expires in {expiry_hours} {expiry_label}):\n{setup_url}\n\n"
        f"After setting your password, sign in at {login_url} with your login email.\n\n"
        "This setup link can be used once. Request a fresh link from your administrator if it expires.\n\n"
        f"For help, contact {settings.SUPPORT_EMAIL}.\n"
    )
    html_message = f"""<!doctype html>
<html><body style="margin:0;background:#f4f6f8;font-family:Arial,sans-serif;color:#243247">
<main style="max-width:600px;margin:24px auto;padding:28px;background:#fff;border:1px solid #e2e8f0;border-radius:10px">
<h1 style="font-size:22px">Your Shorat Innovations staff account</h1>
<p>Hello {escape(staff.name)},</p>
<p>Your staff account has been created. Confirm your account with this one-time password setup link. It expires in {expiry_hours} {expiry_label}.</p>
<table style="border-collapse:collapse;width:100%">
<tr><td style="padding:8px;border-bottom:1px solid #e2e8f0"><b>Login email</b></td><td style="padding:8px;border-bottom:1px solid #e2e8f0">{escape(login_email)}</td></tr>
<tr><td style="padding:8px;border-bottom:1px solid #e2e8f0"><b>Role</b></td><td style="padding:8px;border-bottom:1px solid #e2e8f0">{escape(role_name)}</td></tr>
<tr><td style="padding:8px"><b>Franchise</b></td><td style="padding:8px">{escape(franchise_name)}</td></tr>
</table>
<p style="margin-top:20px"><a href="{escape(setup_url, quote=True)}" style="display:inline-block;padding:12px 18px;background:#d71920;color:#fff;text-decoration:none;border-radius:6px">Set password</a></p>
<p>After setting your password, sign in at <a href="{escape(login_url, quote=True)}">{escape(login_url)}</a>. This link works once. For help, contact <a href="mailto:{escape(settings.SUPPORT_EMAIL, quote=True)}">{escape(settings.SUPPORT_EMAIL)}</a>.</p>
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
