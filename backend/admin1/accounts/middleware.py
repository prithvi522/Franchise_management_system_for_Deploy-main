from django.http import JsonResponse
from django.contrib.auth.models import AnonymousUser
from rest_framework.request import Request
from rest_framework_simplejwt.authentication import JWTAuthentication


class RequireInitialPasswordChangeMiddleware:
    """Limit temporary-password accounts to the authenticated change-password API."""

    allowed_paths = {
        "/api/accounts/login/",
        "/api/accounts/change-password/",
        "/api/accounts/password-reset/request/",
        "/api/accounts/password-reset/confirm/",
        "/api/token/refresh/",
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/api/") and request.path not in self.allowed_paths:
            user = getattr(request, "user", AnonymousUser())
            if not user.is_authenticated:
                try:
                    authenticated = JWTAuthentication().authenticate(Request(request))
                    user = authenticated[0] if authenticated else user
                except Exception:
                    user = AnonymousUser()
            if user.is_authenticated and getattr(user, "password_change_required", False):
                return JsonResponse(
                    {"detail": "Change your initial password before using the system."},
                    status=403,
                )
        return self.get_response(request)
