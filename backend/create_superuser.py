import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend_project.settings")
django.setup()

from django.contrib.auth import get_user_model
from django.core.management.base import CommandError


User = get_user_model()


def main():
    email = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "").strip().lower()
    password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
    if not email or not password:
        raise CommandError(
            "Set BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD before running this script."
        )
    if len(password) < 12:
        raise CommandError("BOOTSTRAP_ADMIN_PASSWORD must contain at least 12 characters.")

    user = User.objects.filter(email__iexact=email).first()
    if user is None:
        username = email.split("@", 1)[0]
        user = User(username=username, email=email)

    user.email = email
    user.role = "admin"
    user.is_active = True
    user.is_staff = True
    user.is_superuser = True
    user.set_password(password)
    user.save()

    print("Administrator account ready.")


if __name__ == "__main__":
    main()
