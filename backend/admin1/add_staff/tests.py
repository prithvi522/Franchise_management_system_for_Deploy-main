from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from admin1.add_franchise.models import AddFranchise
from .models import Staff


User = get_user_model()


class StaffCredentialsEmailTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="Admin-password-123",
            role="admin",
        )
        self.franchise = AddFranchise.objects.create(
            name="SolapurCentral",
            location="Solapur",
            start_date="2026-01-01",
            status="active",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)

    def staff_payload(self, **overrides):
        payload = {
            "name": "Anita Deshmukh",
            "email": "anita.staff@example.com",
            "password": "Temporary-12345",
            "phone": "9876543210",
            "salary": "25000",
            "status": "Active",
            "franchise": self.franchise.pk,
            "role": "Staff",
        }
        payload.update(overrides)
        return payload

    def test_staff_creation_does_not_send_email_by_default(self):
        response = self.client.post(
            "/api/staff/",
            self.staff_payload(),
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["credentials_email_status"], "not_requested")
        self.assertEqual(len(mail.outbox), 0)
        self.assertTrue(Staff.objects.filter(user__email="anita.staff@example.com").exists())

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        EMAIL_HOST_USER="shoratinnovations@gmail.com",
        EMAIL_HOST_PASSWORD="test-gmail-app-password",
        DEFAULT_FROM_EMAIL="shoratinnovations@gmail.com",
    )
    def test_admin_can_optionally_email_staff_credentials(self):
        response = self.client.post(
            "/api/staff/",
            self.staff_payload(send_credentials=True),
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["credentials_email_status"], "sent")
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.from_email, "shoratinnovations@gmail.com")
        self.assertEqual(message.to, ["anita.staff@example.com"])
        self.assertIn("Temporary password: Temporary-12345", message.body)
        self.assertIn("Role: Staff", message.body)

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend",
        EMAIL_HOST_USER="shoratinnovations@gmail.com",
        EMAIL_HOST_PASSWORD="",
        DEFAULT_FROM_EMAIL="shoratinnovations@gmail.com",
    )
    def test_smtp_not_configured_does_not_block_staff_creation(self):
        response = self.client.post(
            "/api/staff/",
            self.staff_payload(send_credentials=True),
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["credentials_email_status"], "failed")
        self.assertTrue(Staff.objects.filter(user__email="anita.staff@example.com").exists())
