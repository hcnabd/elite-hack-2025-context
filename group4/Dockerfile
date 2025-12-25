# ===========================================
# GROUPE 4 : Business et Catalogue v2.0
# Modules 7 (Business Plan) & 9 (Catalogue)
# ===========================================
FROM python:3.11-slim

# Métadonnées
LABEL maintainer="RIBIF Team"
LABEL description="Module Business Plan et Catalogue produits v2.0"
LABEL version="2.0"

# Variables d'environnement
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV APP_HOME=/app
ENV PYTHONPATH=/app/src

# === Dépendances système ===
RUN rm -f /etc/apt/apt.conf.d/docker-clean && \
    echo 'Binary::apt::APT::Keep-Downloaded-Packages "true";' > /etc/apt/apt.conf.d/keep-cache && \
    apt-get update && \
    apt-get install -y --no-install-recommends \
    # Build essentials
    gcc \
    g++ \
    # PostgreSQL
    libpq-dev \
    # Curl pour healthcheck
    curl \
    # Pandoc pour conversion documents
    pandoc \
    # LaTeX pour PDF avancés
    texlive-latex-base \
    texlive-fonts-recommended \
    texlive-latex-extra \
    # WeasyPrint dependencies
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf-2.0-0 \
    libffi-dev \
    shared-mime-info \
    # Fonts
    fonts-liberation \
    fonts-dejavu-core \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* /tmp/* /var/tmp/*

# Créer répertoire de travail
WORKDIR ${APP_HOME}

# Copier et installer les dépendances Python
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Créer répertoires
RUN mkdir -p ${APP_HOME}/data \
    ${APP_HOME}/output \
    ${APP_HOME}/output/logs \
    ${APP_HOME}/templates \
    ${APP_HOME}/src

# Copier le code source
COPY healthcheck.py .
COPY entrypoint.sh .
COPY src/ ./src/
COPY templates/ ./templates/

# Rendre le script exécutable
RUN chmod +x entrypoint.sh

# Exposer les ports
# 8003 - API FastAPI
# 8502 - Streamlit Preview
EXPOSE 8003 8502

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python healthcheck.py || exit 1

# Utilisateur non-root
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser ${APP_HOME}
USER appuser

# Point d'entrée - Lance FastAPI + Streamlit
CMD ["./entrypoint.sh"]
