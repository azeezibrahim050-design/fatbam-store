FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_DEBUG=False \
    DJANGO_DB_ENGINE=postgresql

WORKDIR /app

RUN groupadd --system app \
    && useradd --system --gid app --create-home app \
    && mkdir -p /data /app/staticfiles /app/media \
    && chown -R app:app /data /app/staticfiles /app/media

COPY requirements.txt ./

RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=app:app . .

USER app

RUN DJANGO_DEBUG=True DJANGO_DB_ENGINE=sqlite python manage.py collectstatic --noinput

EXPOSE 8000

ENTRYPOINT ["sh", "/app/entrypoint.sh"]

CMD [
    "gunicorn",
    "config.wsgi:application",
    "--bind", "0.0.0.0:8000",
    "--workers", "1",
    "--access-logfile", "-",
    "--error-logfile", "-"
]