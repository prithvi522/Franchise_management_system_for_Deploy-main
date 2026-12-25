from django.contrib.auth import authenticate, login
from django.core.exceptions import ObjectDoesNotExist
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.core.mail import EmailMultiAlternatives
from django.conf import settings
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
import logging
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.throttling import AnonRateThrottle
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()
logger = logging.getLogger(__name__)


def _safe_related(instance, relation):
    try:
        return getattr(instance, relation, None)
    except ObjectDoesNotExist:
        return None


def _user_franchise_payload(user):
    """Return JSON-safe franchise metadata for each account type."""
    franchise = _safe_related(user, "branch")
    if franchise is None:
        franchise = _safe_related(user, "franchise")
    if franchise is None:
        staff_profile = _safe_related(user, "staff")
        franchise = _safe_related(staff_profile, "franchise") if staff_profile else None

    if franchise is None:
        return None
    return {"id": franchise.pk, "name": franchise.name}


class LoginRateThrottle(AnonRateThrottle):
    scope = "login"


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([LoginRateThrottle])
def login_view(request):
    email = str(request.data.get("email", "")).strip().lower()
    password = request.data.get("password", "")
    role = request.data.get("role")

    if not email or not password or not role:
        return Response(
            {"success": False, "error": "Email, password and role are required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    user = authenticate(request._request, username=email, password=password)
    if user is None or not user.is_active:
        return Response({"success": False, "error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

    if user.role != role:
        return Response({"success": False, "error": "Role mismatch"}, status=status.HTTP_403_FORBIDDEN)

    login(request._request, user)
    refresh = RefreshToken.for_user(user)
    role_redirects = {
        "admin": "/admin/dashboard",
        "franchise_head": "/franchise/dashboard",
        "staff": "/staff/dashboard",
    }

    return Response(
        {
            "success": True,
            "message": f"Welcome {user.role}!",
            "role": user.role,
            "branch": _user_franchise_payload(user),
            "email": user.email,
            "redirect_url": role_redirects.get(user.role, "/login"),
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "password_change_required": user.password_change_required,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def change_password(request):
    user = request.user
    current_password = request.data.get("current_password")
    new_password = request.data.get("new_password")

    if not current_password or not new_password:
        return Response(
            {"error": "Current and new passwords are required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not user.check_password(current_password):
        return Response(
            {"error": "Current password is incorrect"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        validate_password(new_password, user=user)
    except ValidationError as exc:
        return Response({"error": list(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)

    user.set_password(new_password)
    user.password_change_required = False
    user.save(update_fields=["password", "password_change_required"])
    return Response(
        {"message": "Password updated successfully"},
        status=status.HTTP_200_OK,
    )


class PasswordResetRequestAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        user = User.objects.filter(email__iexact=email, is_active=True).first() if email else None
        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_url = f"{settings.PASSWORD_RESET_URL}?uid={uid}&token={token}"
            plain = (
                f"Hello,\n\nUse this link to choose a new password:\n{reset_url}\n\n"
                "If you did not request a password reset, ignore this email.\n"
            )
            html = (
                '<p>Hello,</p><p>Use this link to choose a new password:</p>'
                f'<p><a href="{reset_url}">Reset password</a></p>'
                '<p>If you did not request a password reset, ignore this email.</p>'
            )
            try:
                message = EmailMultiAlternatives(
                    subject="Reset your Shorat Innovations password",
                    body=plain,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=[user.email],
                )
                message.attach_alternative(html, "text/html")
                message.send(fail_silently=False)
            except Exception as exc:
                logger.error(
                    "Password reset email failed (user_id=%s, exception_type=%s)",
                    user.pk,
                    type(exc).__name__,
                )
        return Response(
            {"detail": "If an active account matches that email, password reset instructions have been sent."},
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        uid = request.data.get("uid", "")
        token = request.data.get("token", "")
        new_password = request.data.get("new_password", "")
        try:
            user_id = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=user_id, is_active=True)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            user = None
        if not user or not default_token_generator.check_token(user, token):
            return Response({"detail": "This password reset link is invalid or has expired."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            validate_password(new_password, user=user)
        except ValidationError as exc:
            return Response({"new_password": list(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)
        user.set_password(new_password)
        user.password_change_required = False
        user.save(update_fields=["password", "password_change_required"])
        return Response({"detail": "Password updated. You can now sign in."}, status=status.HTTP_200_OK)
