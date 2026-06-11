"""
Essenz Notifications — Modelos.

Cada notificación enviada (o intentada) queda registrada aquí.
Esto da trazabilidad/auditoría y permite reintentos manuales
desde el admin si un canal falla.
"""
from django.db import models


class Notification(models.Model):
    """Una notificación dirigida a un destinatario por un canal concreto."""

    class Channel(models.TextChoices):
        EMAIL = "email", "Email"
        TELEGRAM = "telegram", "Telegram"
        DISCORD = "discord", "Discord"
        WHATSAPP = "whatsapp", "WhatsApp"

    class Status(models.TextChoices):
        PENDING = "pending", "Pendiente"
        SENT = "sent", "Enviada"
        FAILED = "failed", "Fallida"

    channel = models.CharField("canal", max_length=20, choices=Channel.choices)
    # Email, chat_id de Telegram, número de WhatsApp... según el canal.
    # Para Discord (webhook fijo) puede quedar vacío.
    recipient = models.CharField("destinatario", max_length=255, blank=True)
    subject = models.CharField("asunto", max_length=255, blank=True)
    body = models.TextField("contenido")
    # Datos extra específicos del canal (parse_mode, embeds, template, etc.)
    metadata = models.JSONField("metadatos", default=dict, blank=True)

    status = models.CharField(
        "estado", max_length=20, choices=Status.choices, default=Status.PENDING
    )
    error_message = models.TextField("último error", blank=True)
    attempts = models.PositiveSmallIntegerField("intentos", default=0)

    created_at = models.DateTimeField("creada", auto_now_add=True)
    sent_at = models.DateTimeField("enviada", null=True, blank=True)

    class Meta:
        verbose_name = "notificación"
        verbose_name_plural = "notificaciones"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "channel"]),
        ]

    def __str__(self) -> str:
        return f"[{self.get_channel_display()}] {self.recipient or 'webhook'} — {self.get_status_display()}"
