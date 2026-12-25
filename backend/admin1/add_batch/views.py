from rest_framework import viewsets, permissions
from rest_framework.exceptions import PermissionDenied

from .models import Batch
from .serializers import BatchSerializer


class BatchViewSet(viewsets.ModelViewSet):
    serializer_class = BatchSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if getattr(user, "role", None) == "admin" or user.is_superuser or user.is_staff:
            return Batch.objects.all().order_by("-start")

        franchise = getattr(user, "branch", None) or getattr(user, "franchise", None)
        if franchise:
            return Batch.objects.filter(franchise=franchise.name).order_by("-start")

        staff_profile = getattr(user, "staff", None)
        if staff_profile and staff_profile.franchise:
            return Batch.objects.filter(franchise=staff_profile.franchise.name).order_by("-start")

        return Batch.objects.none()

    def perform_create(self, serializer):
        user = self.request.user
        is_admin = getattr(user, "role", None) == "admin" or user.is_superuser or user.is_staff
        franchise = getattr(user, "branch", None) or getattr(user, "franchise", None)

        if is_admin:
            franchise_name = self.request.data.get("franchise")
            if not franchise_name:
                raise PermissionDenied("Select a franchise for this batch.")
            serializer.save(franchise=franchise_name)
            return

        if franchise is None:
            staff_profile = getattr(user, "staff", None)
            franchise = getattr(staff_profile, "franchise", None) if staff_profile else None

        if franchise is None:
            raise PermissionDenied("Your account is not linked to a franchise.")

        serializer.save(franchise=franchise.name)
