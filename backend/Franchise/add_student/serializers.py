from rest_framework import serializers
from django.core.exceptions import ObjectDoesNotExist
from .models import Student
from admin1.add_batch.models import Batch
from admin1.add_course.models import Course
from admin1.add_franchise.models import AddFranchise
import re

UNSET = object()


def _safe_related(instance, relation):
    try:
        return getattr(instance, relation, None)
    except ObjectDoesNotExist:
        return None


def get_user_franchise(user):
    """Resolve an optional franchise or staff one-to-one relation safely."""
    franchise = _safe_related(user, "branch") or _safe_related(user, "franchise")
    if franchise:
        return franchise

    staff_profile = _safe_related(user, "staff")
    return _safe_related(staff_profile, "franchise") if staff_profile else None


class StudentSerializer(serializers.ModelSerializer):
    batch_name = serializers.SerializerMethodField()
    course_name = serializers.CharField(source="course.name", read_only=True, allow_null=True)
    franchise = serializers.CharField(read_only=True, allow_null=True)
    franchise_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    course = serializers.PrimaryKeyRelatedField(
        queryset=Course.objects.all(), required=False, allow_null=True
    )
    batch = serializers.PrimaryKeyRelatedField(
        queryset=Batch.objects.all(), required=False, allow_null=True
    )

    class Meta:
        model = Student
        fields = [
            "id",
            "name",
            "email",
            "phone",
            "course",
            "course_name",
            "batch",
            "batch_name",
            "franchise",
            "franchise_id",
            "total_fees",
            "fees_paid",
            "status",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def get_batch_name(self, obj):
        if obj.batch and obj.batch.name:
            return re.sub(r"\s*\([^)]*\)$", "", obj.batch.name)
        return ""

    def _resolve_franchise_value(self, franchise_id, user):
        is_admin = getattr(user, "role", None) == "admin" or user.is_superuser
        own_franchise = get_user_franchise(user)

        if is_admin:
            if franchise_id is None:
                return None
            try:
                return AddFranchise.objects.get(pk=franchise_id).name
            except AddFranchise.DoesNotExist:
                raise serializers.ValidationError(
                    {"franchise_id": "The selected franchise does not exist."}
                )

        if own_franchise is None:
            raise serializers.ValidationError(
                {"franchise_id": "Your account is not linked to a franchise."}
            )
        if franchise_id is not None and int(franchise_id) != own_franchise.pk:
            raise serializers.ValidationError(
                {"franchise_id": "You can only assign students to your own franchise."}
            )
        return own_franchise.name

    def validate_batch(self, batch):
        user = self.context["request"].user
        is_admin = getattr(user, "role", None) == "admin" or user.is_superuser
        if is_admin or batch is None:
            return batch
        own_franchise = get_user_franchise(user)
        if own_franchise is None or batch.franchise != own_franchise.name:
            raise serializers.ValidationError("You can only assign a batch from your own franchise.")
        return batch

    def create(self, validated_data):
        franchise_id = validated_data.pop("franchise_id", UNSET)
        user = self.context["request"].user

        if franchise_id is not UNSET:
            validated_data["franchise"] = self._resolve_franchise_value(franchise_id, user)
        elif getattr(user, "role", None) != "admin" and not user.is_superuser:
            validated_data["franchise"] = self._resolve_franchise_value(None, user)

        return super().create(validated_data)

    def update(self, instance, validated_data):
        franchise_id = validated_data.pop("franchise_id", serializers.empty)
        user = self.context["request"].user

        if franchise_id is not serializers.empty:
            validated_data["franchise"] = self._resolve_franchise_value(franchise_id, user)

        return super().update(instance, validated_data)
