import os

from django.contrib.auth import authenticate, get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create or reset an administrator from BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD."

    def handle(self, *args, **options):
        email = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "").strip()
        password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
        if not email or not password:
            raise CommandError(
                "Set BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD before running this command."
            )

        User = get_user_model()
        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            base_username = email.split("@", 1)[0] or "admin"
            username = base_username
            suffix = 1
            while User.objects.filter(username=username).exists():
                username = f"{base_username[:140]}_{suffix}"
                suffix += 1
            user = User(username=username, email=email)

        user.email = email
        user.role = "admin"
        user.is_active = True
        user.is_staff = True
        user.is_superuser = True
        user.set_password(password)
        user.save()

        authenticated_user = authenticate(username=email, password=password)
        if authenticated_user is None:
            raise CommandError("Admin account was saved, but authentication verification failed.")

        self.stdout.write(self.style.SUCCESS("ADMIN_READY; Login verified: True"))
