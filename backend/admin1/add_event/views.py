from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated

from .models import Event
from .serializers import EventSerializer


class EventViewSet(viewsets.ModelViewSet):
    queryset = Event.objects.all().order_by("start_date", "name")
    serializer_class = EventSerializer
    permission_classes = [IsAuthenticated]

    def _require_admin(self):
        user = self.request.user
        if getattr(user, "role", None) != "admin" and not user.is_superuser:
            raise PermissionDenied("Only administrators can create, update or delete events.")

    def perform_create(self, serializer):
        self._require_admin()
        serializer.save()

    def perform_update(self, serializer):
        self._require_admin()
        serializer.save()

    def perform_destroy(self, instance):
        self._require_admin()
        instance.delete()
