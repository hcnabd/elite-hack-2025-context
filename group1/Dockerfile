# ===========================================
# GROUPE 1 : Import et Analyse de Base
# Modules 1 (Extraction specs) & 6 (TCO)
# ===========================================
FROM python:3.10-slim

# Métadonnées
LABEL maintainer="RIBIF Team"
LABEL description="Module Import et Analyse - Extraction specs PDF/DWG et calcul TCO"
LABEL version="1.0"

# Variables d'environnement
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV APP_HOME=/app

# Installer les dépendances système
RUN rm -f /etc/apt/apt.conf.d/docker-clean && \
    echo 'Binary::apt::APT::Keep-Downloaded-Packages "true";' > /etc/apt/apt.conf.d/keep-cache && \
    apt-get update && \
    apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    curl && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*

# Créer répertoire de travail
WORKDIR ${APP_HOME}

# Copier et installer les dépendances Python
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Télécharger le modèle spaCy français (optionnel, avec fallback)
RUN python -m spacy download fr_core_news_sm || \
    python -m spacy download en_core_web_sm || \
    echo "SpaCy models will be downloaded at runtime"

# Créer répertoire data
RUN mkdir -p ${APP_HOME}/data

# Copier le code source
COPY healthcheck.py .
COPY src/ ./src/

# Exposer le port API (optionnel)
EXPOSE 8001

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python healthcheck.py

# Commande de démarrage
CMD ["python", "src/main.py"]
