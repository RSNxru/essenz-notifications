# 03 · Canales

## Resumen

| Canal | `recipient` | Credenciales en `.env` | Coste |
|---|---|---|---|
| `email` | dirección de correo | `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` (+ `EMAIL_BACKEND` para SMTP real) | Gratis (Gmail) |
| `telegram` | chat_id numérico o `@canal` | `TELEGRAM_BOT_TOKEN` | Gratis |
| `discord` | URL de webhook (o vacío = global) | `DISCORD_WEBHOOK_URL` | Gratis |
| `whatsapp` | teléfono internacional (`5215512345678`) | `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID` | Por mensaje de plantilla (ver abajo) |

Las credenciales viven **solo en `.env`**, que está en `.gitignore` — nunca se versionan. Tras cambiar el `.env` hay que recrear los contenedores: `docker compose up -d --force-recreate web celery_worker`.

---

## Email (SMTP)

Implementado sobre `django.core.mail`, así que funciona con cualquier SMTP (Gmail, Outlook, SendGrid…).

**Comportamiento por defecto en desarrollo:** los emails **se imprimen en la consola del worker** (backend de consola). Así se prueba el flujo completo sin credenciales ni riesgo de enviar a nadie real.

**Para enviar de verdad con Gmail:**

1. Activa la verificación en 2 pasos en la cuenta de Google
2. Crea una *contraseña de aplicación* en <https://myaccount.google.com/apppasswords> (16 letras; los espacios que muestra Google son decorativos)
3. En el `.env`:

```env
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=tu-cuenta@gmail.com
EMAIL_HOST_PASSWORD=la-clave-de-16-letras
DEFAULT_FROM_EMAIL=Essenz <tu-cuenta@gmail.com>
```

> `DEFAULT_FROM_EMAIL` debe ser la misma cuenta autenticada — Gmail reescribe o rechaza remitentes ajenos.

**`metadata` que entiende:** `{"html_body": "<h1>…</h1>"}` envía versión HTML además del texto plano.

---

## Telegram (Bot API)

El canal más simple de toda la lista, y el recomendado para **alertas internas** (errores, registros, eventos de operación).

**Configuración (3 minutos):**

1. En Telegram, abre un chat con **@BotFather** → `/newbot` → nombre y username (debe terminar en `bot`)
2. Copia el token que te da (cópialo, no lo transcribas: 45 caracteres sensibles a mayúsculas) y ponlo en el `.env`:

```env
TELEGRAM_BOT_TOKEN=1234567890:AAE-ejemplo-token-de-botfather
```

3. **El destinatario debe escribirle primero al bot** (limitación de Telegram: los bots no inician conversaciones). Tras ese primer "hola", su chat_id queda disponible:

```powershell
Invoke-RestMethod -Uri "https://api.telegram.org/bot<TOKEN>/getUpdates"
# → result[..].message.chat.id  ← ese número es el recipient
```

**`metadata` que entiende:** `{"parse_mode": "Markdown"}` (por defecto) o `"HTML"`.

---

## Discord (webhook entrante)

No requiere bot: Discord permite crear una URL de webhook por canal del servidor.

**Configuración:** en el servidor de Discord → Ajustes del canal → Integraciones → Webhooks → Nuevo webhook → copiar URL:

```env
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/...
```

El campo `recipient` puede ir **vacío** (usa el webhook global del `.env`) o traer **otra URL de webhook** para enviar a un canal distinto por mensaje.

**`metadata` que entiende:** `{"username": "Essenz"}` (nombre que muestra el mensaje) y `{"embeds": [...]}` (tarjetas enriquecidas con el formato nativo de Discord).

---

## WhatsApp (Meta Cloud API)

El canal para **clientes finales** — en Latinoamérica todo el mundo lo tiene. A cambio, es el único con burocracia y coste.

**Lo esencial del modelo (desde julio de 2025):**

- Iniciar tú la conversación requiere **plantillas pre-aprobadas por Meta**, cobradas por mensaje según categoría y país (utilidad ≈ $0.02 USD en Chile, $0.009 en México; marketing cuesta 3–4×)
- **Responder es gratis**: si el cliente escribe primero, hay 24 h de mensajes libres sin costo
- **El modo desarrollador es gratis**: número de prueba + hasta 5 destinatarios registrados

**Configuración (modo prueba):**

1. Cuenta en <https://developers.facebook.com> → crear app tipo *Business*
2. Añadir el producto **WhatsApp** → copiar el token temporal y el *Phone Number ID*
3. Registrar los teléfonos de prueba (máximo 5)

```env
WHATSAPP_ACCESS_TOKEN=EAAG...
WHATSAPP_PHONE_NUMBER_ID=123456789012345
```

El `recipient` es el teléfono en formato internacional sin `+` (ej. `5215512345678`).

> Decisión del proyecto: este canal queda programado pero **sin activar hasta que exista un caso de uso con clientes reales** (Nivel 2 del ecosistema). Para alertas internas, Telegram hace lo mismo gratis.

---

## Añadir un canal nuevo

El patrón registry hace que sean tres pasos y ningún cambio en tareas, vistas ni admin:

1. **Crear el módulo** `apps/notifications/channels/sms.py` implementando el contrato:

```python
from .base import ChannelError, NotificationChannel

class SmsChannel(NotificationChannel):
    name = "sms"

    def send(self, recipient, subject, body, metadata=None):
        ...  # ante cualquier fallo: raise ChannelError("...")
```

2. **Registrarlo** en `_CHANNELS` dentro de `channels/__init__.py`
3. **Añadir la opción** en `Notification.Channel` (models.py) y migrar

La regla de oro del contrato: `send()` **o termina bien o lanza `ChannelError`** — nunca devuelve códigos de error. De ese contrato dependen los reintentos automáticos de Celery.
