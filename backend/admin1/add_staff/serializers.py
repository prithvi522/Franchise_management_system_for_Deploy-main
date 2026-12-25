import logging

from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers

from .models import Staff
from .email_service import StaffCredentialsEmailError, send_staff_credentials_email
from admin1.add_franchise.models import AddFranchise

logger = logging.getLogger(__name__)
User = get_user_model()


class StaffSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)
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
    credentials_email_error_code = serializers.SerializerMethodField()
    login_email = serializers.SerializerMethodField()
    login_account_created = serializers.SerializerMethodField()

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
            "credentials_email_error_code",
            "login_email",
            "login_account_created",
        ]
        read_only_fields = [
            "id",
            "franchise_name",
            "credentials_email_status",
            "credentials_email_error_code",
            "login_email",
            "login_account_created",
        ]

    def get_credentials_email_status(self, obj):
        # This is set only on the response object immediately after creation.
        return getattr(obj, "_credentials_email_status", "not_requested")

    def get_credentials_email_error_code(self, obj):
        return getattr(obj, "_credentials_email_error_code", None)

    def get_login_email(self, obj):
        return obj.user.email if obj.user_id else None

    def get_login_account_created(self, obj):
        return bool(obj.user_id)

    def validate_email(self, value):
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

        email_in_use = User.objects.filter(email__iexact=attrs.get("email", "")).exists()
        if self.instance is None and not attrs.get("password") and not email_in_use:
            raise serializers.ValidationError(
                {"password": "A password is required when creating a staff login."}
            )
        if self.instance is None and not email_in_use and attrs.get("password") and len(attrs["password"]) < 8:
            raise serializers.ValidationError(
                {"password": "Password must contain at least 8 characters."}
            )
        if (
            self.instance is None
            and not email_in_use
            and attrs.get("password")
            and attrs["password"][0] != attrs["password"][0].upper()
        ):
            raise serializers.ValidationError(
                {"password": "Password must start with an uppercase letter."}
            )
        return attrs

    def create(self, validated_data):
        email = validated_data.pop("email")
        password = validated_data.pop("password", None)
        send_credentials = validated_data.pop("send_credentials", False)

        # Commit the account first. An SMTP outage must never roll back staff creation.
        with transaction.atomic():
            if User.objects.filter(email__iexact=email).exists():
                # Emails are unique login identifiers, but may repeat as staff contact data.
                user = None
            else:
                if not password:
                    raise serializers.ValidationError(
                        {"password": "A password is required when creating a staff login."}
                    )
                user = User.objects.create_user(
                    username=email,
                    email=email,
                    password=password,
                    role="staff",
                )
            staff = Staff.objects.create(user=user, email=email, **validated_data)

        if not user:
            staff._credentials_email_status = "failed" if send_credentials else "not_requested"
            staff._credentials_email_error_code = "staff_login_unavailable" if send_credentials else None
            return staff

        if not send_credentials:
            staff._credentials_email_status = "not_requested"
            return staff

        try:
            send_staff_credentials_email(staff, password)
            staff._credentials_email_status = "sent"
            staff._credentials_email_error_code = None
        except StaffCredentialsEmailError as exc:
            staff._credentials_email_status = "failed"
            staff._credentials_email_error_code = exc.code
        except Exception as exc:
            logger.error(
                "Unexpected staff credentials email failure (staff_id=%s, exception_type=%s)",
                staff.pk,
                type(exc).__name__,
            )
            staff._credentials_email_status = "failed"
            staff._credentials_email_error_code = "smtp_delivery_failed"

        return staff

    @transaction.atomic
    def update(self, instance, validated_data):
        validated_data.pop("send_credentials", None)
        password = validated_data.pop("password", None)
        email = validated_data.get("email")

        if instance.user and (email or password):
            update_fields = []
            duplicate_login_email = email and User.objects.filter(
                email__iexact=email
            ).exclude(pk=instance.user.pk).exists()
            if email and not duplicate_login_email:
                instance.user.email = email
                instance.user.username = email
                update_fields.extend(["email", "username"])
            if password:
                instance.user.set_password(password)
                update_fields.append("password")
            if update_fields:
                instance.user.save(update_fields=update_fields)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance
