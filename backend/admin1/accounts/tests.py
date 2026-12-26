from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from rest_framework.test import APIClient


User = get_user_model()


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="prithvirajgavali044@gmail.com",
    PASSWORD_RESET_URL="https://frontend.example.test/reset-password",
    REST_FRAMEWORK={
        "DEFAULT_AUTHENTICATION_CLASSES": [
            "rest_framework_simplejwt.authentication.JWTAuthentication",
        ],
        "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
        "DEFAULT_THROTTLE_RATES": {"login": "10/minute", "password_reset": "5/hour"},
    },
)
class PasswordResetTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="staff",
            email="staff@example.com",
            password="Initial-password-123",
            role="staff",
            password_change_required=True,
        )
        self.client = APIClient()

    def test_request_uses_generic_response_and_sends_link_for_existing_account(self):
        response = self.client.post(
            "/api/accounts/password-reset/request/",
            {"email": self.user.email},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("If an active account matches", response.data["detail"])
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].from_email, "prithvirajgavali044@gmail.com")
        self.assertEqual(mail.outbox[0].to, [self.user.email])

    def test_request_does_not_reveal_unknown_account(self):
        response = self.client.post(
            "/api/accounts/password-reset/request/",
            {"email": "unknown@example.com"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("If an active account matches", response.data["detail"])
        self.assertEqual(len(mail.outbox), 0)

    def test_valid_reset_token_changes_password_and_clears_initial_change_flag(self):
        self.client.post(
            "/api/accounts/password-reset/request/",
            {"email": self.user.email},
            format="json",
        )
        reset_url = next(
            line for line in mail.outbox[0].body.splitlines()
            if line.startswith("https://frontend.example.test/reset-password?")
        )
        params = parse_qs(urlparse(reset_url).query)
        response = self.client.post(
            "/api/accounts/password-reset/confirm/",
            {
                "uid": params["uid"][0],
                "token": params["token"][0],
                "new_password": "Brand-new-unique-password-2026!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Brand-new-unique-password-2026!"))
        self.assertFalse(self.user.password_change_required)

    def test_invalid_reset_token_is_rejected(self):
        response = self.client.post(
            "/api/accounts/password-reset/confirm/",
            {"uid": "MQ", "token": "invalid", "new_password": "Brand-new-unique-password-2026!"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_login_is_rate_limited(self):
        for _ in range(10):
            response = self.client.post(
                "/api/accounts/login/",
                {"email": "unknown@example.com", "password": "not-valid", "role": "staff"},
                format="json",
            )
            self.assertEqual(response.status_code, 401)

        limited = self.client.post(
            "/api/accounts/login/",
            {"email": "unknown@example.com", "password": "not-valid", "role": "staff"},
            format="json",
        )
        self.assertEqual(limited.status_code, 429)
