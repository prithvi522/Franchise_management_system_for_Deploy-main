from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from admin1.add_staff.models import Staff
from Franchise.add_student.models import Student
from .models import StaffAttendance, StudentAttendance


User = get_user_model()


class AttendanceSummaryTests(TestCase):
    def setUp(self):
        admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="Admin-password-123",
            role="admin",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=admin)

    def test_staff_monthly_summary_filters_year(self):
        user = User.objects.create_user(
            username="staff",
            email="staff@example.com",
            password="Staff-password-123",
            role="staff",
        )
        staff = Staff.objects.create(
            user=user,
            name="Staff Member",
            email=user.email,
            role="Staff",
            phone="9876543210",
            salary="20000",
        )
        StaffAttendance.objects.create(staff=staff, date="2025-12-10", status="Present", branch="North")
        StaffAttendance.objects.create(staff=staff, date="2026-12-10", status="Absent", branch="North")

        response = self.client.get("/api/attendance/monthly-summary/?month=12&year=2025")

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data[0]["present"], 1)
        self.assertEqual(response.data[0]["absent"], 0)

    def test_student_monthly_summary_filters_year(self):
        student = Student.objects.create(
            name="Student Member",
            email="student@example.com",
            phone="9876543211",
        )
        StudentAttendance.objects.create(student=student, date="2025-12-10", status="Present", branch="North")
        StudentAttendance.objects.create(student=student, date="2026-12-10", status="Absent", branch="North")

        response = self.client.get("/api/attendance/student-monthly-summary/?month=12&year=2025")

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data[0]["present"], 1)
        self.assertEqual(response.data[0]["absent"], 0)
