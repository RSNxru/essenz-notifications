# 02 · Referencia de la API

## Convenciones

- **URL base en desarrollo:** `http://localhost:8001`
- Todo es JSON: `Content-Type: application/json`
- La documentación interactiva vive en [`/api/docs/`](http://localhost:8001/api/docs/) (Swagger) y el esquema OpenAPI en `/api/schema/`
- **Autenticación:** abierta en esta fase. El plan del ecosistema es validar aquí los JWT emitidos por essenz-auth (la clave compartida ya viaja en los tokens; solo falta el middleware)

## Endpoints REST

### `POST /api/notifications/send/` — enviar una notificación

Crea el registro y lo encola. **Responde antes de enviar** — el envío real ocurre en el worker.

**Petición:**

```json
{
  "channel": "email",
  "recipient": "persona@ejemplo.com",
  "subject": "Asunto del mensaje",
  "body": "Contenido del mensaje",
  "metadata": {}
}
```

| Campo | Obligatorio | Notas |
|---|---|---|
| `channel` | sí | `email`, `telegram`, `discord` o `whatsapp` |
| `recipient` | según canal | Email, chat_id, teléfono internacional… Discord puede ir vacío (usa el webhook global) |
| `subject` | no | Telegram/Discord/WhatsApp lo anteponen en negrita; email lo usa como asunto |
| `body` | sí | El contenido principal |
| `metadata` | no | Opciones por canal — ver [03 · Canales](03-canales.md) |

**Respuesta — `202 Accepted`:**

```json
{
  "id": 4,
  "channel": "telegram",
  "recipient": "123456789",
  "subject": "Essenz Notifications",
  "body": "Canal Telegram operativo.",
  "metadata": {},
  "status": "pending",
  "attempts": 0,
  "error_message": "",
  "created_at": "2026-06-11T23:08:03.541870Z",
  "sent_at": null
}
```

El `202` (y no `200`/`201` a secas) comunica la semántica real: *aceptado para procesar*, no *enviado*. El estado definitivo se consulta después.

**Ejemplo con PowerShell:**

```powershell
$body = '{"channel": "email", "recipient": "test@essenz.local", "subject": "Hola", "body": "Primera notificación"}'
Invoke-RestMethod -Uri "http://localhost:8001/api/notifications/send/" -Method POST -ContentType "application/json" -Body $body
```

**Ejemplo con curl:**

```bash
curl -X POST http://localhost:8001/api/notifications/send/ \
  -H "Content-Type: application/json" \
  -d '{"channel": "email", "recipient": "test@essenz.local", "subject": "Hola", "body": "Primera notificación"}'
```

### `GET /api/notifications/` — listar notificaciones

Devuelve el historial completo (más recientes primero) con su estado, intentos y errores. Es la vista de auditoría: lo mismo que muestra el admin, en JSON.

## Ciclo de vida de una notificación

```
            encolada            el canal respondió OK
 pending ──────────► (worker) ─────────────────────────► sent
                        │
                        │ ChannelError
                        ▼
                     failed ──► reintento automático (hasta 3, backoff 1s/2s/4s)
                                  │                          │
                                  ▼                          ▼
                            sent (si un               failed definitivo
                            reintento triunfa)        (error_message guardado)
```

Las fallidas definitivas pueden reencolarse desde el admin: seleccionar → acción **"Reencolar notificaciones seleccionadas"**.

## Tareas Celery (la API interna)

Para código que vive dentro del ecosistema (otros servicios, shells, señales de Django), las tareas se invocan directamente — sin pasar por HTTP.

### `send_notification(notification_id)`

La tarea genérica de despacho: carga la notificación, resuelve el canal en el registry y envía. Normalmente no se llama a mano — la usan la API y las demás tareas.

### `send_welcome_notification(recipient, name="", channel="email")`

Ejemplo de tarea *de negocio*: crea y envía la bienvenida. Pensada para dispararse cuando essenz-auth registre un usuario:

```python
from apps.notifications.tasks import send_welcome_notification
send_welcome_notification.delay("nuevo@usuario.com", name="Jesús")
# → crea la Notification y delega en send_notification
```

### `trigger_n8n_workflow(event, payload=None)`

Reenvía un evento de dominio al webhook de n8n (`N8N_WEBHOOK_URL`) para que los workflows lo orquesten:

```python
from apps.notifications.tasks import trigger_n8n_workflow
trigger_n8n_workflow.delay("user.registered", {"email": "a@b.com"})
# → POST {"event": ..., "payload": ..., "source": "essenz-notifications"} a n8n
```

Reintenta sola ante errores de red (3 intentos con backoff). Si `N8N_WEBHOOK_URL` no está configurado, descarta el evento con un aviso en el log en lugar de fallar.

### Probarlas desde el shell

```powershell
docker compose exec web python manage.py shell
```

```python
>>> from apps.notifications.tasks import send_welcome_notification
>>> r = send_welcome_notification.delay("rsva.jesus@gmail.com", name="Jesús")
>>> r.status   # 'SUCCESS' cuando el worker la procese
```
