import logging

from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers

from .models import Staff
from .email_service import send_staff_credentials_email
from admin1.add_franchise.models import AddFranchise

logger = logging.getLogger(__name__)
User = get_user_model()


class StaffSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email")
    franchise = serializers.PrimaryKeyRelatedField(
        queryset=AddFranchise.objects.all(),
        required=False,
        allow_null=True,
    )
    franchise_name = serializers.CharField(
        source="franchise.name",
        read_only=True,
        allow_null=True,
    )
    password = serializers.CharField(write_only=True, required=False, trim_whitespace=False)
    send_credentials = serializers.BooleanField(write_only=True, required=False, default=False)
    credentials_email_status = serializers.SerializerMethodField()

    class Meta:
        model = Staff
        fields = [
            "id",
            "name",
            "role",
            "franchise",
            "franchise_name",
            "phone",
            "salary",
            "status",
            "email",
            "password",
            "send_credentials",
            "credentials_email_status",
        ]
        read_only_fields = ["id", "franchise_name", "credentials_email_status"]

    def get_credentials_email_status(self, obj):
        # This is set only on the response object immediately after creation.
        return getattr(obj, "_credentials_email_status", "not_requested")

    def validate_email(self, value):
        user_qs = User.objects.filter(email__iexact=value)
        if self.instance and self.instance.user:
            user_qs = user_qs.exclude(pk=self.instance.user.pk)
        if user_qs.exists():
            raise serializers.ValidationError("This email is already in use.")
        return value.strip().lower()

    def validate_salary(self, value):
        if value <= 0:
            raise serializers.ValidationError("Salary must be greater than zero.")
        return value

    def validate(self, attrs):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if attrs.get("send_credentials") and user and (
            getattr(user, "role", None) != "admin" and not user.is_superuser
        ):
            raise serializers.ValidationError(
                {"send_credentials": "Only administrators can email staff login credentials."}
            )

        if self.instance is None and not attrs.get("password"):
            raise serializers.ValidationError(
                {"password": "A password is required when creating a staff login."}
            )
        if self.instance is None and len(attrs.get("password", "")) < 8:
            raise serializers.ValidationError(
                {"password": "Password must contain at least 8 characters."}
            )
        return attrs

    def create(self, validated_data):
        user_data = validated_data.pop("user")
        email = user_data["email"]
        password = validated_data.pop("password")
        send_credentials = validated_data.pop("send_credentials", False)

        # Commit the account first. An SMTP outage must never roll back staff creation.
        with transaction.atomic():
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                role="staff",
            )
            staff = Staff.objects.create(user=user, **validated_data)

        if not send_credentials:
            staff._credentials_email_status = "not_requested"
            return staff

        try:
            send_staff_credentials_email(staff, password)
            staff._credentials_email_status = "sent"
        except Exception:
            logger.exception(
                "Staff account created but credentials email failed (staff_id=%s).",
                staff.pk,
            )
            staff._credentials_email_status = "failed"

        return staff

    @transaction.atomic
    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        validated_data.pop("send_credentials", None)
        password = validated_data.pop("password", None)
        email = user_data.get("email")

        if instance.user and (email or password):
            if email:
                instance.user.email = email
                instance.user.username = email
            if password:
                instance.user.set_password(password)
            update_fields = ["email", "username"] if email else []
            if password:
                update_fields.append("password")
            instance.user.save(update_fields=update_fields)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance
