from django.contrib.auth import authenticate, login
from django.core.exceptions import ObjectDoesNotExist
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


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


@csrf_exempt
def login_view(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "Invalid request method"}, status=405)

    try:
        data = json.loads(request.body or "{}")
        email = str(data.get("email", "")).strip().lower()
        password = data.get("password", "")
        role = data.get("role")
    except (TypeError, ValueError):
        return JsonResponse({"success": False, "error": "Invalid request body"}, status=400)

    if not email or not password or not role:
        return JsonResponse(
            {"success": False, "error": "Email, password and role are required."},
            status=400,
        )

    user = authenticate(request, username=email, password=password)
    if user is None or not user.is_active:
        return JsonResponse({"success": False, "error": "Invalid credentials"}, status=401)

    if user.role != role:
        return JsonResponse({"success": False, "error": "Role mismatch"}, status=403)

    login(request, user)
    refresh = RefreshToken.for_user(user)
    role_redirects = {
        "admin": "/admin/dashboard",
        "franchise_head": "/franchise/dashboard",
        "staff": "/staff/dashboard",
    }

    return JsonResponse(
        {
            "success": True,
            "message": f"Welcome {user.role}!",
            "role": user.role,
            "branch": _user_franchise_payload(user),
            "email": user.email,
            "redirect_url": role_redirects.get(user.role, "/login"),
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }
    )


from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status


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

    if len(new_password) < 8:
        return Response(
            {"error": "New password must contain at least 8 characters."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not user.check_password(current_password):
        return Response(
            {"error": "Current password is incorrect"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    user.set_password(new_password)
    user.save(update_fields=["password"])
    return Response(
        {"message": "Password updated successfully"},
        status=status.HTTP_200_OK,
    )
