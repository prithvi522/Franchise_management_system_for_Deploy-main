from django.db.models import Sum
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Student
from .serializers import StudentSerializer, get_user_franchise


class StudentViewSet(viewsets.ModelViewSet):
    serializer_class = StudentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Student.objects.none()

        if getattr(user, "role", None) == "admin" or user.is_superuser:
            return Student.objects.all().order_by("-created_at")

        franchise = get_user_franchise(user)
        if franchise:
            return Student.objects.filter(franchise=franchise.name).order_by("-created_at")

        return Student.objects.none()

    @action(detail=False, methods=["get"])
    def stats(self, request):
        students = self.get_queryset()
        total_fees_paid = students.aggregate(total=Sum("fees_paid"))["total"] or 0

        return Response(
            {
                "total_students": students.count(),
                "active_students": students.filter(status="Active").count(),
                "inactive_students": students.filter(status="Inactive").count(),
                "total_fees_paid": total_fees_paid,
            }
        )
