# Documentación de Essenz Notifications

Sistema de notificaciones unificado del ecosistema Essenz — **Nivel 1 (Fundación), Proyecto 2**.

| Documento | Contenido |
|---|---|
| [01 · Arquitectura](01-arquitectura.md) | Qué es, stack, estructura del proyecto, modelo de datos y decisiones de diseño |
| [02 · Referencia de la API](02-api.md) | Endpoints REST y tareas Celery con ejemplos, ciclo de vida de una notificación |
| [03 · Canales](03-canales.md) | Email, Telegram, Discord y WhatsApp: credenciales, configuración y cómo añadir canales nuevos |
| [04 · Integración con n8n](04-n8n.md) | El orquestador de flujos, el nodo OpenCode y cómo Django dispara workflows |
| [05 · Operaciones](05-operaciones.md) | Levantar el entorno, comandos del día a día, variables de entorno y solución de problemas |

## Vista rápida

- **URL base (desarrollo):** `http://localhost:8001` (8001 para no chocar con essenz-auth en 8000)
- **Documentación interactiva:** [/api/docs/](http://localhost:8001/api/docs/) (Swagger)
- **Panel de administración:** [/admin/](http://localhost:8001/admin/)
- **n8n:** [http://localhost:5678](http://localhost:5678)
- **Levantar todo:** `docker compose up -d --build` → 4 contenedores: API, worker, Redis y n8n
