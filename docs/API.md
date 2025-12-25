# API RIBIF — Guide d'utilisation

Ce document décrit les endpoints exposés par les modules des groupes 1→5, exemples d'appels `curl` et snippets Python `requests`, et commandes utiles pour tester localement.

## Préliminaires
- Ports et bases :
  - Groupe 1 (Import & Analyse) : `http://localhost:8001`
  - Groupe 2 (Modélisation BIM) : `http://localhost:8002`
  - Groupe 3 (Sourcing) : `http://localhost:8000`
  - Groupe 4 (Business & Catalogue) : `http://localhost:8003`
  - Groupe 5 API (Cerveau Digital) : `http://localhost:8502`
  - Groupe 5 Dashboard (Streamlit) : `http://localhost:8501`
- Auth : variables `.env`. Si un service requiert une clé, envoyez `Authorization: Bearer <API_KEY>`.
- Vérifier santé : `GET /health` retourne un simple statut JSON.

### Variables d'environnement clés
```env
# Groupe 2 - APIs externes
MESHY_API_KEY=xxx          # Meshy.ai pour Text-to-3D
LUMA_API_KEY=xxx           # Luma AI pour animations 3D
RUNWAY_API_KEY=xxx         # Runway ML pour vidéos IA
PIKA_API_KEY=xxx           # Pika Labs pour upscaling HD

# Groupe 5 - IA et services
OPENAI_API_KEY=xxx         # OpenAI pour décisions IA
DATABASE_URL=xxx           # PostgreSQL
MQTT_BROKER=localhost      # Broker MQTT pour IoT
```

---

## Format général
- Requêtes JSON : header `Content-Type: application/json`.
- Upload fichiers : `multipart/form-data` (champ `file` ou `files[]`).
- Réponse standard : `{ "status":"ok"|"error", "data": ... }`.

---

## Groupe 1 — Import et Analyse (Modules 1 & 6)
Base : `http://localhost:8001`

- `GET /health` — état du service.

- `POST /api/extract` — Extraire spécifications depuis PDF / DWG
  - Type : `multipart/form-data`
  - Champs : `file` (PDF/DWG), option `format` (`json`|`csv`)
  - Exemple `curl` :
```bash
curl -X POST http://localhost:8001/api/extract \
  -F "file=@/chemin/vers/doc.pdf" \
  -F "format=json"
```
  - Exemple Python :
```python
import requests
with open('doc.pdf','rb') as f:
    resp = requests.post('http://localhost:8001/api/extract', files={'file':f}, data={'format':'json'})
print(resp.json())
```

- `POST /api/tco` — Calcul TCO (Module 6)
  - Type : `application/json`
  - Payload :
    ```json
    { "parts": [{"id":"P1","cost":1000,"mtbf_hours":10000}], "lifetime_years":5 }
    ```
  - Exemple `curl` :
```bash
curl -X POST http://localhost:8001/api/tco \
  -H "Content-Type: application/json" \
  -d '{"parts":[{"id":"P1","cost":1000,"mtbf_hours":10000}],"lifetime_years":5}'
```

---

## Groupe 2 — Modélisation BIM & Visualisation (Modules 2 & 3)
Base : `http://localhost:8002`

### Endpoints Santé & Configuration

- `GET /health` — état du service avec version et support IFC
- `GET /` — liste des endpoints disponibles

- `GET /api/v1/config/zones` — Zones d'implantation ANDI/AAPI
  - Réponse : liste des zones industrielles (Rouïba, Sétif, Oran...)

- `GET /api/v1/config/activites` — Activités RC (Registre du Commerce)
  - Réponse : 10 activités industrielles avec codes RC

- `GET /api/v1/config/equipements` — Bibliothèque d'équipements
  - Réponse : équipements avec dimensions (INJ-100T à INJ-5000T, EXT-SPC, THF-3000...)

### Endpoints DWG/DXF

- `POST /api/v1/dwg/floor-plan` — Génération plan d'étage
  - Payload :
    ```json
    {
      "project_name": "Usine_2025",
      "length": 50000,
      "width": 30000,
      "zones": [{"name": "Production", "type": "production", "x": 0, "y": 0}],
      "view_type": "top"
    }
    ```
  - Réponse : chemin fichier DXF généré

- `POST /api/v1/dwg/factory-layout` — Layout usine complet avec zones et équipements
  - Payload :
    ```json
    {
      "project_name": "Usine_Polymeres",
      "length": 100000,
      "width": 50000,
      "zones": [{"name": "Production", "type": "production"}],
      "equipment": [{"type": "INJ-2500T", "x": 10000, "y": 10000}],
      "include_agv_paths": true,
      "include_atex": true,
      "export_png": true
    }
    ```
  - Réponse : chemins DXF et PNG

- `GET /api/v1/dwg/download/{filename}` — Télécharger fichier DXF

Exemple `curl` (layout usine) :
```bash
curl -X POST http://localhost:8002/api/v1/dwg/factory-layout \
  -H "Content-Type: application/json" \
  -d '{"project_name":"Usine_Test","length":50000,"width":30000,"zones":[{"name":"Prod","type":"production"}],"equipment":[]}'
```

### Endpoints IFC/BIM

- `POST /api/v1/ifc/create` — Créer modèle IFC/BIM
  - Payload :
    ```json
    {
      "project_name": "Usine_BIM",
      "site_name": "Site ALLO MAISON",
      "building_name": "Usine Production",
      "length": 100000,
      "width": 50000,
      "height": 12000,
      "floors": 2,
      "zones": [],
      "equipment": [],
      "include_mep": true,
      "include_atex": true
    }
    ```
  - Réponse : project_id, chemin IFC, surface totale

- `GET /api/v1/ifc/status` — Statut support IFC (ifcopenshell disponible ?)

### Endpoints Text-to-3D (Meshy.ai / Luma AI)

- `POST /api/v1/text3d/generate` — Générer modèle 3D depuis description textuelle
  - Payload :
    ```json
    {
      "prompt": "Industrial injection molding machine 2500 tons",
      "style": "realistic",
      "provider": "meshy",
      "output_format": "glb"
    }
    ```
  - Réponse : task_id pour suivi

- `GET /api/v1/text3d/status/{task_id}?provider=meshy` — Vérifier statut génération

- `POST /api/v1/text3d/equipment/{equipment_type}` — Générer modèle 3D pour équipement
  - Exemple : `/api/v1/text3d/equipment/INJ-2500T?style=realistic`

Exemple `curl` (Text-to-3D) :
```bash
curl -X POST http://localhost:8002/api/v1/text3d/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt":"Machine industrielle de thermoformage","style":"realistic","provider":"meshy"}'
```

### Endpoints Vidéo (Runway ML / Pika Labs)

- `POST /api/v1/video/generate` — Générer vidéo IA (Runway ML Gen-3)
  - Payload :
    ```json
    {
      "prompt": "Drone flythrough of modern industrial factory",
      "duration": 5,
      "upscale_to_4k": true,
      "image_url": null
    }
    ```
  - Réponse : video_id, status, provider

- `POST /api/v1/video/local` — Créer vidéo localement (MoviePy)
  - Payload : `{ "images": ["/path/img1.png"], "output_name": "factory_tour", "title": "Visite Usine" }`

Exemple `curl` (génération vidéo) :
```bash
curl -X POST http://localhost:8002/api/v1/video/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt":"Cinematic tour of a polymer manufacturing plant","duration":5,"upscale_to_4k":true}'
```

### Endpoints Rendus 3D (Blender / Three.js)

- `POST /api/v1/render/blender` — Lancer rendu Blender
  - Params : `blend_file`, `output_name`, `resolution_x`, `resolution_y`, `samples`, `engine` (CYCLES/EEVEE)

- `POST /api/v1/render/threejs-viewer` — Générer viewer Three.js interactif
  - Params : `model_path` (GLTF/GLB), `title`

### Endpoints Fichiers

- `GET /api/v1/files` — Lister fichiers générés
- `DELETE /api/v1/files/{filename}` — Supprimer fichier

---

## Groupe 3 — Sourcing et Négociations (Modules 4 & 5)
Base : `http://localhost:8000`

- `POST /api/sourcing` — Rechercher fournisseurs
  - Payload : `{ "item":"roue","requirements": {"material":"steel","qty":1000} }`
  - Réponse : liste de fournisseurs avec score/prix.

- `POST /api/negotiate` — Négociation IA (texte)
  - Payload : `{ "supplier_id":"S123","offer":{"price":1200},"mode":"text" }`
  - Réponse : `{ "counter_offer": {...} }`.

- (Si vocal) `POST /api/negotiate/voice` — envoi d'audio `multipart/form-data` ou stream WebSocket (vérifier implémentation dans `group3/src`).

Exemple `curl` :
```bash
curl -X POST http://localhost:8000/api/negotiate \
  -H "Content-Type: application/json" \
  -d '{"supplier_id":"S123","offer":{"price":1200},"mode":"text"}'
```

---

## Groupe 4 — Business & Catalogue (Modules 7 & 9)
Base : `http://localhost:8003`

- `POST /api/business-plan` — Génération Business Plan Excel
  - Payload : projections ventes / coûts
  - Réponse : URL de téléchargement `.xlsx`.

- `POST /api/catalog` — Construire catalogue multi-format
  - Type : `multipart/form-data` (ex: `images[]` + `metadata` JSON)

Exemple upload :
```bash
curl -X POST http://localhost:8003/api/catalog \
  -F "images[]=@img1.jpg" \
  -F "metadata={\"products\":[{\"id\":\"P1\",\"name\":\"Roue\"}] }"
```

---

## Groupe 5 — CERVEAU DIGITAL & Digital Twin (Module 8)
Base API : `http://localhost:8502` | Dashboard Streamlit : `http://localhost:8501`

### Endpoints Santé & Info

- `GET /health` — état du service avec niveau d'autonomie
- `GET /` — liste des endpoints disponibles

### Endpoints Décision IA (Autonome 99%)

- `POST /api/decision/material-process` — Décision automatique matière + process
  - Payload :
    ```json
    {
      "specs": {
        "application": "facade_panel",
        "dimensions": {"length": 2000, "width": 1000, "thickness": 8},
        "quantity": 1000,
        "properties": {"uv_resistant": true}
      },
      "constraints": {
        "max_cost": 50000,
        "max_delay_days": 15,
        "recycled_required": true,
        "export_market": "EU"
      }
    }
    ```
  - Réponse : décision matière, process, justification, score confiance

- `GET /api/decision/materials` — Liste matériaux disponibles (PP, ABS, PC, PMMA...)
- `GET /api/decision/processes` — Liste process disponibles (INJ, EXT, THF, ROT...)

Exemple `curl` (décision IA) :
```bash
curl -X POST http://localhost:8502/api/decision/material-process \
  -H "Content-Type: application/json" \
  -d '{"specs":{"application":"facade_panel","quantity":500},"constraints":{"max_cost":30000}}'
```

### Endpoints Digital Twin

- `GET /api/twin/state` — État complet du jumeau numérique (machines, zones, alertes)
- `GET /api/twin/kpis` — KPIs temps réel (OEE, TRS, disponibilité, qualité)
- `GET /api/twin/machines` — Liste des machines
- `GET /api/twin/machines/{machine_id}` — Détail d'une machine
- `GET /api/twin/zones` — Liste des zones usine

- `POST /api/twin/simulate` — Simulation prédictive
  - Payload :
    ```json
    {
      "scenario": "peak",
      "duration_hours": 48
    }
    ```
  - Scénarios : `normal`, `peak`, `failure`, `maintenance`

Exemple `curl` (simulation) :
```bash
curl -X POST http://localhost:8502/api/twin/simulate \
  -H "Content-Type: application/json" \
  -d '{"scenario":"failure","duration_hours":24}'
```

### Endpoints Maintenance Prédictive

- `GET /api/maintenance/predict/{machine_id}` — Prédiction risque de panne
  - Réponse : risk_score, risk_level, temps estimé avant panne, recommandations

- `GET /api/maintenance/schedule` — Planning maintenance optimisé (30 jours)
- `GET /api/maintenance/all-predictions` — Prédictions toutes machines (triées par risque)

Exemple `curl` (prédiction) :
```bash
curl http://localhost:8502/api/maintenance/predict/INJ-001
```

### Endpoints Optimisation

- `POST /api/optimization/tco` — Calcul TCO (Total Cost of Ownership)
  - Payload :
    ```json
    {
      "machine_id": "INJ-001",
      "usage_hours_per_year": 6000,
      "maintenance_cost_per_year": 5000,
      "acquisition_cost": 100000
    }
    ```

- `GET /api/optimization/energy` — Analyse consommation énergétique
  - Réponse : consommation par machine, coûts, recommandations économies

- `POST /api/optimization/schedule` — Optimisation ordonnancement
  - Payload :
    ```json
    {
      "order_ids": ["CMD-001", "CMD-002", "CMD-003"],
      "objective": "time"
    }
    ```
  - Objectifs : `time`, `cost`, `energy`

Exemple `curl` (TCO) :
```bash
curl -X POST http://localhost:8502/api/optimization/tco \
  -H "Content-Type: application/json" \
  -d '{"machine_id":"INJ-001","usage_hours_per_year":6000,"maintenance_cost_per_year":5000,"acquisition_cost":100000}'
```

### Endpoints Sécurité

- `GET /api/security/atex/status` — Statut zones ATEX (température, pression, violations)
- `GET /api/security/cyber/report` — Rapport cybersécurité
- `GET /api/security/compliance` — Rapport conformité RC/ANDI/AAPI
- `GET /api/security/alerts` — Alertes actives (non résolues)

Exemple `curl` (statut ATEX) :
```bash
curl http://localhost:8502/api/security/atex/status
```

### Endpoints Production

- `GET /api/production/status` — Statut global production
- `GET /api/production/agv` — Statut flotte AGV/AMR

### Dashboard Streamlit

Pour le dashboard interactif avec visualisation 3D, KPIs temps réel et graphiques :
```bash
# Ouvrir dans le navigateur
http://localhost:8501
```

Pages disponibles :
- **🏠 Accueil** : Vue d'ensemble système
- **🧠 Décision IA** : Interface décision matière/process
- **🏭 Digital Twin** : Jumeau numérique 3D temps réel
- **🔧 Maintenance** : Prédictions et planning
- **⚡ Optimisation** : TCO, énergie, ordonnancement
- **🛡️ Sécurité** : ATEX, cyber, conformité
- **📊 Rapports** : Exports et historiques

---

## Dépannage rapide
- 400 Bad Request : vérifier schéma JSON ou champs manquants.
- 401/403 : vérifier variables d'environnement et header `Authorization`.
- 503 Service Unavailable : service externe non disponible (Blender, ifcopenshell, APIs IA).
- Erreur multipart / 422 : vérifier que `python-multipart` est installé.
- Logs :
```bash
docker-compose logs -f <service_name>
docker-compose ps
```
- Tester health :
```bash
curl http://localhost:8001/health   # Groupe 1
curl http://localhost:8002/health   # Groupe 2
curl http://localhost:8502/health   # Groupe 5 API
```

---

## Tests rapides recommandés
1. Reconstruire et démarrer :
```bash
docker-compose up -d --build
```
2. Vérifier services en écoute :
```bash
docker-compose ps
```
3. Lancer un test d'extraction (Groupe 1) :
```bash
curl -X POST http://localhost:8001/api/extract -F "file=@sample.pdf" -F "format=json"
```
4. Tester génération plan (Groupe 2) :
```bash
curl -X POST http://localhost:8002/api/v1/dwg/floor-plan \
  -H "Content-Type: application/json" \
  -d '{"length":50000,"width":30000,"zones":[]}'
```
5. Tester décision IA (Groupe 5) :
```bash
curl -X POST http://localhost:8502/api/decision/material-process \
  -H "Content-Type: application/json" \
  -d '{"specs":{"application":"panel","quantity":100}}'
```
6. Tester KPIs Digital Twin (Groupe 5) :
```bash
curl http://localhost:8502/api/twin/kpis
```

---
