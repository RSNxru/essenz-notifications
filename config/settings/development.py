"""
Essenz Notifications — Configuración de desarrollo.
"""
from .base import *  # noqa: F401,F403

DEBUG = True

# Por defecto los emails se imprimen en la consola del worker; si el
# .env define EMAIL_BACKEND (p. ej. SMTP real de Gmail), se respeta.
EMAIL_BACKEND = env(
    "EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend"
)

# Permite el host interno de Docker además de localhost
ALLOWED_HOSTS = ["*"]
