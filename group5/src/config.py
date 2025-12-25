"""
Configuration centrale du CERVEAU DIGITAL ALLO MAISON 5.0
"""
import os
from typing import Optional

# Configuration simple sans BaseSettings pour compatibilité

# Identification système
SYSTEM_NAME = "CERVEAU DIGITAL ALLO MAISON 5.0"
VERSION = "1.0.0"
DEBUG = os.getenv("DEBUG", "false").lower() == "true"

# APIs IA
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = "gpt-4o"

# Base de données
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@db:5432/ribif")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

# MQTT / IoT
MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_TOPIC_PREFIX = "allomaison/factory"

# Seuils de sécurité industrielle
ATEX_TEMP_MAX = 85.0  # °C
ATEX_PRESSURE_MAX = 10.0  # bar
VIBRATION_ALERT_THRESHOLD = 8.0  # mm/s

# Optimisation
TCO_LIFETIME_YEARS = 10
ENERGY_COST_PER_KWH = 0.12  # €/kWh

# Zones usine ALLO MAISON
FACTORY_ZONES = [
    {"id": "Z1", "name": "Injection 100T-5000T", "atex": False},
    {"id": "Z2", "name": "Extrusion SPC", "atex": False},
    {"id": "Z3", "name": "Thermoformage", "atex": False},
    {"id": "Z4", "name": "Peinture Robotisée", "atex": True},
    {"id": "Z5", "name": "Stockage Solvants", "atex": True},
    {"id": "Z6", "name": "Recyclage SBR/EPDM", "atex": False},
    {"id": "Z7", "name": "Verre UTG", "atex": False},
    {"id": "Z8", "name": "Logistique ASRS/AGV", "atex": False},
]

# Matériaux supportés
MATERIALS = [
    {"code": "PU", "name": "Polyuréthane", "process": ["injection", "coulée"]},
    {"code": "POLYUREA", "name": "Polyurée", "process": ["pulvérisation", "coulée"]},
    {"code": "EPOXY", "name": "Résine Époxy", "process": ["moulage", "infusion"]},
    {"code": "PP", "name": "Polypropylène", "process": ["injection", "extrusion"]},
    {"code": "PE", "name": "Polyéthylène", "process": ["injection", "extrusion", "thermoformage"]},
    {"code": "SBR", "name": "Styrène-Butadiène (recyclé)", "process": ["extrusion", "calandrage"]},
    {"code": "EPDM", "name": "EPDM (recyclé)", "process": ["extrusion", "moulage"]},
    {"code": "UTG", "name": "Verre Ultra-Thin", "process": ["découpe", "traitement"]},
]

# Processus disponibles
PROCESSES = [
    {"code": "INJ", "name": "Injection", "machines": ["100T", "250T", "500T", "1000T", "2500T", "5000T"]},
    {"code": "EXT", "name": "Extrusion SPC", "machines": ["EXT-45", "EXT-90", "EXT-120"]},
    {"code": "THF", "name": "Thermoformage", "machines": ["THF-2000", "THF-3000"]},
    {"code": "PNT", "name": "Peinture Robotisée", "machines": ["KUKA-PNT-1", "KUKA-PNT-2"]},
    {"code": "RCY", "name": "Recyclage", "machines": ["GRIND-01", "WASH-01", "PELLET-01"]},
]

# Export marchés cibles
EXPORT_MARKETS = ["MENA", "Afrique", "Europe"]

# Niveaux d'autonomie
AUTONOMY_LEVEL = 0.99  # 99% autonome
HUMAN_VALIDATION_ROLE = "CEO"  # Seul le CEO valide les décisions stratégiques
