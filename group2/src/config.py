"""
Configuration centrale - GROUPE 2 : Modélisation BIM & Visualisation
ALLO MAISON - Industrie 5.0
"""
import os
from typing import Optional, List, Dict

# ===========================================
# Identification système
# ===========================================
SYSTEM_NAME = "ALLO MAISON - BIM & VISUALIZATION"
VERSION = "2.0.0"
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

# ===========================================
# APIs Externes
# ===========================================
# Meshy.ai pour Text-to-3D
MESHY_API_KEY = os.getenv("MESHY_API_KEY")
MESHY_API_URL = "https://api.meshy.ai/v2"

# Luma AI pour animations 3D
LUMA_API_KEY = os.getenv("LUMA_API_KEY")
LUMA_API_URL = "https://api.lumalabs.ai/dream-machine/v1"

# Runway ML pour vidéos
RUNWAY_API_KEY = os.getenv("RUNWAY_API_KEY")
RUNWAY_API_URL = "https://api.runwayml.com/v1"

# Pika Labs pour HD videos
PIKA_API_KEY = os.getenv("PIKA_API_KEY")

# ===========================================
# Paths
# ===========================================
DATA_DIR = os.getenv("DATA_DIR", "/app/data")
OUTPUT_DIR = os.getenv("OUTPUT_DIR", "/app/output")
TEMPLATES_DIR = os.getenv("TEMPLATES_DIR", "/app/templates")
BLENDER_PATH = os.getenv("BLENDER_PATH", "/usr/bin/blender")

# ===========================================
# Base de données
# ===========================================
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@db:5432/ribif")

# ===========================================
# IMPLANTATION & FONCIER - Zones Industrielles ANDI/AAPI
# ===========================================
IMPLANTATION_ZONES = [
    {
        "code": "ZI-ROUIBA",
        "name": "Zone Industrielle Rouïba",
        "region": "Alger",
        "superficie_ha": 450,
        "type": "terrain_industriel_lourd",
        "utilities": ["électricité_HT", "gaz_industriel", "eau_process", "fibre_optique"],
        "access": ["autoroute_est_ouest", "port_alger", "aéroport_houari"],
        "andi_eligible": True,
        "aapi_eligible": True,
    },
    {
        "code": "ZI-SETIF",
        "name": "Zone Industrielle Sétif",
        "region": "Sétif",
        "superficie_ha": 320,
        "type": "terrain_industriel_lourd",
        "utilities": ["électricité_HT", "gaz_industriel", "eau_process"],
        "access": ["autoroute", "gare_fret"],
        "andi_eligible": True,
        "aapi_eligible": True,
    },
    {
        "code": "ZI-ORAN",
        "name": "Zone Industrielle Es-Sénia",
        "region": "Oran",
        "superficie_ha": 280,
        "type": "terrain_industriel_lourd",
        "utilities": ["électricité_HT", "gaz_industriel", "eau_process", "fibre_optique"],
        "access": ["port_oran", "aéroport", "autoroute"],
        "andi_eligible": True,
        "aapi_eligible": True,
    },
]

# Justifications foncières pour usine ALLO MAISON
FONCIER_REQUIREMENTS = {
    "lignes_lourdes": [
        "Extrusion multi-vis (SPC, profils)",
        "Injection plastique 100T-5000T",
        "Thermoformage XL (portes XXL)",
        "Ligne SPC clipsable automatisée",
    ],
    "flux_logistiques": [
        "AGV/AMR pour logistique interne",
        "ASRS (stockage automatisé grande hauteur)",
        "Quais chargement/déchargement",
        "Zone préparation commandes",
    ],
    "stockage": [
        "Silos matières premières (granulés)",
        "Zones ATEX (solvants peinture)",
        "Magasin produits finis",
        "Zone quarantaine qualité",
    ],
    "hauteurs_utiles": {
        "thermoformage_xl": 8.0,  # mètres
        "portes_xxl": 10.0,
        "asrs_stockage": 15.0,
        "zone_logistique": 12.0,
    },
}

# ===========================================
# ACTIVITÉS INDUSTRIELLES - Registre du Commerce (RC)
# ===========================================
ACTIVITES_RC = [
    {
        "code": "RC-01",
        "libelle": "Fabrication industrielle automatisée de panneaux polymères et composites",
        "materiaux": ["PU", "PVC", "SPC", "EPS", "ASA", "ABS", "PC"],
        "process": ["extrusion", "lamination", "découpe"],
    },
    {
        "code": "RC-02",
        "libelle": "Fabrication de revêtements de sol SPC à système clic étanche",
        "materiaux": ["SPC", "PVC", "pierre_calcaire"],
        "process": ["extrusion_multicouche", "embossage", "clic_système"],
    },
    {
        "code": "RC-03",
        "libelle": "Fabrication de portes intérieures, extérieures, techniques et grand format",
        "materiaux": ["polymère", "composite", "PVC", "aluminium"],
        "process": ["injection", "assemblage", "finition_surface"],
    },
    {
        "code": "RC-04",
        "libelle": "Fabrication de panneaux muraux décoratifs et techniques",
        "materiaux": ["PVC_film", "MDF", "composite"],
        "process": ["lamination", "peinture_robotisée", "impression_3D"],
    },
    {
        "code": "RC-05",
        "libelle": "Fabrication de pièces thermoformées toutes dimensions",
        "materiaux": ["ABS", "PMMA", "PC", "PET", "PP"],
        "process": ["thermoformage", "découpe_CNC", "finition"],
    },
    {
        "code": "RC-06",
        "libelle": "Fabrication d'articles moulés par injection et extrusion plastique",
        "materiaux": ["PP", "PE", "ABS", "PA", "POM"],
        "process": ["injection_100T_5000T", "extrusion", "soufflage"],
    },
    {
        "code": "RC-07",
        "libelle": "Fabrication de verre de sécurité laminé/trempé et verre ultra-mince flexible",
        "materiaux": ["verre_float", "verre_UTG", "PVB_interlayer"],
        "process": ["trempe", "lamination", "découpe_laser"],
    },
    {
        "code": "RC-08",
        "libelle": "Fabrication de produits à base de résines polymères",
        "materiaux": ["PU", "polyurée", "époxy", "acrylique"],
        "process": ["coulée", "projection", "moulage"],
    },
    {
        "code": "RC-09",
        "libelle": "Fabrication de films décoratifs, techniques, LED et chauffants intégrés",
        "materiaux": ["PET", "films_conducteurs", "LED_flexibles"],
        "process": ["lamination", "intégration_électronique", "découpe"],
    },
    {
        "code": "RC-10",
        "libelle": "Fabrication de systèmes constructifs modulaires et accessoires techniques",
        "materiaux": ["composite", "aluminium", "polymère"],
        "process": ["assemblage", "usinage_CNC", "intégration"],
    },
]

# ===========================================
# Configuration BIM / IFC
# ===========================================
IFC_SCHEMA = "IFC4"
IFC_APPLICATION = "ALLO_MAISON_BIM"
IFC_VERSION = "2.0"

BIM_LAYERS = {
    "STRUCTURE": {"color": 1, "description": "Structure porteuse"},
    "WALLS": {"color": 2, "description": "Murs et cloisons"},
    "EQUIPMENT": {"color": 3, "description": "Équipements industriels"},
    "HVAC": {"color": 4, "description": "CVC et utilités"},
    "ELECTRICAL": {"color": 5, "description": "Installations électriques"},
    "PLUMBING": {"color": 6, "description": "Plomberie et fluides"},
    "FIRE_SAFETY": {"color": 7, "description": "Sécurité incendie"},
    "LOGISTICS": {"color": 8, "description": "Flux logistiques"},
    "ATEX_ZONES": {"color": 9, "description": "Zones ATEX"},
    "DIMENSIONS": {"color": 10, "description": "Cotations"},
    "ANNOTATIONS": {"color": 11, "description": "Annotations"},
}

# ===========================================
# Configuration Vidéo / Rendu
# ===========================================
VIDEO_PRESETS = {
    "presentation_4k": {
        "resolution": (3840, 2160),
        "fps": 30,
        "codec": "h265",
        "bitrate": "50M",
    },
    "presentation_hd": {
        "resolution": (1920, 1080),
        "fps": 24,
        "codec": "h264",
        "bitrate": "20M",
    },
    "web_preview": {
        "resolution": (1280, 720),
        "fps": 24,
        "codec": "h264",
        "bitrate": "8M",
    },
    "social_media": {
        "resolution": (1080, 1080),
        "fps": 30,
        "codec": "h264",
        "bitrate": "10M",
    },
}

RENDER_SETTINGS = {
    "blender": {
        "engine": "CYCLES",
        "samples": 128,
        "denoising": True,
        "gpu_enabled": True,
    },
    "three_js": {
        "antialias": True,
        "shadows": True,
        "tone_mapping": "ACESFilmic",
    },
}

# ===========================================
# Machines et équipements pour plans
# ===========================================
EQUIPMENT_LIBRARY = {
    "INJ-100T": {"name": "Presse injection 100T", "width": 2500, "depth": 3000, "height": 2500},
    "INJ-250T": {"name": "Presse injection 250T", "width": 3000, "depth": 4000, "height": 2800},
    "INJ-500T": {"name": "Presse injection 500T", "width": 4000, "depth": 5500, "height": 3200},
    "INJ-1000T": {"name": "Presse injection 1000T", "width": 5000, "depth": 7000, "height": 3500},
    "INJ-2500T": {"name": "Presse injection 2500T", "width": 7000, "depth": 10000, "height": 4000},
    "INJ-5000T": {"name": "Presse injection 5000T", "width": 9000, "depth": 14000, "height": 4500},
    "EXT-SPC": {"name": "Ligne extrusion SPC", "width": 2000, "depth": 25000, "height": 3000},
    "EXT-45": {"name": "Extrudeuse 45mm", "width": 1500, "depth": 8000, "height": 2000},
    "EXT-90": {"name": "Extrudeuse 90mm", "width": 2000, "depth": 12000, "height": 2500},
    "THF-2000": {"name": "Thermoformeuse 2000mm", "width": 4000, "depth": 6000, "height": 4000},
    "THF-3000": {"name": "Thermoformeuse 3000mm (XXL)", "width": 5000, "depth": 8000, "height": 5000},
    "PNT-ROBOT": {"name": "Cabine peinture robotisée", "width": 6000, "depth": 10000, "height": 5000},
    "SILO-30": {"name": "Silo 30m³", "width": 3000, "depth": 3000, "height": 8000},
    "ASRS-UNIT": {"name": "Module ASRS", "width": 2500, "depth": 1000, "height": 15000},
    "AGV-STATION": {"name": "Station AGV", "width": 2000, "depth": 2000, "height": 500},
}

# ===========================================
# Service Configuration
# ===========================================
SERVICE_NAME = "Module 2 - Modélisation BIM & Visualisation"
SERVICE_PORT = int(os.getenv("SERVICE_PORT", "8002"))
API_VERSION = "2.0.0"

# Chemins de sortie spécifiques
VIDEO_OUTPUT_DIR = os.path.join(OUTPUT_DIR, "video")
RENDER_OUTPUT_DIR = os.path.join(OUTPUT_DIR, "renders")
DWG_OUTPUT_DIR = os.path.join(OUTPUT_DIR, "dwg")
IFC_OUTPUT_DIR = os.path.join(OUTPUT_DIR, "ifc")

# Paramètres vidéo
FPS = 30

