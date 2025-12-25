# Module 2 - Modélisation BIM & Visualisation 3D

## 🏭 ALLO MAISON DIGITAL 5.0

Module de génération BIM, plans industriels et vidéos pour usines de fabrication.

---

## 📁 Structure du Code

```
group2/src/
├── config.py                 # Configuration centrale
├── models/
│   └── __init__.py          # Modèles Pydantic
├── generators/
│   ├── __init__.py
│   ├── dwg_generator.py     # Plans DWG/DXF
│   ├── ifc_generator.py     # Modèles BIM IFC
│   └── text3d_generator.py  # Text-to-3D (Meshy.ai, Luma)
├── video/
│   ├── __init__.py
│   └── producer.py          # Vidéos (Runway ML, Pika Labs)
├── renderers/
│   ├── __init__.py
│   └── blender_renderer.py  # Rendus Blender + Three.js
├── api/
│   ├── __init__.py
│   └── main.py              # FastAPI endpoints
└── app.py                   # Point d'entrée
```

---

## 🏗️ Fonctionnalités

### 1. Génération Plans DWG/DXF
- Plans d'usines avec zones industrielles
- Support ATEX (zones explosives)
- Chemins AGV (Automated Guided Vehicles)
- Export PNG haute résolution

### 2. Modélisation BIM/IFC
- Modèles IFC4 natifs (ifcopenshell)
- Support multi-étages
- Intégration équipements industriels
- Fallback JSON pour Blender

### 3. Text-to-3D (IA)
- **Meshy.ai v2025** : Génération 3D depuis texte
- **Luma AI** : Animations 3D photorealistic
- Export GLB, OBJ, FBX

### 4. Production Vidéo
- **Runway ML Gen-3** : Vidéos cinématiques IA
- **Pika Labs** : Upscaling HD/4K
- Fallback local MoviePy

### 5. Rendus 3D
- **Blender 5.0** : Rendus Cycles/EEVEE
- **Three.js** : Viewers web interactifs
- Export GLTF/GLB

---

## 🏭 Configuration Industrielle

### Zones d'Implantation (ANDI/AAPI)
```python
IMPLANTATION_ZONES = [
    {"code": "ZI-ROUIBA", "name": "Zone Industrielle Rouïba", ...},
    {"code": "ZI-SETIF", "name": "Zone Industrielle Sétif", ...},
    {"code": "ZI-ORAN", "name": "Zone Industrielle Es-Sénia", ...},
]
```

### Activités RC (Registre du Commerce)
1. Fabrication panneaux polymères haute performance
2. Extrusion SPC & revêtements composites  
3. Portes monumentales XXL
4. Thermoformage grandes dimensions
5. Verre UTG ultra-mince
6. Traitement surfaces & finitions
7. Assemblage systèmes constructifs
8. Logistique industrielle intelligente
9. R&D matériaux avancés
10. Maintenance industrielle 4.0

### Équipements Industriels
```python
EQUIPMENT_LIBRARY = {
    "INJ-100T": {"name": "Presse injection 100T", "width": 2500, ...},
    "INJ-5000T": {"name": "Presse injection 5000T", "width": 9000, ...},
    "EXT-SPC": {"name": "Ligne extrusion SPC", "width": 2000, "depth": 25000, ...},
    "THF-3000": {"name": "Thermoformeuse 3000mm XXL", ...},
    "ASRS-UNIT": {"name": "Module ASRS", "height": 15000, ...},
    ...
}
```

---

## 🔌 API Endpoints

### Configuration
- `GET /api/v1/config/zones` - Zones industrielles
- `GET /api/v1/config/activites` - Activités RC
- `GET /api/v1/config/equipements` - Bibliothèque équipements

### DWG/DXF
- `POST /api/v1/dwg/floor-plan` - Générer plan d'étage
- `POST /api/v1/dwg/factory-layout` - Layout usine complet
- `GET /api/v1/dwg/download/{filename}` - Télécharger fichier

### IFC/BIM
- `POST /api/v1/ifc/create` - Créer modèle IFC
- `GET /api/v1/ifc/status` - Statut support IFC

### Text-to-3D
- `POST /api/v1/text3d/generate` - Générer modèle 3D
- `GET /api/v1/text3d/status/{task_id}` - Vérifier statut
- `POST /api/v1/text3d/equipment/{type}` - Générer équipement

### Vidéo
- `POST /api/v1/video/generate` - Générer vidéo IA
- `POST /api/v1/video/local` - Vidéo locale (MoviePy)

### Rendus
- `POST /api/v1/render/blender` - Rendu Blender
- `POST /api/v1/render/threejs-viewer` - Générer viewer web

---

## 🐳 Docker

### Build Multi-Stage
```bash
docker build -t allomaison/group2:latest ./group2
```

### Variables d'Environnement
```env
# APIs externes
MESHY_API_KEY=your_meshy_api_key
LUMA_API_KEY=your_luma_api_key
RUNWAY_API_KEY=your_runway_api_key
PIKA_API_KEY=your_pika_api_key

# Paths
OUTPUT_DIR=/app/output
DATA_DIR=/app/data

# Service
SERVICE_PORT=8002
```

### Démarrage
```bash
docker-compose up group2
```

---

## 📦 Dépendances Principales

| Package | Version | Usage |
|---------|---------|-------|
| FastAPI | 0.109.0 | API REST |
| ezdxf | 1.1.3 | DWG/DXF |
| ifcopenshell | 0.8.4 | IFC/BIM |
| moviepy | 1.0.3 | Vidéo |
| opencv | 4.9.0 | Traitement image |
| httpx | 0.26.0 | Clients API |
| trimesh | 4.0.8 | 3D processing |

---

## 🚀 Utilisation

### Exemple: Générer un layout d'usine
```python
import httpx

response = httpx.post("http://localhost:8002/api/v1/dwg/factory-layout", json={
    "project_name": "Usine_Polymeres_2025",
    "length": 100000,  # 100m
    "width": 50000,    # 50m
    "zones": [
        {"name": "Production", "type": "production", "x": 0, "y": 0, "width": 60000, "depth": 40000},
        {"name": "Stockage", "type": "stockage", "x": 65000, "y": 0, "width": 30000, "depth": 40000},
    ],
    "equipment": [
        {"type": "INJ-2500T", "x": 10000, "y": 10000},
        {"type": "EXT-SPC", "x": 30000, "y": 5000},
    ],
    "include_atex": True,
    "include_agv_paths": True
})

print(response.json())
```

---

## 📝 Licence

Propriétaire - ALLO MAISON © 2025
