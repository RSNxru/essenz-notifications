# 01 · Arquitectura

## Qué es Essenz Notifications

Essenz Notifications es el **sistema nervioso de mensajes** del ecosistema Essenz: la única pieza que sabe *cómo* hablarle a las personas. Cualquier servicio del ecosistema (essenz-auth, los futuros servicios de negocio del Nivel 2…) le entrega un mensaje y un destinatario, y este servicio se encarga del resto: elegir el canal, enviarlo, reintentar si falla y dejar constancia de todo.

Su principio rector es que **la API nunca espera por la red**. Enviar un email puede tardar segundos; un endpoint HTTP no puede permitírselo. Por eso la API solo registra la notificación y la encola — el envío real ocurre en un *worker* aparte, en segundo plano.

## Stack tecnológico

| Componente | Tecnología | Rol |
|---|---|---|
| Framework web | Django 5.2 | ORM, admin, migraciones, seguridad base |
| API REST | Django REST Framework 3.16 | Serialización, validación, documentación |
| Tareas asíncronas | Celery 5.5 | Worker que procesa los envíos en segundo plano |
| Message broker | Redis 7 | Cola de tareas y backend de resultados de Celery |
| Orquestación | n8n (imagen personalizada) | Workflows visuales; recibe eventos de Django vía webhook |
| Documentación | drf-spectacular | OpenAPI 3 generado desde el código (Swagger) |
| Contenedores | Docker + Docker Compose | Entorno reproducible: web + worker + redis + n8n |

## Diagrama de arquitectura

![Arquitectura](img/arquitectura.svg)

Cuatro contenedores en una red interna de Docker:

- **`essenz_notifications_web`** — la API Django (puerto **8001** en el host, para convivir con essenz-auth en el 8000). En desarrollo corre `runserver` con el código montado como volumen: cualquier cambio en un `.py` recarga solo.
- **`essenz_notifications_celery`** — el worker de Celery. **Usa exactamente la misma imagen que web**; solo cambia el comando (`celery -A config worker`). Comparte el volumen de código, así que también se recarga… reiniciándolo (`docker compose restart celery_worker`), porque Celery no tiene autoreload.
- **`essenz_notifications_redis`** — el broker. La cola `notifications` vive aquí; un *healthcheck* impide que web y worker arranquen antes que Redis.
- **`essenz_notifications_n8n`** — n8n con el nodo comunitario OpenCode instalado automáticamente al arrancar (ver [04 · n8n](04-n8n.md)).

Los datos persisten en volúmenes (`redis_data`, `n8n_data`) y en `db.sqlite3` montado desde el host: **apagar los contenedores no borra nada**.

## El viaje de una notificación

![Flujo de una notificación](img/flujo-notificacion.svg)

1. Un cliente hace `POST /api/notifications/send/` (o una tarea crea la notificación directamente).
2. La API valida, **guarda la fila con estado `pending`** y encola `send_notification(id)`. Responde `202 Accepted` de inmediato — total: milisegundos.
3. El worker toma la tarea de Redis, busca el canal en el *registry* y llama a su `send()`.
4. Si sale bien → estado `sent` con fecha de envío. Si el canal lanza `ChannelError` → estado `failed`, se registra el error y **Celery reintenta hasta 3 veces con backoff exponencial** (1s, 2s, 4s).
5. Todo queda auditado en la tabla: cuántos intentos, cuál fue el último error, cuándo se envió.

## Estructura del proyecto

```
essenz-notifications/
├── config/                          # El "proyecto" Django
│   ├── __init__.py                  # Expone celery_app al arrancar Django
│   ├── celery.py                    # Instancia de Celery + autodiscover de tareas
│   ├── settings/
│   │   ├── base.py                  # Común: Celery, canales, n8n, DRF, DB
│   │   ├── development.py           # DEBUG; email por consola salvo que .env diga SMTP
│   │   └── production.py            # Endurecido: HTTPS, HSTS, cookies seguras
│   ├── urls.py / wsgi.py / asgi.py
├── apps/
│   └── notifications/               # El dominio de mensajería
│       ├── channels/                # Un módulo por canal (patrón registry)
│       │   ├── base.py              # NotificationChannel (ABC) + ChannelError
│       │   ├── email.py             # SMTP vía django.core.mail
│       │   ├── telegram.py          # Bot API
│       │   ├── discord.py           # Webhook entrante
│       │   ├── whatsapp.py          # Meta Cloud API
│       │   └── __init__.py          # El registry: get_channel(nombre)
│       ├── models.py                # Notification (estado + auditoría)
│       ├── tasks.py                 # Las tareas de Celery
│       ├── serializers.py / views.py / urls.py / admin.py
├── n8n/
│   ├── Dockerfile                   # Extiende n8nio/n8n
│   └── docker-entrypoint-custom.sh  # Instala el nodo OpenCode al arrancar
├── docs/                            # Esta documentación
├── docker-compose.yml               # web + celery_worker + redis + n8n
├── Dockerfile                       # Imagen compartida por web y worker
├── requirements.txt
└── .env.example                     # Plantilla de variables (copiar a .env)
```

Misma regla de modularidad que essenz-auth: `config/` define *cómo corre* el servicio y `apps/notifications/` es el *dominio de negocio*. Dentro del dominio hay una segunda frontera: `channels/` encapsula el *cómo se envía*, y el resto del código solo conoce el *qué se envía*.

## Modelo de datos

### `Notification` — cada mensaje, intentado o enviado

| Campo | Tipo | Para qué |
|---|---|---|
| `channel` | choice: `email` `telegram` `discord` `whatsapp` | Por dónde sale el mensaje |
| `recipient` | texto | Email, chat_id de Telegram, teléfono… según el canal. Vacío para Discord (webhook fijo) |
| `subject` / `body` | texto | El contenido. Algunos canales ignoran `subject` |
| `metadata` | JSON | Opciones específicas del canal: `html_body`, `parse_mode`, `embeds`… sin contaminar el modelo |
| `status` | choice: `pending` `sent` `failed` | El ciclo de vida |
| `attempts` / `error_message` | entero / texto | Auditoría de reintentos y diagnóstico |
| `created_at` / `sent_at` | fechas | Trazabilidad completa |

La decisión clave: **toda notificación queda registrada, incluso las fallidas**. Eso convierte la tabla en un log auditable y permite reencolar desde el admin (acción "Reencolar notificaciones seleccionadas") sin escribir código.

## Decisiones de diseño

### Canales como *registry* de estrategias

Cada canal es una clase que implementa `NotificationChannel.send()`. El registry (`channels/__init__.py`) las mapea por nombre. Las tareas de Celery hacen `get_channel(notification.channel).send(...)` y **no saben nada de SMTP ni de APIs de bots**. Añadir un canal nuevo = un archivo nuevo + una línea en el registry + una opción en el modelo. Nada más cambia.

### Errores como contrato

Los canales comunican el fallo de una sola forma: lanzando `ChannelError` (o su subclase `ChannelNotConfigured`). Eso le da a Celery un disparador limpio para los reintentos (`autoretry_for=(ChannelError,)`) y mantiene el manejo de errores en un único lugar.

### Cola dedicada

Las tareas van a la cola `notifications` (no a la default de Celery). Cuando el ecosistema crezca, otros servicios podrán compartir el mismo Redis sin mezclarse, y se podrán dedicar workers por cola.

### SQLite en desarrollo, PostgreSQL a una variable de distancia

La base se configura con `DATABASE_URL`. En dev es SQLite (cero fricción); cambiar a PostgreSQL es editar una línea del `.env` — el código no se toca. La fila de notificación no tiene relaciones complejas, así que SQLite aguanta el desarrollo sin sorpresas.

### La imagen de n8n se personaliza en el *entrypoint*, no en el *build*

El detalle no obvio: `~/.n8n` se monta como volumen, y un volumen **tapa** cualquier cosa que el Dockerfile hubiera instalado en esa ruta. Por eso el nodo comunitario se instala en un entrypoint idempotente que corre al arrancar el contenedor. La historia completa, en [04 · n8n](04-n8n.md).
