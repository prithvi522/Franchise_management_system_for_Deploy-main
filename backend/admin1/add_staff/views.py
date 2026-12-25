from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Staff
from .serializers import StaffSerializer
from .email_service import StaffCredentialsEmailError, send_staff_credentials_email
from django.utils.crypto import get_random_string
from admin1.add_franchise.models import AddFranchise
from admin1.add_franchise.serializers import FranchiseSerializer


def _is_admin(user):
    return getattr(user, "role", None) == "admin" or user.is_superuser


def _safe_related(instance, relation):
    try:
        return getattr(instance, relation, None)
    except ObjectDoesNotExist:
        return None


def _user_franchise(user):
    franchise = _safe_related(user, "branch") or _safe_related(user, "franchise")
    if franchise:
        return franchise
    staff_profile = _safe_related(user, "staff")
    return _safe_related(staff_profile, "franchise") if staff_profile else None


class FranchiseListAPIView(generics.ListAPIView):
    serializer_class = FranchiseSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if _is_admin(user):
            return AddFranchise.objects.all().order_by("name")
        franchise = _user_franchise(user)
        return AddFranchise.objects.filter(pk=franchise.pk) if franchise else AddFranchise.objects.none()


class StaffListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = StaffSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if _is_admin(user):
            return Staff.objects.select_related("user", "franchise").all().order_by("name")
        if getattr(user, "role", None) == "franchise_head":
            franchise = _user_franchise(user)
            return (
                Staff.objects.select_related("user", "franchise").filter(franchise=franchise).order_by("name")
                if franchise else Staff.objects.none()
            )
        if getattr(user, "role", None) == "staff":
            return Staff.objects.select_related("user", "franchise").filter(user=user)
        return Staff.objects.none()

    def perform_create(self, serializer):
        user = self.request.user
        if _is_admin(user):
            serializer.save(role="Staff")
            return

        if getattr(user, "role", None) != "franchise_head":
            raise PermissionDenied("Only administrators and franchise heads can add staff.")

        franchise = _user_franchise(user)
        if not franchise:
            raise PermissionDenied("Your account is not linked to a franchise.")
        serializer.save(franchise=franchise, role="Staff")


class StaffRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = StaffSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "id"

    def get_queryset(self):
        user = self.request.user
        base = Staff.objects.select_related("user", "franchise")
        if _is_admin(user):
            return base.all()
        if getattr(user, "role", None) == "franchise_head":
            franchise = _user_franchise(user)
            return base.filter(franchise=franchise) if franchise else base.none()
        return base.none()

    def perform_update(self, serializer):
        user = self.request.user
        if _is_admin(user):
            serializer.save()
            return

        if getattr(user, "role", None) != "franchise_head":
            raise PermissionDenied("Only administrators and franchise heads can update staff.")

        franchise = _user_franchise(user)
        if not franchise or serializer.instance.franchise_id != franchise.pk:
            raise PermissionDenied("You can only update staff from your own franchise.")
        requested_franchise = serializer.validated_data.get("franchise", franchise)
        if requested_franchise is None or requested_franchise.pk != franchise.pk:
            raise PermissionDenied("You cannot move staff to another franchise.")
        serializer.save(franchise=franchise)

    def perform_destroy(self, instance):
        user = self.request.user
        if not _is_admin(user) and getattr(user, "role", None) != "franchise_head":
            raise PermissionDenied("Only administrators and franchise heads can delete staff.")
        if not _is_admin(user):
            franchise = _user_franchise(user)
            if not franchise or instance.franchise_id != franchise.pk:
                raise PermissionDenied("You can only delete staff from your own franchise.")
        if instance.user:
            instance.user.delete()
        else:
            instance.delete()

    def delete(self, request, *args, **kwargs):
        staff = self.get_object()
        staff_name = staff.name
        self.perform_destroy(staff)
        return Response(
            {"detail": f"Staff '{staff_name}' and linked login account deleted."},
            status=status.HTTP_200_OK,
        )


class StaffResendCredentialsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        if not _is_admin(request.user):
            raise PermissionDenied("Only administrators can resend staff login credentials.")
        try:
            staff = Staff.objects.select_related("user", "franchise").get(pk=id)
        except Staff.DoesNotExist:
            return Response({"detail": "Staff record not found."}, status=status.HTTP_404_NOT_FOUND)
        if not staff.user_id:
            return Response(
                {"detail": "This staff profile has no separate login account."},
                status=status.HTTP_409_CONFLICT,
            )

        initial_password = get_random_string(
            22,
            allowed_chars="abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@#$%",
        )
        try:
            with transaction.atomic():
                staff.user.set_password(initial_password)
                staff.user.password_change_required = True
                staff.user.save(update_fields=["password", "password_change_required"])
                send_staff_credentials_email(staff, initial_password)
                staff.credentials_email_status = "sent"
                staff.credentials_email_error_code = None
                staff.save(update_fields=["credentials_email_status", "credentials_email_error_code"])
        except StaffCredentialsEmailError as exc:
            staff.refresh_from_db()
            staff.credentials_email_status = "failed"
            staff.credentials_email_error_code = exc.code
            staff.save(update_fields=["credentials_email_status", "credentials_email_error_code"])
        except Exception:
            staff.refresh_from_db()
            staff.credentials_email_status = "failed"
            staff.credentials_email_error_code = "smtp_delivery_failed"
            staff.save(update_fields=["credentials_email_status", "credentials_email_error_code"])
        return Response(StaffSerializer(staff, context={"request": request}).data)
