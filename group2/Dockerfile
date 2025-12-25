# ==============================================================================
# Module 2 - Modélisation BIM & Visualisation
# ALLO MAISON DIGITAL 5.0
# Multi-stage build optimisé
# ==============================================================================

# ============ Stage 1: Builder ============
FROM python:3.10-slim AS builder

WORKDIR /build

# Installer les outils de build
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copier et installer les dépendances
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt


# ============ Stage 2: Node.js (Three.js) ============
FROM node:20-slim AS node-builder

WORKDIR /node-app

# Package Three.js viewer
RUN npm init -y && \
    npm install three@0.160.0 && \
    npm install --save-dev vite

# Créer bundle minimal
RUN echo "export * from 'three';" > index.js && \
    npx vite build --outDir dist 2>/dev/null || true


# ============ Stage 3: Runtime ============
FROM python:3.10-slim AS runtime

# Métadonnées
LABEL maintainer="ALLO MAISON Team"
LABEL description="Module 2 - Modélisation BIM & Visualisation 3D"
LABEL version="2.0"

# Variables d'environnement
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app/src
ENV APP_HOME=/app
ENV BLENDER_PATH=/usr/bin/blender

# Installer les dépendances système runtime
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    ffmpeg \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    xvfb \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Installer Node.js runtime (pour Three.js server-side si besoin)
RUN curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && \
    apt-get install -y nodejs && \
    rm -rf /var/lib/apt/lists/*

# Créer répertoire de travail
WORKDIR ${APP_HOME}

# Copier les wheels pré-construits
COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir /wheels/*.whl && \
    rm -rf /wheels

# Copier les assets Node.js
COPY --from=node-builder /node-app/node_modules ${APP_HOME}/node_modules

# Créer répertoires de sortie
RUN mkdir -p ${APP_HOME}/data \
    ${APP_HOME}/output \
    ${APP_HOME}/output/dwg \
    ${APP_HOME}/output/ifc \
    ${APP_HOME}/output/video \
    ${APP_HOME}/output/renders \
    ${APP_HOME}/output/threejs \
    ${APP_HOME}/templates

# Copier le code source
COPY healthcheck.py .
COPY src/ ./src/

# Créer utilisateur non-root pour sécurité
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser ${APP_HOME}

USER appuser

# Exposer le port API
EXPOSE 8002

# Healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD python healthcheck.py

# Commande de démarrage - utilise le nouveau point d'entrée modulaire
CMD ["python", "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8002"]
