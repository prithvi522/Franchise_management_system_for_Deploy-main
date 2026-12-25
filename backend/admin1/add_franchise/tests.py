from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient


User = get_user_model()


class FranchiseAccessTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_global_franchise_statistics_require_authentication(self):
        response = self.client.get("/api/franchise/dashboard-stats/")

        self.assertEqual(response.status_code, 401)

    def test_global_franchise_statistics_are_admin_only(self):
        head = User.objects.create_user(
            username="head",
            email="head@example.com",
            password="Franchise-password-123",
            role="franchise_head",
        )
        self.client.force_authenticate(user=head)

        response = self.client.get("/api/franchise/dashboard-stats/")

        self.assertEqual(response.status_code, 403)

    def test_admin_can_read_global_franchise_statistics(self):
        admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="Admin-password-123",
            role="admin",
        )
        self.client.force_authenticate(user=admin)

        response = self.client.get("/api/franchise/dashboard-stats/")

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["total_franchises"], 0)
