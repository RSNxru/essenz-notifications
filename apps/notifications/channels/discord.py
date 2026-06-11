"""Canal: Discord (webhook entrante del servidor/canal)."""
import requests
from django.conf import settings

from .base import ChannelError, ChannelNotConfigured, NotificationChannel

TIMEOUT = 15  # segundos


class DiscordChannel(NotificationChannel):
    name = "discord"

    def send(self, recipient: str, subject: str, body: str, metadata: dict | None = None) -> None:
        # `recipient` puede traer un webhook específico; si no, se usa el global
        webhook_url = recipient or settings.DISCORD_WEBHOOK_URL
        if not webhook_url:
            raise ChannelNotConfigured("Falta DISCORD_WEBHOOK_URL en el entorno.")

        metadata = metadata or {}
        payload: dict = {
            "content": f"**{subject}**\n{body}" if subject else body,
            "username": metadata.get("username", "Essenz"),
        }
        if "embeds" in metadata:
            payload["embeds"] = metadata["embeds"]

        try:
            response = requests.post(webhook_url, json=payload, timeout=TIMEOUT)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise ChannelError(f"Fallo al enviar a Discord: {exc}") from exc
