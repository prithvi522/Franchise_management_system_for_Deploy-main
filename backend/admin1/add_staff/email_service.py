import logging

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def send_staff_credentials_email(staff, initial_password):
    """
    Send credentials only when explicitly requested by an administrator.
    Email failures are reported to the caller and never roll back the staff account.
    """
    if not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:
        raise ImproperlyConfigured(
            "SMTP is not configured. Set EMAIL_HOST_USER and EMAIL_HOST_PASSWORD."
        )

    sender = settings.DEFAULT_FROM_EMAIL
    message = (
        f"Hello {staff.name},\n\n"
        "Your Shorat Innovations staff account has been created.\n\n"
        f"Login email: {staff.user.email}\n"
        f"Initial password: {initial_password}\n"
        f"Role: {staff.user.get_role_display()}\n"
        f"Franchise: {staff.franchise.name if staff.franchise else 'Unassigned'}\n\n"
        "Sign in to the Franchise Management System and change this password "
        "after your first login.\n\n"
        "If you did not expect this account, contact your administrator.\n"
    )

    sent = send_mail(
        subject="Your Shorat Innovations staff login credentials",
        message=message,
        from_email=sender,
        recipient_list=[staff.user.email],
        fail_silently=False,
    )
    if sent != 1:
        raise RuntimeError("The SMTP server did not accept the staff credentials email.")

    logger.info("Staff credentials email sent for staff_id=%s", staff.pk)
