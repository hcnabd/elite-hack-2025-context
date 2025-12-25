# ===========================================
# RIBIF Group 3 - Sourcing & Négociations IA
# Modules 4 (Sourcing intelligent) & 5 (Négociation IA multilingue)
# Version 2.0 - Architecture modulaire avec Celery
# ===========================================
FROM python:3.12-slim

# Métadonnées
LABEL maintainer="RIBIF Team"
LABEL description="Module Sourcing et Négociation IA - texte et vocal v2.0"
LABEL version="2.0"

# Variables d'environnement
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV APP_HOME=/app
ENV PYTHONPATH="${APP_HOME}"

# Installer les dépendances système
RUN rm -f /etc/apt/apt.conf.d/docker-clean && \
    echo 'Binary::apt::APT::Keep-Downloaded-Packages "true";' > /etc/apt/apt.conf.d/keep-cache && \
    apt-get update && \
    apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    curl \
    git \
    chromium \
    chromium-driver \
    portaudio19-dev \
    ffmpeg \
    libsndfile1 && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*

# Variables pour Selenium/Chrome
ENV CHROME_BIN=/usr/bin/chromium
ENV CHROMEDRIVER_PATH=/usr/bin/chromedriver

# Créer répertoire de travail
WORKDIR ${APP_HOME}

# Copier et installer les dépendances Python
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Créer répertoires pour données et cache
RUN mkdir -p ${APP_HOME}/data ${APP_HOME}/cache ${APP_HOME}/logs ${APP_HOME}/temp

# Copier le code source
COPY healthcheck.py .
COPY src/ ./src/

# Variables par défaut (à surcharger via docker-compose)
ENV ENVIRONMENT=production
ENV LOG_LEVEL=INFO
ENV HOST=0.0.0.0
ENV PORT=8003

# Exposer le port API
EXPOSE 8003

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8003/health || exit 1

# Script d'entrée pour supporter API et Celery Worker
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["api"]
