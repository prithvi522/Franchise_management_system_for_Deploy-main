from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from admin1.add_course.models import Course
from admin1.add_franchise.models import AddFranchise
from admin1.add_batch.models import Batch
from .models import Student


User = get_user_model()


class StudentRegistrationTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="Test-password-123",
            role="admin",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)

    def test_admin_can_create_student_without_course_or_batch(self):
        response = self.client.post(
            "/api/students/",
            {
                "name": "Aarav Patil",
                "email": "aarav@example.com",
                "phone": "9876543210",
                "fees_paid": "0",
                "total_fees": "0",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        student = Student.objects.get(email="aarav@example.com")
        self.assertIsNone(student.course_id)
        self.assertIsNone(student.batch_id)
        self.assertIsNone(student.franchise)

    def test_admin_can_assign_course_after_student_creation(self):
        student = Student.objects.create(
            name="Mira Shah",
            email="mira@example.com",
            phone="9876543211",
        )
        course = Course.objects.create(name="Python Development", duration="6 months")

        response = self.client.patch(
            f"/api/students/{student.pk}/",
            {"course": course.pk},
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.data)
        student.refresh_from_db()
        self.assertEqual(student.course_id, course.pk)

    def test_admin_cannot_assign_batch_from_another_franchise(self):
        first_franchise = AddFranchise.objects.create(
            name="SolapurNorth",
            start_date="2026-01-01",
            status="active",
        )
        second_franchise = AddFranchise.objects.create(
            name="SolapurSouth",
            start_date="2026-01-01",
            status="active",
        )
        foreign_batch = Batch.objects.create(
            name="Python Evening",
            franchise=second_franchise.name,
            students=0,
            start="2026-01-01",
            end="2026-06-01",
            status="Active",
        )

        response = self.client.post(
            "/api/students/",
            {
                "name": "Nisha Patil",
                "email": "nisha@example.com",
                "phone": "9876543212",
                "franchise_id": first_franchise.pk,
                "batch": foreign_batch.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Student.objects.filter(email="nisha@example.com").exists())

    def test_rejects_fees_paid_greater_than_total_fees(self):
        response = self.client.post(
            "/api/students/",
            {
                "name": "Ishita Kulkarni",
                "email": "ishita@example.com",
                "phone": "9876543213",
                "total_fees": "1000",
                "fees_paid": "1200",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Student.objects.filter(email="ishita@example.com").exists())
