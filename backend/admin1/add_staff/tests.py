import smtplib
import socket
import json
from urllib.parse import parse_qs, urlparse
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from admin1.add_franchise.models import AddFranchise
from .models import Staff


User = get_user_model()


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    EMAIL_HOST="smtp.gmail.com",
    EMAIL_PORT=587,
    EMAIL_USE_TLS=True,
    EMAIL_USE_SSL=False,
    EMAIL_TIMEOUT=30,
    EMAIL_HOST_USER="shoratinnovations@gmail.com",
    EMAIL_HOST_PASSWORD="test-gmail-app-password",
    DEFAULT_FROM_EMAIL="shoratinnovations@gmail.com",
    FRONTEND_URL="http://localhost:5173",
    PASSWORD_RESET_URL="http://localhost:5173/reset-password",
    PASSWORD_RESET_TIMEOUT=3600,
    STAFF_CREDENTIALS_EMAIL_TEST_MODE=True,
)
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

    def create_staff_with_email(self):
        return self.client.post(
            "/api/staff/",
            self.staff_payload(send_credentials=True),
            format="json",
        )

    def test_staff_creation_without_checkbox_does_not_send_email(self):
        response = self.client.post("/api/staff/", self.staff_payload(), format="json")

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["credentials_email_status"], "not_requested")
        self.assertIsNone(response.data["credentials_email_error_code"])
        self.assertEqual(len(mail.outbox), 0)
        staff = Staff.objects.get(user__email="anita.staff@example.com")
        self.assertFalse(staff.user.password_change_required)

    def test_staff_can_be_created_without_a_franchise(self):
        response = self.client.post(
            "/api/staff/", self.staff_payload(franchise=None), format="json"
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertIsNone(response.data["franchise"])
        self.assertEqual(response.data["franchise_name"], None)

    def test_checked_checkbox_sends_and_reports_accepted_delivery(self):
        response = self.create_staff_with_email()

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["credentials_email_status"], "sent")
        self.assertIsNone(response.data["credentials_email_error_code"])
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(
            mail.outbox[0].subject,
            "Your Shorat Innovations Staff Login Credentials",
        )

    def test_credentials_email_uses_required_sender(self):
        response = self.create_staff_with_email()

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(mail.outbox[0].from_email, "shoratinnovations@gmail.com")

    def test_credentials_email_uses_staff_recipient(self):
        response = self.create_staff_with_email()

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(mail.outbox[0].to, ["anita.staff@example.com"])

    def test_credentials_email_contains_one_time_setup_link_and_login_instructions(self):
        response = self.create_staff_with_email()

        self.assertEqual(response.status_code, 201, response.data)
        body = mail.outbox[0].body
        self.assertIn("Hello Anita Deshmukh", body)
        self.assertIn("Login email: anita.staff@example.com", body)
        self.assertIn("Role: Staff", body)
        self.assertIn("Franchise: SolapurCentral", body)
        self.assertIn("one-time link (expires in 1 hour)", body)
        self.assertIn("http://localhost:5173/reset-password?uid=", body)
        self.assertIn("sign in at http://localhost:5173", body)
        self.assertNotIn("Temporary-12345", body)
        self.assertNotIn("Temporary-12345", str(response.data))
        self.assertTrue(response.data["login_account_created"])
        self.assertTrue(User.objects.get(email="anita.staff@example.com").password_change_required)

    @patch(
        "admin1.add_staff.email_service.EmailMultiAlternatives.send",
        side_effect=smtplib.SMTPAuthenticationError(535, b"Authentication failed"),
    )
    def test_smtp_authentication_failure_keeps_staff_and_returns_failed(self, _send_mail):
        response = self.create_staff_with_email()

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["credentials_email_status"], "failed")
        self.assertEqual(
            response.data["credentials_email_error_code"],
            "smtp_authentication_failed",
        )
        self.assertTrue(Staff.objects.filter(user__email="anita.staff@example.com").exists())
        self.assertFalse(mail.outbox)

    @patch(
        "admin1.add_staff.email_service.EmailMultiAlternatives.send",
        side_effect=smtplib.SMTPRecipientsRefused(
            {"anita.staff@example.com": (550, b"recipient rejected")}
        ),
    )
    def test_smtp_recipient_rejection_is_reported_without_sensitive_details(self, _send_mail):
        response = self.create_staff_with_email()

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["credentials_email_status"], "failed")
        self.assertEqual(
            response.data["credentials_email_error_code"],
            "smtp_recipient_rejected",
        )
        self.assertNotIn("recipient rejected", str(response.data))
        self.assertTrue(Staff.objects.filter(user__email="anita.staff@example.com").exists())

    @patch(
        "admin1.add_staff.email_service.EmailMultiAlternatives.send",
        side_effect=smtplib.SMTPSenderRefused(550, b"sender rejected", "shoratinnovations@gmail.com"),
    )
    def test_smtp_sender_rejection_is_reported(self, _send_mail):
        response = self.create_staff_with_email()

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["credentials_email_status"], "failed")
        self.assertEqual(response.data["credentials_email_error_code"], "smtp_sender_rejected")
        self.assertTrue(Staff.objects.filter(user__email="anita.staff@example.com").exists())

    @patch(
        "admin1.add_staff.email_service.EmailMultiAlternatives.send",
        side_effect=socket.timeout("connection timed out"),
    )
    def test_smtp_timeout_is_reported_and_staff_is_preserved(self, _send_mail):
        response = self.create_staff_with_email()

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["credentials_email_status"], "failed")
        self.assertEqual(response.data["credentials_email_error_code"], "smtp_connection_timeout")
        self.assertTrue(Staff.objects.filter(user__email="anita.staff@example.com").exists())

    @override_settings(EMAIL_USE_TLS=False)
    def test_invalid_tls_configuration_is_reported_without_sending(self):
        response = self.create_staff_with_email()

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["credentials_email_status"], "failed")
        self.assertEqual(response.data["credentials_email_error_code"], "smtp_tls_configuration_error")
        self.assertTrue(Staff.objects.filter(user__email="anita.staff@example.com").exists())
        self.assertFalse(mail.outbox)

    @override_settings(EMAIL_HOST_PASSWORD="")
    def test_missing_smtp_configuration_keeps_staff_and_returns_failed(self):
        response = self.create_staff_with_email()

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["credentials_email_status"], "failed")
        self.assertEqual(response.data["credentials_email_error_code"], "smtp_not_configured")
        self.assertTrue(Staff.objects.filter(user__email="anita.staff@example.com").exists())
        self.assertFalse(mail.outbox)

    def test_invalid_recipient_email_is_rejected_before_creating_staff(self):
        response = self.client.post(
            "/api/staff/",
            self.staff_payload(email="not-an-email", send_credentials=True),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.data)
        self.assertFalse(Staff.objects.exists())
        self.assertFalse(mail.outbox)

    def test_franchise_head_cannot_request_admin_only_credentials_email(self):
        franchise_head = User.objects.create_user(
            username="franchise-head",
            email="head@example.com",
            password="Franchise-password-123",
            role="franchise_head",
            branch=self.franchise,
        )
        self.client.force_authenticate(user=franchise_head)

        response = self.client.post(
            "/api/staff/",
            self.staff_payload(send_credentials=True),
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("send_credentials", response.data)
        self.assertFalse(Staff.objects.exists())
        self.assertFalse(mail.outbox)

    def test_existing_login_email_and_duplicate_staff_name_do_not_block_staff_creation(self):
        User.objects.create_user(
            username="existing",
            email="anita.staff@example.com",
            password="Existing-password-123",
            role="staff",
        )
        first = self.client.post("/api/staff/", self.staff_payload(), format="json")
        second = self.client.post("/api/staff/", self.staff_payload(), format="json")

        self.assertEqual(first.status_code, 201, first.data)
        self.assertEqual(second.status_code, 201, second.data)
        self.assertEqual(Staff.objects.filter(name="Anita Deshmukh", email="anita.staff@example.com").count(), 2)
        self.assertFalse(first.data["login_account_created"])
        self.assertFalse(second.data["login_account_created"])

    def test_duplicate_login_email_still_creates_staff_profile_and_reports_email_failure(self):
        User.objects.create_user(
            username="existing",
            email="anita.staff@example.com",
            password="Existing-password-123",
            role="staff",
        )
        response = self.client.post(
            "/api/staff/", self.staff_payload(send_credentials=True), format="json"
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["credentials_email_status"], "failed")
        self.assertEqual(response.data["credentials_email_error_code"], "staff_login_unavailable")
        self.assertFalse(response.data["login_account_created"])
        self.assertEqual(Staff.objects.count(), 1)
        self.assertFalse(mail.outbox)

    def test_checked_checkbox_creates_account_and_sends_setup_link_without_password_input(self):
        payload = self.staff_payload(send_credentials=True)
        payload.pop("password")
        response = self.client.post("/api/staff/", payload, format="json")

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["credentials_email_status"], "sent")
        self.assertTrue(User.objects.get(email="anita.staff@example.com").password_change_required)
        self.assertIn("Set your password using this one-time link", mail.outbox[0].body)
        self.assertNotIn("Initial password:", mail.outbox[0].body)

    def test_one_time_setup_link_sets_password_and_cannot_be_reused(self):
        created = self.create_staff_with_email()
        self.assertEqual(created.status_code, 201, created.data)
        user = User.objects.get(email="anita.staff@example.com")
        unusable_password_login = self.client.post(
            "/api/accounts/login/",
            {"email": user.email, "password": "Temporary-12345", "role": "staff"},
            format="json",
        )
        self.assertEqual(unusable_password_login.status_code, 401)
        setup_url = next(
            line for line in mail.outbox[0].body.splitlines()
            if line.startswith("http://localhost:5173/reset-password?")
        )
        params = parse_qs(urlparse(setup_url).query)
        new_password = "Different-brand-new-2026!X"
        changed = self.client.post(
            "/api/accounts/password-reset/confirm/",
            {"uid": params["uid"][0], "token": params["token"][0], "new_password": new_password},
            format="json",
        )
        self.assertEqual(changed.status_code, 200, changed.data)
        reused = self.client.post(
            "/api/accounts/password-reset/confirm/",
            {"uid": params["uid"][0], "token": params["token"][0], "new_password": "Another-new-password-2026!"},
            format="json",
        )
        self.assertEqual(reused.status_code, 400)
        user.refresh_from_db()
        self.assertFalse(user.password_change_required)
        self.assertTrue(user.check_password(new_password))
        login_response = self.client.post(
            "/api/accounts/login/",
            {"email": user.email, "password": new_password, "role": "staff"},
            format="json",
        )
        self.assertEqual(login_response.status_code, 200, login_response.data)
        self.assertFalse(json.loads(login_response.content)["password_change_required"])

    def test_admin_can_resend_failed_credentials_without_creating_another_staff_record(self):
        created = self.client.post(
            "/api/staff/", self.staff_payload(send_credentials=True), format="json"
        )
        self.assertEqual(created.status_code, 201, created.data)
        staff = Staff.objects.get(pk=created.data["id"])
        staff.credentials_email_status = "failed"
        staff.credentials_email_error_code = "smtp_connection_failed"
        staff.save(update_fields=["credentials_email_status", "credentials_email_error_code"])
        old_password_hash = staff.user.password

        response = self.client.post(f"/api/staff/{staff.pk}/resend-credentials/", format="json")

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["credentials_email_status"], "sent")
        self.assertEqual(Staff.objects.count(), 1)
        staff.user.refresh_from_db()
        self.assertNotEqual(staff.user.password, old_password_hash)
        self.assertTrue(staff.user.password_change_required)
        self.assertEqual(len(mail.outbox), 2)

    @override_settings(EMAIL_HOST_PASSWORD="")
    def test_failed_resend_does_not_change_the_existing_staff_password(self):
        created = self.client.post("/api/staff/", self.staff_payload(), format="json")
        self.assertEqual(created.status_code, 201, created.data)
        staff = Staff.objects.get(pk=created.data["id"])

        response = self.client.post(f"/api/staff/{staff.pk}/resend-credentials/", format="json")

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["credentials_email_status"], "failed")
        staff.user.refresh_from_db()
        self.assertTrue(staff.user.check_password("Temporary-12345"))
        self.assertFalse(staff.user.password_change_required)
