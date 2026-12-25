import threading
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import transaction
from rest_framework import serializers

from .models import Staff
from admin1.add_franchise.models import AddFranchise

User = get_user_model()


def send_staff_welcome_email(email, staff_name, password):
    try:
        send_mail(
            subject="Franchise Management System Login",
            message=(
                f"Hello {staff_name},\n\n"
                "Your login details for Franchise Management System:\n"
                f"Email: {email}\n"
                f"Password: {password}\n\n"
                "Please change your password after first login."
            ),
            from_email=None,
            recipient_list=[email],
            fail_silently=True,
        )
    except Exception:
        # Email delivery must not invalidate an already-created account.
        pass


class StaffSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email")
    franchise = serializers.PrimaryKeyRelatedField(
        queryset=AddFranchise.objects.all(),
        required=False,
    )
    franchise_name = serializers.CharField(source="franchise.name", read_only=True)
    password = serializers.CharField(write_only=True, required=False, trim_whitespace=False)

    class Meta:
        model = Staff
        fields = [
            "id", "name", "role", "franchise", "franchise_name",
            "phone", "salary", "status", "email", "password",
        ]
        read_only_fields = ["id", "franchise_name"]

    def validate_email(self, value):
        user_qs = User.objects.filter(email__iexact=value)
        if self.instance and self.instance.user:
            user_qs = user_qs.exclude(pk=self.instance.user.pk)
        if user_qs.exists():
            raise serializers.ValidationError("This email is already in use.")
        return value.lower()

    def validate_salary(self, value):
        if value <= 0:
            raise serializers.ValidationError("Salary must be greater than zero.")
        return value

    def validate(self, attrs):
        if self.instance is None and not attrs.get("password"):
            raise serializers.ValidationError({"password": "A password is required when creating a staff login."})
        if self.instance is None and len(attrs.get("password", "")) < 8:
            raise serializers.ValidationError({"password": "Password must contain at least 8 characters."})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        user_data = validated_data.pop("user")
        email = user_data["email"]
        password = validated_data.pop("password")
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            role="staff",
        )
        staff = Staff.objects.create(user=user, **validated_data)

        # Run notification only after the transaction commits.
        transaction.on_commit(
            lambda: threading.Thread(
                target=send_staff_welcome_email,
                args=(email, staff.name, password),
                daemon=True,
            ).start()
        )
        return staff

    @transaction.atomic
    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        password = validated_data.pop("password", None)
        email = user_data.get("email")

        if instance.user:
            if email:
                instance.user.email = email
                instance.user.username = email
            if password:
                instance.user.set_password(password)
            if email or password:
                instance.user.save()

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance
