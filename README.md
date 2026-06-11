# Essenz Notifications

Sistema de notificaciones unificado del ecosistema **Essenz** (Nivel 1 — Fundación, Proyecto 2).
Recibe eventos (vía API o desde otros servicios como `essenz-auth`), los procesa en segundo
plano con **Celery + Redis** y los despacha por **Email, Telegram, Discord o WhatsApp**.
**n8n** (con el nodo comunitario [n8n-nodes-opencode](https://github.com/ssccio/n8n-nodes-opencode))
actúa como orquestador de flujos.

## Documentación

La documentación completa vive en [`docs/`](docs/README.md):

| Documento | Contenido |
|---|---|
| [01 · Arquitectura](docs/01-arquitectura.md) | Stack, estructura, modelo de datos y decisiones de diseño |
| [02 · Referencia de la API](docs/02-api.md) | Endpoints y tareas Celery con ejemplos |
| [03 · Canales](docs/03-canales.md) | Email, Telegram, Discord, WhatsApp y cómo añadir más |
| [04 · Integración con n8n](docs/04-n8n.md) | El orquestador, el nodo OpenCode y el webhook de eventos |
| [05 · Operaciones](docs/05-operaciones.md) | Comandos, variables de entorno y solución de problemas |

## Stack

| Componente | Rol |
|---|---|
| Django + DRF | API de notificaciones y registro/auditoría |
| Celery | Procesamiento asíncrono (worker) |
| Redis | Message broker y backend de resultados |
| n8n (custom) | Orquestación de workflows, con `n8n-nodes-opencode` auto-instalado |
| Docker Compose | Levanta los 4 contenedores simultáneamente |

## Estructura de directorios

```
essenz-notifications/
├── config/                      # Proyecto Django
│   ├── __init__.py              # Expone celery_app (integración Celery↔Django)
│   ├── celery.py                # Instancia de Celery + autodiscover_tasks
│   ├── settings/
│   │   ├── base.py              # Común: Celery, canales, n8n, DRF
│   │   ├── development.py       # DEBUG, email por consola
│   │   └── production.py        # SMTP real, cabeceras de seguridad
│   ├── urls.py / wsgi.py / asgi.py
├── apps/
│   └── notifications/
│       ├── channels/            # Estrategia por canal (registry)
│       │   ├── base.py          # NotificationChannel (ABC) + ChannelError
│       │   ├── email.py         # SMTP (django.core.mail)
│       │   ├── telegram.py      # Bot API
│       │   ├── discord.py       # Webhook entrante
│       │   └── whatsapp.py      # Meta Cloud API
│       ├── models.py            # Notification (trazabilidad + estado)
│       ├── tasks.py             # send_notification, send_welcome_notification, trigger_n8n_workflow
│       ├── serializers.py / views.py / urls.py / admin.py
├── n8n/
│   ├── Dockerfile               # Extiende n8nio/n8n (instala git)
│   └── docker-entrypoint-custom.sh  # Instala n8n-nodes-opencode al arrancar
├── docker-compose.yml           # web + celery_worker + redis + n8n
├── Dockerfile                   # Imagen compartida por web y worker
├── requirements.txt
└── .env / .env.example
```

## Arranque rápido

```bash
cd essenz-notifications
docker compose up --build
```

Servicios disponibles:

| URL | Servicio |
|---|---|
| http://localhost:8001/api/docs/ | Swagger de la API |
| http://localhost:8001/admin/ | Admin de Django |
| http://localhost:5678 | n8n (primer arranque pide crear cuenta owner) |
| localhost:6379 | Redis |

> El puerto del host es **8001** para no chocar con `essenz-auth` (8000).

## Probar el flujo asíncrono

**1. Encolar una notificación vía API** (responde `202 Accepted` de inmediato):

```bash
curl -X POST http://localhost:8001/api/notifications/send/ \
  -H "Content-Type: application/json" \
  -d '{"channel": "email", "recipient": "test@essenz.local", "subject": "Hola", "body": "Primera notificación"}'
```

**2. Ver el envío en el worker** (en dev el email se imprime en consola):

```bash
docker compose logs -f celery_worker
```

**3. Probar la tarea de bienvenida desde el shell de Django:**

```bash
docker compose exec web python manage.py shell
>>> from apps.notifications.tasks import send_welcome_notification
>>> send_welcome_notification.delay("nuevo@usuario.com", name="Jesús")
```

## Verificar el nodo OpenCode en n8n

1. Abre http://localhost:5678 y crea la cuenta owner.
2. En un workflow nuevo, busca **"opencode"** en el panel de nodos: debe aparecer
   el nodo comunitario instalado automáticamente por el entrypoint.
3. Los logs del contenedor muestran la instalación:
   `docker compose logs n8n | grep essenz`

## Integración con n8n desde Django

La tarea `trigger_n8n_workflow` reenvía eventos de dominio al webhook configurado
en `N8N_WEBHOOK_URL` (por defecto `http://n8n:5678/webhook/essenz-events`):

```python
from apps.notifications.tasks import trigger_n8n_workflow
trigger_n8n_workflow.delay("user.registered", {"email": "a@b.com"})
```

Crea en n8n un workflow con un nodo **Webhook** (path `essenz-events`, método POST)
y encadena lo que necesites — incluido el nodo OpenCode.

## Añadir un canal nuevo

1. Crear `apps/notifications/channels/<canal>.py` implementando `NotificationChannel`.
2. Registrarlo en `_CHANNELS` dentro de `apps/notifications/channels/__init__.py`.
3. Añadir la opción en `Notification.Channel` (models.py) y migrar.

Nada más cambia: tareas, vistas y admin funcionan igual para cualquier canal.
