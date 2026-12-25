from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Notification
from .serializers import NotificationSerializer


def _require_admin(request):
    user = request.user
    return getattr(user, "role", None) == "admin" or user.is_superuser


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def list_notifications(request):
    if not _require_admin(request):
        return Response(
            {"detail": "Only administrators can view system-wide notifications."},
            status=status.HTTP_403_FORBIDDEN,
        )
    notifications = Notification.objects.all().order_by("-created_at")
    return Response(NotificationSerializer(notifications, many=True).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def mark_read(request, pk):
    if not _require_admin(request):
        return Response(
            {"detail": "Only administrators can update system-wide notifications."},
            status=status.HTTP_403_FORBIDDEN,
        )
    notification = get_object_or_404(Notification, pk=pk)
    notification.is_read = True
    notification.save(update_fields=["is_read"])
    return Response({"status": "ok", "id": pk, "is_read": True})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def mark_all_read(request):
    if not _require_admin(request):
        return Response(
            {"detail": "Only administrators can update system-wide notifications."},
            status=status.HTTP_403_FORBIDDEN,
        )
    Notification.objects.filter(is_read=False).update(is_read=True)
    return Response({"status": "success"})
