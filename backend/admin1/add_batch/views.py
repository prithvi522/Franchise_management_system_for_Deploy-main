from django.core.exceptions import ObjectDoesNotExist
from rest_framework import permissions, viewsets
from rest_framework.exceptions import PermissionDenied

from admin1.add_franchise.models import AddFranchise
from .models import Batch
from .serializers import BatchSerializer


def _safe_related(instance, relation):
    try:
        return getattr(instance, relation, None)
    except ObjectDoesNotExist:
        return None


def _is_admin(user):
    return getattr(user, "role", None) == "admin" or user.is_superuser


def _user_franchise(user):
    franchise = _safe_related(user, "branch") or _safe_related(user, "franchise")
    if franchise:
        return franchise
    staff_profile = _safe_related(user, "staff")
    return _safe_related(staff_profile, "franchise") if staff_profile else None


class BatchViewSet(viewsets.ModelViewSet):
    serializer_class = BatchSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if _is_admin(user):
            return Batch.objects.all().order_by("-start")

        franchise = _user_franchise(user)
        if franchise:
            return Batch.objects.filter(franchise=franchise.name).order_by("-start")
        return Batch.objects.none()

    def _require_batch_manager(self):
        user = self.request.user
        if not _is_admin(user) and getattr(user, "role", None) != "franchise_head":
            raise PermissionDenied("Only administrators and franchise heads can manage batches.")

    def perform_create(self, serializer):
        self._require_batch_manager()
        user = self.request.user

        if _is_admin(user):
            franchise_name = self.request.data.get("franchise")
            if not franchise_name or not AddFranchise.objects.filter(name=franchise_name).exists():
                raise PermissionDenied("Select an existing franchise for this batch.")
            serializer.save(franchise=franchise_name)
            return

        franchise = _user_franchise(user)
        if franchise is None:
            raise PermissionDenied("Your account is not linked to a franchise.")
        serializer.save(franchise=franchise.name)

    def perform_update(self, serializer):
        self._require_batch_manager()
        user = self.request.user
        if _is_admin(user):
            franchise_name = serializer.validated_data.get("franchise", serializer.instance.franchise)
            if not AddFranchise.objects.filter(name=franchise_name).exists():
                raise PermissionDenied("Select an existing franchise for this batch.")
            serializer.save()
            return

        franchise = _user_franchise(user)
        if franchise is None or serializer.instance.franchise != franchise.name:
            raise PermissionDenied("You can only update batches from your own franchise.")
        serializer.save(franchise=franchise.name)

    def perform_destroy(self, instance):
        self._require_batch_manager()
        user = self.request.user
        if not _is_admin(user):
            franchise = _user_franchise(user)
            if franchise is None or instance.franchise != franchise.name:
                raise PermissionDenied("You can only delete batches from your own franchise.")
        instance.delete()
