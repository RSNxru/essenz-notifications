"""
Contrato común de todos los canales de notificación.

Cada canal concreto (email, telegram, discord, whatsapp) implementa
`send()`. Las tareas de Celery no conocen los detalles de ningún
canal: piden uno al registry por nombre y lo invocan.
"""
from abc import ABC, abstractmethod


class ChannelError(Exception):
    """Error al enviar por un canal. Celery lo usa para decidir reintentos."""


class ChannelNotConfigured(ChannelError):
    """El canal existe pero faltan credenciales/variables de entorno."""


class NotificationChannel(ABC):
    """Clase base de un canal de salida."""

    #: Identificador del canal; debe coincidir con Notification.Channel
    name: str = ""

    @abstractmethod
    def send(self, recipient: str, subject: str, body: str, metadata: dict | None = None) -> None:
        """
        Envía la notificación. Debe lanzar ChannelError (o subclase)
        ante cualquier fallo para que la tarea de Celery reintente.

        Args:
            recipient: destinatario según el canal (email, chat_id, teléfono...).
            subject: asunto/título (algunos canales lo ignoran).
            body: contenido principal del mensaje.
            metadata: opciones extra específicas del canal.
        """
        raise NotImplementedError
