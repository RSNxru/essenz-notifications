"""
Essenz Notifications — Configuración de producción.
"""
from .base import *  # noqa: F401,F403

DEBUG = False

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

# Seguridad detrás de un reverse proxy (nginx/traefik)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
