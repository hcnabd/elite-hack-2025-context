# 🤖 RIBIF - Robot Industriel BIM – IA – Flux

automatisation industrielle basée sur BIM et IA.

## 📁 Structure du Projet

```
MVP Elite/
├── docker-compose.yml      # Orchestration principale
├── .env                    # Variables d'environnement (créer depuis .env.example)
├── .env.example            # Template des variables
├── .dockerignore           # Fichiers exclus du build
│
├── group1/                 # Import et Analyse (Modules 1 & 6)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── healthcheck.py
│   └── src/
│       └── main.py
│
├── group2/                 # Modélisation et Visualisation (Modules 2 & 3)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── healthcheck.py
│   └── src/
│       └── modeler.py
│
├── group3/                 # Sourcing et Négociations (Modules 4 & 5)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── healthcheck.py
│   └── src/
│       └── app.py
│
├── group4/                 # Business et Catalogue (Modules 7 & 9)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── healthcheck.py
│   ├── templates/
│   └── src/
│       └── business_generator.py
│
├── group5/                 # Digital Twin et Cerveau IA (Module 8)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── healthcheck.py
│   └── src/
│       └── dashboard.py
│
└── db/                     # Scripts init PostgreSQL
    └── init.sql
```

## 🚀 Démarrage Rapide

### Prérequis
- Docker Desktop avec WSL2 (Windows)
- Docker Compose v2+

### Installation

1. **Cloner et configurer**
   ```powershell
   cd "C:\Users\Cherif\Desktop\MVP Elite"
   Copy-Item .env.example .env
   # Éditer .env avec vos clés API
   ```

2. **Lancer tous les services**
   ```powershell
   docker compose up -d --build
   ```

3. **Vérifier le statut**
   ```powershell
   docker compose ps
   docker compose logs -f
   ```

## 🌐 Ports Exposés

| Service | Port | URL |
|---------|------|-----|
| Group 3 - API Sourcing | 8000 | http://localhost:8000 |
| Group 5 - Dashboard | 8501 | http://localhost:8501 |
| PostgreSQL | 5432 | localhost:5432 |
| RabbitMQ Management | 15672 | http://localhost:15672 |

## 📦 Groupes / Modules

### Groupe 1 : Import et Analyse
- **Module 1** : Extraction automatique des spécifications (PDF, DWG)
- **Module 6** : Calcul TCO (Total Cost of Ownership)

### Groupe 2 : Modélisation et Visualisation
- **Module 2** : Génération plans 2D/3D (DWG, IFC)
- **Module 3** : Production vidéo HD de présentation

### Groupe 3 : Sourcing et Négociations
- **Module 4** : Sourcing automatique fournisseurs
- **Module 5** : Négociation IA (texte et vocal)

### Groupe 4 : Business et Catalogue
- **Module 7** : Génération Business Plan Excel
- **Module 9** : Catalogue produits multi-format

### Groupe 5 : Digital Twin et Cerveau IA
- **Module 8** : Jumeau numérique, ordonnancement IA, maintenance prédictive

## 🔧 Commandes Utiles

```powershell
# Reconstruire un groupe spécifique
docker compose build group1-import-analyse

# Logs d'un service
docker compose logs -f group5-digital-twin

# Arrêter tout
docker compose down

# Arrêter et supprimer volumes
docker compose down -v

# Accéder au shell d'un conteneur
docker exec -it ribif-group1 /bin/bash
```

## 🔐 Sécurité

- Ne jamais commiter le fichier `.env`
- Utiliser Docker Secrets en production
- Les clés API sont injectées via variables d'environnement

## 📈 Scaling (Production)

Pour scaler un groupe :
```powershell
docker compose up -d --scale group3-sourcing-nego=3
```

Pour production, considérer Kubernetes ou Docker Swarm.

---
*RIBIF © 2025 - Robot Industriel BIM – IA – Flux*
