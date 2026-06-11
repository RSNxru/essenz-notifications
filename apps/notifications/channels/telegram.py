"""Canal: Telegram (Bot API — https://core.telegram.org/bots/api)."""
import requests
from django.conf import settings

from .base import ChannelError, ChannelNotConfigured, NotificationChannel

API_URL = "https://api.telegram.org/bot{token}/sendMessage"
TIMEOUT = 15  # segundos


class TelegramChannel(NotificationChannel):
    name = "telegram"

    def send(self, recipient: str, subject: str, body: str, metadata: dict | None = None) -> None:
        token = settings.TELEGRAM_BOT_TOKEN
        if not token:
            raise ChannelNotConfigured("Falta TELEGRAM_BOT_TOKEN en el entorno.")

        metadata = metadata or {}
        text = f"*{subject}*\n\n{body}" if subject else body
        payload = {
            "chat_id": recipient,  # chat_id numérico o @canal
            "text": text,
            "parse_mode": metadata.get("parse_mode", "Markdown"),
        }
        try:
            response = requests.post(API_URL.format(token=token), json=payload, timeout=TIMEOUT)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise ChannelError(f"Fallo al enviar Telegram a {recipient}: {exc}") from exc
