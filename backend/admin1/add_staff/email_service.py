import logging
import smtplib
import socket
import ssl

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)

SENDER_ADDRESS = "shoratinnovations@gmail.com"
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
        settings.EMAIL_HOST_USER.casefold() != SENDER_ADDRESS
        or settings.DEFAULT_FROM_EMAIL.casefold() != SENDER_ADDRESS
    ):
        _raise_delivery_error(staff, "smtp_sender_configuration_error")

    message = (
        f"Hello {staff.name},\n\n"
        "Your Shorat Innovations staff account has been created.\n\n"
        f"Login email: {staff.user.email}\n"
        f"Initial password: {initial_password}\n"
        f"Role: {staff.user.get_role_display()}\n"
        f"Franchise: {staff.franchise.name if staff.franchise else 'Unassigned'}\n\n"
        "Sign in to the Franchise Management System login page with your login email "
        "and initial password. Change the initial password after signing in.\n\n"
        "If you did not expect this account, contact your administrator.\n"
    )

    try:
        sent = send_mail(
            subject="Your Shorat Innovations Staff Login Credentials",
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[staff.user.email],
            fail_silently=False,
        )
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
