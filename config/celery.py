"""
Essenz Notifications — Instancia de Celery.

Patrón oficial de integración Celery + Django:
- La configuración vive en Django settings bajo el namespace CELERY_*.
- autodiscover_tasks() busca un módulo `tasks.py` en cada app instalada.
"""
import os

from celery import Celery

# Settings por defecto para el worker (docker-compose lo sobrescribe vía .env)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

app = Celery("essenz_notifications")

# Toda clave CELERY_* de los settings de Django configura a Celery
# (ej. CELERY_BROKER_URL -> broker_url)
app.config_from_object("django.conf:settings", namespace="CELERY")

# Descubre tasks.py dentro de cada app de INSTALLED_APPS
app.autodiscover_tasks()


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Tarea de humo para verificar que el worker está vivo."""
    print(f"Request: {self.request!r}")
