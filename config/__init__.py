"""
Carga la app de Celery cuando Django arranca, de modo que el
decorador @shared_task siempre encuentre la instancia registrada.
"""
from .celery import app as celery_app

__all__ = ("celery_app",)
