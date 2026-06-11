# 05 · Operaciones

## Requisitos

- Docker Desktop (Windows/Mac) o Docker Engine + Compose (Linux)
- Nada más: Python, Redis y Node viven dentro de los contenedores

## Levantar el entorno

```powershell
cd essenz-notifications
copy .env.example .env       # primera vez; revisar valores
docker compose up -d --build
```

Levanta los 4 contenedores. El primer arranque tarda más: descarga imágenes y n8n compila el nodo OpenCode (~1–2 min, ver [04 · n8n](04-n8n.md)).

| Servicio | URL / puerto | Contenedor |
|---|---|---|
| API + Swagger | <http://localhost:8001/api/docs/> | `essenz_notifications_web` |
| Admin Django | <http://localhost:8001/admin/> | `essenz_notifications_web` |
| Worker Celery | (sin puerto — ver logs) | `essenz_notifications_celery` |
| Redis | `localhost:6379` | `essenz_notifications_redis` |
| n8n | <http://localhost:5678> | `essenz_notifications_n8n` |

> El puerto del host es **8001** (no 8000) para convivir con essenz-auth en la misma máquina.

## Comandos del día a día

```powershell
docker compose ps                          # estado de los contenedores
docker compose logs -f celery_worker      # ver el worker procesando (y los emails en modo consola)
docker compose logs -f web                # logs de la API
docker compose down                        # apagar (los datos persisten)
docker compose down -v                     # apagar Y BORRAR volúmenes (redis + n8n) — destructivo

# Django dentro del contenedor
docker compose exec web python manage.py migrate
docker compose exec web python manage.py makemigrations notifications
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py shell
```

### Tras cambiar el `.env`

Los contenedores leen las variables **al crearse**, no en caliente:

```powershell
docker compose up -d --force-recreate web celery_worker
```

### Tras cambiar código de tareas o canales

La API se recarga sola (volumen + runserver), pero **Celery no tiene autoreload**:

```powershell
docker compose restart celery_worker
```

## Variables de entorno

| Variable | Default | Para qué |
|---|---|---|
| `DJANGO_SECRET_KEY` | — (obligatoria) | Firma de sesiones/CSRF. Cambiar en producción |
| `DJANGO_DEBUG` | `False` | Modo desarrollo |
| `DJANGO_SETTINGS_MODULE` | `config.settings.development` | Qué settings cargar |
| `DATABASE_URL` | SQLite local | `postgres://user:pass@host:5432/db` para PostgreSQL |
| `CELERY_BROKER_URL` | `redis://redis:6379/0` | Cola de tareas |
| `CELERY_RESULT_BACKEND` | `redis://redis:6379/1` | Resultados de tareas |
| `N8N_WEBHOOK_URL` | vacío | Webhook al que `trigger_n8n_workflow` envía eventos |
| `EMAIL_BACKEND` | consola (en dev) | SMTP real: `django.core.mail.backends.smtp.EmailBackend` |
| `EMAIL_HOST/PORT/USE_TLS/HOST_USER/HOST_PASSWORD` | Gmail vacío | Credenciales SMTP — ver [03 · Canales](03-canales.md) |
| `DEFAULT_FROM_EMAIL` | — | Remitente; con Gmail debe ser la cuenta autenticada |
| `TELEGRAM_BOT_TOKEN` | vacío | Token de @BotFather |
| `DISCORD_WEBHOOK_URL` | vacío | Webhook global de Discord |
| `WHATSAPP_ACCESS_TOKEN` / `WHATSAPP_PHONE_NUMBER_ID` | vacíos | Meta Cloud API |
| `CORS_ALLOWED_ORIGINS` | vacío | Orígenes del frontend, separados por coma |

**`​.env` jamás se versiona** (está en `.gitignore`). `.env.example` es la plantilla pública sin secretos.

## Verificación rápida de salud

```powershell
# 1. ¿Los 4 contenedores arriba?
docker compose ps

# 2. ¿El worker conectado y con las tareas registradas?
docker compose logs celery_worker | Select-String "ready|tasks"

# 3. ¿La API encola y el worker procesa?
$body = '{"channel": "email", "recipient": "test@essenz.local", "subject": "Ping", "body": "Prueba de salud"}'
Invoke-RestMethod -Uri "http://localhost:8001/api/notifications/send/" -Method POST -ContentType "application/json" -Body $body
docker compose logs celery_worker --since 1m | Select-String "Notificación"
```

## Solución de problemas

| Síntoma | Causa probable | Remedio |
|---|---|---|
| `OperationalError: no such table` | Migraciones sin aplicar | `docker compose exec web python manage.py migrate` |
| La API responde `202` pero nada se envía | Worker caído o sin conexión a Redis | `docker compose logs celery_worker` — buscar `ready.` y errores de conexión |
| El email "se envía" pero no llega a la bandeja | Backend de consola activo | Definir `EMAIL_BACKEND` SMTP en `.env` y recrear contenedores. El primer correo puede caer en spam |
| Telegram: la notificación queda `failed` | El destinatario nunca le escribió al bot, o chat_id erróneo | El usuario debe iniciar el chat; verificar chat_id con `getUpdates` |
| `404` al disparar el webhook de n8n | Workflow inactivo | Ver [04 · n8n](04-n8n.md) |
| Cambié el `.env` y no pasa nada | Las variables se leen al crear el contenedor | `docker compose up -d --force-recreate web celery_worker` |
| Cambié `tasks.py` y el worker usa la versión vieja | Celery no recarga código | `docker compose restart celery_worker` |

## Datos y persistencia

| Dato | Dónde vive | Sobrevive a `down` | Sobrevive a `down -v` |
|---|---|---|---|
| Notificaciones (BD Django) | `db.sqlite3` en el host | ✅ | ✅ (está en el host) |
| Cola y resultados Celery | volumen `redis_data` | ✅ | ❌ |
| Workflows, credenciales y nodo de n8n | volumen `n8n_data` | ✅ | ❌ |

Si se borra `n8n_data`, el siguiente arranque reinstala el nodo OpenCode automáticamente, pero **los workflows y la cuenta owner se pierden** — exportar los workflows importantes (menú ⋯ → Download) antes de un `down -v`.
