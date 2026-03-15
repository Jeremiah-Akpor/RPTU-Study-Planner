# Stage 1: Base build stage
FROM python:3.12-slim AS builder
 
# Create the app directory
RUN mkdir /app
 
# Set the working directory
WORKDIR /app
 
# Set environment variables to optimize Python
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1 
 
# Install dependencies first for caching benefit
RUN pip install --upgrade pip --root-user-action=ignore
COPY requirements.txt /app/ 
RUN pip install --no-cache-dir --root-user-action=ignore -r requirements.txt
 
# --- Stage 2: Production stage ---
FROM python:3.12-slim

# Receive host UID/GID at build time (with defaults)
ARG APP_UID=1000
ARG APP_GID=1000

# Install runtime dependencies (gettext provides msgfmt for compilemessages)
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl \
        ca-certificates \
        gnupg \
        lsb-release \
    \
    # Add PostgreSQL PGDG repository (for postgresql-client-16)
    && curl -fsSL https://www.postgresql.org/media/keys/ACCC4CF8.asc \
        | gpg --dearmor -o /usr/share/keyrings/postgresql.gpg \
    && echo "deb [signed-by=/usr/share/keyrings/postgresql.gpg] http://apt.postgresql.org/pub/repos/apt $(lsb_release -cs)-pgdg main" \
        > /etc/apt/sources.list.d/pgdg.list \
    \
    # Install runtime packages
    && apt-get update \
    && apt-get install -y --no-install-recommends \
        gettext \
        postgresql-client-17 \
        libpango-1.0-0 \
        libpangoft2-1.0-0 \
        libcairo2 \
        libgdk-pixbuf-xlib-2.0-0 \
        libffi-dev \
    \
    # Cleanup
    && rm -rf /var/lib/apt/lists/*


# Create group/user, create /app, and set ownership (idempotent)
RUN set -eux; \
    groupadd -g "${APP_GID}" -f appuser || true; \
    # If user exists, this returns non-zero; '|| true' keeps the layer idempotent
    id -u appuser >/dev/null 2>&1 || useradd -m -u "${APP_UID}" -g "${APP_GID}" appuser; \
    mkdir -p /app; \
    chown -R "${APP_UID}:${APP_GID}" /app

# Set working dir
WORKDIR /app

# Copy deps from builder (unchanged in your file)
COPY --from=builder /usr/local/lib/python3.12/site-packages/ /usr/local/lib/python3.12/site-packages/
COPY --from=builder /usr/local/bin/ /usr/local/bin/

# Copy code (assign ownership at copy time = faster than chown later)
COPY --chown=${APP_UID}:${APP_GID} . .

# Ship a seed bundle inside the image (so we can restore /app/data if the volume is empty)
# IMPORTANT: choose a path that is NOT a mounted volume
RUN mkdir -p /app/seed_bundle
COPY --chown=${APP_UID}:${APP_GID} data/ /app/seed_bundle/
COPY --chown=${APP_UID}:${APP_GID} staticfiles/ /app/staticfiles_bundle/


# Python envs
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Compile translations at build-time so the image ships with fresh .mo files
RUN python manage.py compilemessages

# Prepare staticfiles dir owned by appuser
RUN set -eux; \
    mkdir -p /app/staticfiles; \
    chown -R "${APP_UID}:${APP_GID}" /app/staticfiles; \
    chmod -R 755 /app/staticfiles

USER appuser

EXPOSE 8000
RUN chmod +x /app/entrypoint.sh
CMD ["/app/entrypoint.sh"]
