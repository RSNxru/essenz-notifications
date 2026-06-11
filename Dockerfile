# =============================================================
# Essenz Notifications — Dockerfile de desarrollo
# (imagen compartida por el servicio web y el worker de Celery;
#  el comando concreto lo define docker-compose)
# =============================================================
FROM python:3.12-slim

# Evita .pyc y fuerza salida de logs sin buffer
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Instala dependencias primero para aprovechar la cache de capas
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copia el código fuente
COPY . .

# Usuario no-root (buena práctica incluso en dev; Celery además
# se queja con razón cuando corre como root)
RUN addgroup --system essenz && adduser --system --ingroup essenz essenz \
    && chown -R essenz:essenz /app
USER essenz

EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
