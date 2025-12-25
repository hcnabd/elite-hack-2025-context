# Group 4 - Business & Catalogue

## Description
Module de génération de Business Plans et Catalogues Produits pour RIBIF.

### Modules inclus:
- **Module 7**: Générateur de Business Plan Excel avec projections financières
- **Module 9**: Catalogue Produits Multi-format (HTML, PDF, Excel, JSON, Web)

## Structure du projet

```
group4/
├── Dockerfile
├── healthcheck.py
├── requirements.txt
├── .env.example
├── templates/
│   └── catalog_template.html
└── src/
    ├── __init__.py
    ├── config.py          # Configuration centralisée
    ├── models.py          # Modèles Pydantic partagés
    ├── main.py            # Point d'entrée
    ├── api/               # API FastAPI
    │   ├── __init__.py
    │   └── main.py
    ├── business/          # Business Plan Generator
    │   ├── __init__.py
    │   └── generator.py
    ├── catalog/           # Catalogue Generator
    │   ├── __init__.py
    │   └── generator.py
    ├── forecasting/       # Prévisions AI (CapEx/OpEx)
    │   ├── __init__.py
    │   └── ai_forecaster.py
    ├── pdf/               # Générateurs PDF multi-moteurs
    │   ├── __init__.py
    │   └── generators.py
    └── preview/           # Interface Streamlit
        ├── __init__.py
        └── streamlit_app.py
```

## Installation

### Avec Docker (recommandé)

```bash
docker build -t ribif-group4 .
docker run -p 8003:8003 -p 8502:8502 ribif-group4
```

### En local

```bash
# Créer l'environnement
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou: venv\Scripts\activate  # Windows

# Installer les dépendances
pip install -r requirements.txt

# Configuration
cp .env.example .env
# Éditer .env avec vos paramètres

# Lancer l'API
python -m src.main

# Ou lancer Streamlit
streamlit run src/preview/streamlit_app.py
```

## Utilisation

### API Endpoints

#### Business Plan
- `POST /business-plan/generate` - Générer un Business Plan Excel
- `POST /business-plan/forecast` - Générer des prévisions AI
- `POST /business-plan/andi-aapi` - Format ANDI/AAPI (Algérie)

#### Catalogue
- `POST /catalog/generate` - Générer un catalogue
- `GET /catalog/formats` - Lister les formats disponibles
- `POST /catalog/preview` - Prévisualiser en HTML

#### Fichiers
- `GET /download/{filename}` - Télécharger un fichier
- `GET /files/list` - Lister les fichiers générés
- `DELETE /files/{filename}` - Supprimer un fichier

### Exemple de requête Business Plan

```bash
curl -X POST http://localhost:8003/business-plan/generate \
  -H "Content-Type: application/json" \
  -d '{
    "project_name": "Projet Industriel",
    "company_name": "RIBIF Industries",
    "investments": {
      "equipment": 500000,
      "installation": 50000,
      "training": 20000,
      "software": 30000
    },
    "revenue_projections": [200000, 350000, 500000, 650000, 800000],
    "operating_costs": {
      "salaries": 150000,
      "maintenance": 25000,
      "energy": 15000,
      "materials": 50000,
      "other": 10000
    }
  }'
```

### Exemple de requête Catalogue

```bash
curl -X POST http://localhost:8003/catalog/generate \
  -H "Content-Type: application/json" \
  -d '{
    "catalog_name": "Catalogue 2025",
    "format": "html",
    "include_prices": true,
    "products": [
      {
        "sku": "PROD-001",
        "name": "Machine CNC",
        "category": "Équipements",
        "price": 25000,
        "unit": "unité"
      }
    ]
  }'
```

## Fonctionnalités v2.0

### Prévisions AI (Module Upmetrics-like)
- Régression linéaire
- Croissance exponentielle
- Simulation Monte Carlo
- Prévisions assistées par AI (OpenAI)
- Support format ANDI/AAPI pour les dossiers d'investissement

### Génération PDF (CraftMyPDF 2025)
- **ReportLab**: Génération locale (fallback par défaut)
- **WeasyPrint**: Conversion HTML vers PDF
- **CraftMyPDF**: API cloud avec JSON merging

### Interface Streamlit
- Création interactive de Business Plans
- Prévisualisation de catalogues
- Graphiques interactifs Plotly
- Gestion des fichiers générés

## Configuration

### Variables d'environnement

| Variable | Description | Défaut |
|----------|-------------|--------|
| `API_PORT` | Port de l'API | 8003 |
| `PDF_ENGINE` | Moteur PDF (reportlab/weasyprint/craftmypdf) | reportlab |
| `CRAFTMYPDF_API_KEY` | Clé API CraftMyPDF | - |
| `AI_FORECASTING_ENABLED` | Activer les prévisions AI | true |
| `OPENAI_API_KEY` | Clé OpenAI (optionnel) | - |

## Documentation API

Accédez à la documentation interactive:
- Swagger UI: http://localhost:8003/docs
- ReDoc: http://localhost:8003/redoc

## Tests

```bash
pytest tests/ -v --cov=src
```

## Licence

Propriétaire - RIBIF Industries
