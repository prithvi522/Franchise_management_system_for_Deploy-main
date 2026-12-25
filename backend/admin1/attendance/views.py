from django.db import transaction
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from admin1.add_staff.models import Staff
from Franchise.add_student.models import Student
from .models import StaffAttendance, StudentAttendance
from .serializers import StaffAttendanceSerializer, StudentAttendanceSerializer


def _is_admin(user):
    return getattr(user, "role", None) == "admin" or user.is_superuser


def _safe_related(instance, relation):
    try:
        return getattr(instance, relation, None)
    except ObjectDoesNotExist:
        return None


def _get_user_franchise(user):
    franchise = _safe_related(user, "branch") or _safe_related(user, "franchise")
    if franchise:
        return franchise
    staff_profile = _safe_related(user, "staff")
    return _safe_related(staff_profile, "franchise") if staff_profile else None


def _requested_month(request):
    raw_month = request.query_params.get("month")
    if not raw_month:
        return timezone.localdate().month
    try:
        month = int(raw_month)
    except (TypeError, ValueError):
        raise ValidationError({"month": "Month must be an integer from 1 to 12."})
    if not 1 <= month <= 12:
        raise ValidationError({"month": "Month must be between 1 and 12."})
    return month


def _requested_year(request):
    raw_year = request.query_params.get("year")
    if not raw_year:
        return timezone.localdate().year
    try:
        year = int(raw_year)
    except (TypeError, ValueError):
        raise ValidationError({"year": "Year must be a four-digit integer."})
    if not 2000 <= year <= 2100:
        raise ValidationError({"year": "Year must be between 2000 and 2100."})
    return year


class StaffAttendanceViewSet(viewsets.ModelViewSet):
    serializer_class = StaffAttendanceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = StaffAttendance.objects.select_related("staff")
        if _is_admin(user):
            pass
        elif getattr(user, "role", None) == "staff":
            queryset = queryset.filter(staff__user=user)
        else:
            franchise = _get_user_franchise(user)
            if not franchise:
                return queryset.none()
            queryset = queryset.filter(branch=franchise.name)

        date = self.request.query_params.get("date")
        branch = self.request.query_params.get("branch")
        staff_id = self.request.query_params.get("staff")
        if date:
            queryset = queryset.filter(date=date)
        if branch and _is_admin(user):
            queryset = queryset.filter(branch=branch)
        if staff_id:
            queryset = queryset.filter(staff_id=staff_id)
        return queryset.order_by("-date", "staff__name")

    def create(self, request, *args, **kwargs):
        user = request.user
        is_admin = _is_admin(user)
        if not is_admin and getattr(user, "role", None) != "franchise_head":
            raise PermissionDenied("Only administrators or franchise heads can record staff attendance.")

        franchise = None if is_admin else _get_user_franchise(user)
        if not is_admin and franchise is None:
            raise PermissionDenied("Your account is not linked to a franchise.")

        payload = request.data if isinstance(request.data, list) else [request.data]
        results = []
        with transaction.atomic():
            for record in payload:
                staff_id = record.get("staff")
                date = record.get("date")
                if not staff_id or not date:
                    raise ValidationError({"detail": "Each attendance record requires staff and date."})

                try:
                    staff_member = Staff.objects.select_related("franchise").get(pk=staff_id)
                except Staff.DoesNotExist:
                    raise ValidationError({"staff": f"Staff ID {staff_id} does not exist."})

                if not is_admin and staff_member.franchise_id != franchise.pk:
                    raise PermissionDenied("You cannot record attendance for staff from another franchise.")

                branch_name = staff_member.franchise.name if staff_member.franchise else "Unassigned"
                obj, _created = StaffAttendance.objects.update_or_create(
                    staff=staff_member,
                    date=date,
                    defaults={
                        "in_time": record.get("in_time"),
                        "out_time": record.get("out_time"),
                        "status": record.get("status"),
                        "branch": branch_name,
                    },
                )
                results.append(self.get_serializer(obj).data)

        return Response(results, status=status.HTTP_200_OK)

    def perform_update(self, serializer):
        user = self.request.user
        if not _is_admin(user) and getattr(user, "role", None) != "franchise_head":
            raise PermissionDenied("Staff attendance records are read-only for staff accounts.")

        if not _is_admin(user):
            franchise = _get_user_franchise(user)
            staff_member = serializer.validated_data.get("staff", serializer.instance.staff)
            if not franchise or staff_member.franchise_id != franchise.pk:
                raise PermissionDenied("You cannot reassign attendance to staff from another franchise.")
            serializer.save(
                staff=staff_member,
                branch=staff_member.franchise.name if staff_member.franchise else "Unassigned",
            )
            return

        staff_member = serializer.validated_data.get("staff", serializer.instance.staff)
        serializer.save(
            branch=staff_member.franchise.name if staff_member.franchise else "Unassigned"
        )

    def perform_destroy(self, instance):
        user = self.request.user
        if not _is_admin(user) and getattr(user, "role", None) != "franchise_head":
            raise PermissionDenied("Staff attendance records are read-only for staff accounts.")
        instance.delete()


class StudentAttendanceViewSet(viewsets.ModelViewSet):
    serializer_class = StudentAttendanceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = StudentAttendance.objects.select_related("student")
        if _is_admin(user):
            pass
        elif getattr(user, "role", None) == "franchise_head":
            franchise = _get_user_franchise(user)
            if not franchise:
                return queryset.none()
            queryset = queryset.filter(student__franchise=franchise.name)
        else:
            return queryset.none()

        date = self.request.query_params.get("date")
        branch = self.request.query_params.get("branch")
        batch = self.request.query_params.get("batch")
        student_id = self.request.query_params.get("student")
        if date:
            queryset = queryset.filter(date=date)
        if branch and _is_admin(user):
            queryset = queryset.filter(branch=branch)
        if batch:
            queryset = queryset.filter(batch=batch)
        if student_id:
            queryset = queryset.filter(student_id=student_id)
        return queryset.order_by("-date", "student__name")

    def create(self, request, *args, **kwargs):
        user = request.user
        is_admin = _is_admin(user)
        if not is_admin and getattr(user, "role", None) != "franchise_head":
            raise PermissionDenied("Only administrators or franchise heads can record student attendance.")

        franchise = None if is_admin else _get_user_franchise(user)
        if not is_admin and franchise is None:
            raise PermissionDenied("Your account is not linked to a franchise.")

        payload = request.data if isinstance(request.data, list) else [request.data]
        results = []
        with transaction.atomic():
            for record in payload:
                student_id = record.get("student")
                date = record.get("date")
                if not student_id or not date:
                    raise ValidationError({"detail": "Each attendance record requires student and date."})

                try:
                    student = Student.objects.select_related("batch").get(pk=student_id)
                except Student.DoesNotExist:
                    raise ValidationError({"student": f"Student ID {student_id} does not exist."})

                if not is_admin and student.franchise != franchise.name:
                    raise PermissionDenied("You cannot record attendance for a student from another franchise.")

                branch_name = student.franchise or (record.get("branch") if is_admin else franchise.name) or "Unassigned"
                batch_name = student.batch.name if student.batch_id else record.get("batch")
                obj, _created = StudentAttendance.objects.update_or_create(
                    student=student,
                    date=date,
                    defaults={
                        "in_time": record.get("in_time"),
                        "out_time": record.get("out_time"),
                        "status": record.get("status"),
                        "branch": branch_name,
                        "batch": batch_name,
                    },
                )
                results.append(self.get_serializer(obj).data)

        return Response(results, status=status.HTTP_200_OK)

    def perform_update(self, serializer):
        user = self.request.user
        if not _is_admin(user) and getattr(user, "role", None) != "franchise_head":
            raise PermissionDenied("Student attendance records are read-only for this account.")

        student = serializer.validated_data.get("student", serializer.instance.student)
        if not _is_admin(user):
            franchise = _get_user_franchise(user)
            if not franchise or student.franchise != franchise.name:
                raise PermissionDenied("You cannot reassign attendance to a student from another franchise.")

        branch_name = student.franchise or "Unassigned"
        batch_name = student.batch.name if student.batch_id else None
        serializer.save(branch=branch_name, batch=batch_name)

    def perform_destroy(self, instance):
        user = self.request.user
        if not _is_admin(user) and getattr(user, "role", None) != "franchise_head":
            raise PermissionDenied("Student attendance records are read-only for this account.")
        instance.delete()


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def monthly_summary(request):
    month = _requested_month(request)
    year = _requested_year(request)
    user = request.user
    records = StaffAttendance.objects.filter(date__month=month, date__year=year)

    if _is_admin(user):
        branch = request.query_params.get("branch")
        if branch:
            records = records.filter(branch=branch)
        staff_id = request.query_params.get("staff")
        if staff_id:
            records = records.filter(staff_id=staff_id)
    elif getattr(user, "role", None) == "staff":
        records = records.filter(staff__user=user)
    else:
        franchise = _get_user_franchise(user)
        if not franchise:
            records = records.none()
        else:
            records = records.filter(branch=franchise.name)

    summary = records.values("staff__id", "staff__name").annotate(
        present=Count("id", filter=Q(status="Present")),
        absent=Count("id", filter=Q(status="Absent")),
        half_day=Count("id", filter=Q(status="Half Day")),
        wfh=Count("id", filter=Q(status="WFH")),
    )
    return Response(summary)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def student_monthly_summary(request):
    month = _requested_month(request)
    year = _requested_year(request)
    user = request.user
    records = StudentAttendance.objects.filter(date__month=month, date__year=year)

    if _is_admin(user):
        branch = request.query_params.get("branch")
        if branch:
            records = records.filter(branch=branch)
    elif getattr(user, "role", None) == "franchise_head":
        franchise = _get_user_franchise(user)
        if not franchise:
            records = records.none()
        else:
            records = records.filter(student__franchise=franchise.name)
    else:
        records = records.none()

    summary = records.values("student__id", "student__name").annotate(
        present=Count("id", filter=Q(status="Present")),
        absent=Count("id", filter=Q(status="Absent")),
        half_day=Count("id", filter=Q(status="Half Day")),
        leave=Count("id", filter=Q(status="Leave")),
    )
    return Response(summary)
