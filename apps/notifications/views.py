"""
Essenz Notifications — API.

POST /api/notifications/send/  -> crea la notificación y la encola.
GET  /api/notifications/       -> lista (auditoría / debugging).

La vista responde de inmediato (202 Accepted): el envío real ocurre
en el worker de Celery.
"""
from rest_framework import generics, status
from rest_framework.response import Response

from .models import Notification
from .serializers import NotificationSerializer
from .tasks import send_notification


class NotificationListView(generics.ListAPIView):
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer


class NotificationSendView(generics.CreateAPIView):
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        notification = serializer.save()

        # Encola y responde sin esperar el envío
        send_notification.delay(notification.id)

        return Response(
            self.get_serializer(notification).data,
            status=status.HTTP_202_ACCEPTED,
        )
