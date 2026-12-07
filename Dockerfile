# syntax=docker/dockerfile:1.7
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
RUN groupadd --gid 10001 studio && useradd --uid 10001 --gid 10001 --no-create-home studio && chown 10001:10001 /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY --chown=10001:10001 manage.py oci_start.py ./
COPY --chown=10001:10001 config/ ./config/
COPY --chown=10001:10001 desk/ ./desk/
COPY --chown=10001:10001 templates/ ./templates/
USER 10001:10001
RUN --network=none SECRET_KEY=studio-build-placeholder-not-for-runtime-0123456789 ALLOWED_HOSTS=localhost DATABASE_URL=postgresql://studio@localhost/studio python manage.py collectstatic --noinput
EXPOSE 8000
CMD ["python", "/app/oci_start.py"]
