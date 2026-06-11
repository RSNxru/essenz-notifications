"""
Essenz Notifications — Tareas asíncronas de Celery.

La API solo crea registros Notification y encola tareas; todo el
trabajo de red (SMTP, Telegram, Discord, WhatsApp, n8n) ocurre aquí,
en el worker, sin bloquear las peticiones HTTP.
"""
import logging

import requests
from celery import shared_task
from django.conf import settings
from django.utils import timezone

from .channels import ChannelError, get_channel
from .models import Notification

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    autoretry_for=(ChannelError,),
    retry_backoff=True,        # 1s, 2s, 4s, ... entre reintentos
    retry_kwargs={"max_retries": 3},
)
def send_notification(self, notification_id: int) -> str:
    """
    Tarea genérica de despacho: carga la notificación, resuelve su
    canal en el registry y la envía, actualizando el estado.
    """
    notification = Notification.objects.get(pk=notification_id)
    notification.attempts += 1

    try:
        channel = get_channel(notification.channel)
        channel.send(
            recipient=notification.recipient,
            subject=notification.subject,
            body=notification.body,
            metadata=notification.metadata,
        )
    except ChannelError as exc:
        notification.status = Notification.Status.FAILED
        notification.error_message = str(exc)
        notification.save(update_fields=["status", "error_message", "attempts"])
        logger.warning("Notificación %s falló (intento %s): %s", notification_id, notification.attempts, exc)
        raise  # autoretry_for se encarga de reintentar

    notification.status = Notification.Status.SENT
    notification.error_message = ""
    notification.sent_at = timezone.now()
    notification.save(update_fields=["status", "error_message", "sent_at", "attempts"])
    logger.info("Notificación %s enviada por %s", notification_id, notification.channel)
    return f"sent:{notification_id}"


@shared_task
def send_welcome_notification(recipient: str, name: str = "", channel: str = "email") -> int:
    """
    Ejemplo de tarea de negocio: notificación de bienvenida.

    Pensada para dispararse cuando essenz-auth registra un usuario:
        send_welcome_notification.delay("nuevo@usuario.com", name="Jesús")

    Crea el registro y delega el envío real en send_notification.
    """
    display_name = name or recipient
    notification = Notification.objects.create(
        channel=channel,
        recipient=recipient,
        subject="¡Bienvenido a Essenz! 🎉",
        body=(
            f"Hola {display_name},\n\n"
            "Tu cuenta ha sido creada exitosamente en el ecosistema Essenz.\n"
            "A partir de ahora recibirás tus notificaciones por este medio.\n\n"
            "— El equipo de Essenz"
        ),
    )
    send_notification.delay(notification.id)
    return notification.id


@shared_task(
    bind=True,
    autoretry_for=(requests.RequestException,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def trigger_n8n_workflow(self, event: str, payload: dict | None = None) -> int:
    """
    Reenvía un evento de dominio al webhook de n8n para que los
    workflows (con el nodo OpenCode incluido) lo orquesten.

        trigger_n8n_workflow.delay("user.registered", {"email": "a@b.com"})
    """
    if not settings.N8N_WEBHOOK_URL:
        logger.warning("N8N_WEBHOOK_URL no configurado; evento %s descartado.", event)
        return 0

    response = requests.post(
        settings.N8N_WEBHOOK_URL,
        json={"event": event, "payload": payload or {}, "source": "essenz-notifications"},
        timeout=15,
    )
    response.raise_for_status()
    return response.status_code
