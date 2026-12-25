from rest_framework import viewsets, permissions
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.exceptions import PermissionDenied

from .models import Batch
from .serializers import BatchSerializer


def _safe_related(instance, relation):
    try:
        return getattr(instance, relation, None)
    except ObjectDoesNotExist:
        return None


class BatchViewSet(viewsets.ModelViewSet):
    serializer_class = BatchSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if getattr(user, "role", None) == "admin" or user.is_superuser:
            return Batch.objects.all().order_by("-start")

        franchise = _safe_related(user, "branch") or _safe_related(user, "franchise")
        if franchise:
            return Batch.objects.filter(franchise=franchise.name).order_by("-start")

        staff_profile = _safe_related(user, "staff")
        if staff_profile and staff_profile.franchise:
            return Batch.objects.filter(franchise=staff_profile.franchise.name).order_by("-start")

        return Batch.objects.none()

    def perform_create(self, serializer):
        user = self.request.user
        is_admin = getattr(user, "role", None) == "admin" or user.is_superuser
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
