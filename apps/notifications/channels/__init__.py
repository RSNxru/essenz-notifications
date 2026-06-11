"""
Registry de canales de notificación.

Para añadir un canal nuevo: crear el módulo, implementar
NotificationChannel y registrarlo aquí. Nada más cambia.
"""
from .base import ChannelError, ChannelNotConfigured, NotificationChannel
from .discord import DiscordChannel
from .email import EmailChannel
from .telegram import TelegramChannel
from .whatsapp import WhatsAppChannel

_CHANNELS: dict[str, type[NotificationChannel]] = {
    EmailChannel.name: EmailChannel,
    TelegramChannel.name: TelegramChannel,
    DiscordChannel.name: DiscordChannel,
    WhatsAppChannel.name: WhatsAppChannel,
}


def get_channel(name: str) -> NotificationChannel:
    """Devuelve una instancia del canal `name` o lanza ChannelError."""
    try:
        return _CHANNELS[name]()
    except KeyError:
        raise ChannelError(f"Canal desconocido: {name!r}. Disponibles: {sorted(_CHANNELS)}")


__all__ = [
    "ChannelError",
    "ChannelNotConfigured",
    "NotificationChannel",
    "get_channel",
]
