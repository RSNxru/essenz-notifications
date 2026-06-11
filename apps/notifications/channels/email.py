"""Canal: Email (SMTP vía django.core.mail)."""
from django.conf import settings
from django.core.mail import send_mail

from .base import ChannelError, NotificationChannel


class EmailChannel(NotificationChannel):
    name = "email"

    def send(self, recipient: str, subject: str, body: str, metadata: dict | None = None) -> None:
        metadata = metadata or {}
        try:
            send_mail(
                subject=subject or "Notificación de Essenz",
                message=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient],
                html_message=metadata.get("html_body"),
                fail_silently=False,
            )
        except Exception as exc:  # SMTPException, conexión, etc.
            raise ChannelError(f"Fallo al enviar email a {recipient}: {exc}") from exc
