"""Canal: WhatsApp (Meta Cloud API — https://developers.facebook.com/docs/whatsapp/cloud-api)."""
import requests
from django.conf import settings

from .base import ChannelError, ChannelNotConfigured, NotificationChannel

API_URL = "https://graph.facebook.com/v21.0/{phone_number_id}/messages"
TIMEOUT = 15  # segundos


class WhatsAppChannel(NotificationChannel):
    name = "whatsapp"

    def send(self, recipient: str, subject: str, body: str, metadata: dict | None = None) -> None:
        token = settings.WHATSAPP_ACCESS_TOKEN
        phone_number_id = settings.WHATSAPP_PHONE_NUMBER_ID
        if not token or not phone_number_id:
            raise ChannelNotConfigured(
                "Faltan WHATSAPP_ACCESS_TOKEN y/o WHATSAPP_PHONE_NUMBER_ID en el entorno."
            )

        text = f"*{subject}*\n\n{body}" if subject else body
        payload = {
            "messaging_product": "whatsapp",
            "to": recipient,  # número en formato internacional, ej. 5215512345678
            "type": "text",
            "text": {"body": text},
        }
        try:
            response = requests.post(
                API_URL.format(phone_number_id=phone_number_id),
                json=payload,
                headers={"Authorization": f"Bearer {token}"},
                timeout=TIMEOUT,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise ChannelError(f"Fallo al enviar WhatsApp a {recipient}: {exc}") from exc
