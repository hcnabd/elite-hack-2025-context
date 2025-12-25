# ===========================================
# GROUPE 5 : Digital Twin et Cerveau IA
# Module 8 (Jumeau numérique, Ordonnancement,
#           Qualité/Maintenance, Dashboard KPI)
# ===========================================
FROM python:3.10

# Métadonnées
LABEL maintainer="RIBIF Team"
LABEL description="Module Digital Twin - Simulation, IA prédictive, Dashboard"
LABEL version="1.0"

# Variables d'environnement
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV APP_HOME=/app
ENV STREAMLIT_SERVER_PORT=8501
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0

# Installer les dépendances système
RUN rm -f /etc/apt/apt.conf.d/docker-clean && \
    echo 'Binary::apt::APT::Keep-Downloaded-Packages "true";' > /etc/apt/apt.conf.d/keep-cache && \
    apt-get update && \
    apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    curl \
    nodejs \
    npm && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*

# Créer répertoire de travail
WORKDIR ${APP_HOME}

# Copier et installer les dépendances Python
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Créer répertoires
RUN mkdir -p ${APP_HOME}/data ${APP_HOME}/models ${APP_HOME}/assets

# Copier le code source
COPY healthcheck.py .
COPY src/ ./src/

# Exposer le port Streamlit
EXPOSE 8501

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

# Commande de démarrage
CMD ["streamlit", "run", "src/dashboard.py", "--server.port=8501", "--server.address=0.0.0.0"]
