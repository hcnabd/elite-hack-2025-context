"""
===========================================
Configuration centralisée - Groupe 3
Sourcing & Négociations B2B
===========================================
"""

import os
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Configuration principale de l'application"""
    
    # === APPLICATION ===
    APP_NAME: str = "RIBIF - Sourcing & Négociations"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = Field(default=False, description="Mode debug")
    
    # === PATHS ===
    APP_HOME: Path = Path("/app")
    DATA_DIR: Path = Path("/app/data")
    CACHE_DIR: Path = Path("/app/cache")
    LOGS_DIR: Path = Path("/app/logs")
    
    # === API SETTINGS ===
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_WORKERS: int = 4
    
    # === REDIS & CELERY ===
    REDIS_URL: str = Field(
        default="redis://redis:6379/0",
        description="URL Redis pour Celery"
    )
    CELERY_BROKER_URL: str = Field(default="redis://redis:6379/0")
    CELERY_RESULT_BACKEND: str = Field(default="redis://redis:6379/1")
    
    # === DATABASE ===
    DATABASE_URL: str = Field(
        default="postgresql://user:password@db:5432/sourcing",
        description="URL PostgreSQL"
    )
    
    # === SOURCING AI (Accio) ===
    ACCIO_API_KEY: Optional[str] = Field(
        default=None,
        description="Clé API Accio AI 2025"
    )
    ACCIO_BASE_URL: str = "https://api.accio.ai/v2025"
    ACCIO_TIMEOUT: int = 30
    
    # === COMPLIANCE (Keelvar) ===
    KEELVAR_API_KEY: Optional[str] = Field(
        default=None,
        description="Clé API Keelvar Strategic Sourcing"
    )
    KEELVAR_BASE_URL: str = "https://api.keelvar.com/v2"
    
    # === OPENAI / CLAUDE ===
    OPENAI_API_KEY: Optional[str] = Field(default=None)
    ANTHROPIC_API_KEY: Optional[str] = Field(
        default=None,
        description="Clé API Claude 3.5 Sonnet"
    )
    
    # === VOICE AI ===
    ELEVENLABS_API_KEY: Optional[str] = Field(
        default=None,
        description="Clé API ElevenLabs V3"
    )
    ELEVENLABS_VOICE_ID: str = Field(
        default="bella",
        description="Voix par défaut ElevenLabs"
    )
    
    RETELL_API_KEY: Optional[str] = Field(
        default=None,
        description="Clé API Retell AI"
    )
    RETELL_AGENT_ID: Optional[str] = Field(default=None)
    
    # === TWILIO ===
    TWILIO_ACCOUNT_SID: Optional[str] = Field(default=None)
    TWILIO_AUTH_TOKEN: Optional[str] = Field(default=None)
    TWILIO_PHONE_NUMBER: Optional[str] = Field(default=None)
    
    # === TRANSLATION ===
    DEEPL_API_KEY: Optional[str] = Field(
        default=None,
        description="Clé API DeepL Pro"
    )
    
    # === SOURCING CONFIG ===
    DEFAULT_REGIONS: List[str] = Field(
        default=["DZ", "MA", "TN", "FR", "DE", "IT"],
        description="Régions cibles par défaut"
    )
    SENSITIVE_MATERIALS: List[str] = Field(
        default=["PU", "isocyanate", "résine", "SGP", "UTG", "polyuréthane"],
        description="Matières nécessitant des autorisations"
    )
    
    # === NEGOTIATION CONFIG ===
    MAX_NEGOTIATION_ROUNDS: int = 5
    VOICE_LATENCY_TARGET_MS: int = 300
    DEFAULT_NEGOTIATION_STYLE: str = "win-win"
    
    # === SECURITY ===
    SECRET_KEY: str = Field(
        default="change-me-in-production",
        description="Clé secrète JWT"
    )
    ENCRYPTION_KEY: Optional[str] = Field(
        default=None,
        description="Clé AES-256 pour données sensibles"
    )
    
    # === CACHE ===
    CACHE_TTL_SECONDS: int = 3600
    CACHE_MAX_SIZE: int = 1000
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


class RegionConfig:
    """Configuration par région géographique"""
    
    REGIONS = {
        "DZ": {
            "name": "Algérie",
            "languages": ["ar-DZ", "fr-FR"],
            "currency": "DZD",
            "timezone": "Africa/Algiers",
            "compliance": ["ANDI", "AAPI"]
        },
        "MA": {
            "name": "Maroc",
            "languages": ["ar-MA", "fr-FR"],
            "currency": "MAD",
            "timezone": "Africa/Casablanca",
            "compliance": ["AMDIE"]
        },
        "TN": {
            "name": "Tunisie",
            "languages": ["ar-TN", "fr-FR"],
            "currency": "TND",
            "timezone": "Africa/Tunis",
            "compliance": ["FIPA"]
        },
        "FR": {
            "name": "France",
            "languages": ["fr-FR"],
            "currency": "EUR",
            "timezone": "Europe/Paris",
            "compliance": ["RGPD", "REACH"]
        },
        "DE": {
            "name": "Allemagne",
            "languages": ["de-DE", "en-GB"],
            "currency": "EUR",
            "timezone": "Europe/Berlin",
            "compliance": ["RGPD", "REACH"]
        }
    }
    
    @classmethod
    def get_region(cls, code: str) -> dict:
        return cls.REGIONS.get(code.upper(), cls.REGIONS["FR"])
    
    @classmethod
    def get_languages(cls, code: str) -> List[str]:
        return cls.get_region(code).get("languages", ["en-GB"])


class MaterialConfig:
    """Configuration pour matières sensibles"""
    
    SENSITIVE_MATERIALS = {
        "PU": {
            "name": "Polyuréthane",
            "requires_authorization": True,
            "ministry": "Ministère Énergie/Mines",
            "certifications": ["ISO9001", "REACH", "UL"]
        },
        "isocyanate": {
            "name": "Isocyanates",
            "requires_authorization": True,
            "ministry": "Ministère Énergie/Mines",
            "certifications": ["ISO9001", "REACH", "UL"],
            "hazard_class": "danger"
        },
        "SGP": {
            "name": "Verre SGP (SentryGlas)",
            "requires_authorization": False,
            "certifications": ["ISO9001", "EN12600"]
        },
        "UTG": {
            "name": "Ultra-Thin Glass",
            "requires_authorization": False,
            "certifications": ["ISO9001"]
        },
        "résine": {
            "name": "Résines industrielles",
            "requires_authorization": True,
            "ministry": "Ministère Industrie",
            "certifications": ["ISO9001", "REACH"]
        }
    }
    
    @classmethod
    def requires_authorization(cls, material: str) -> bool:
        mat = cls.SENSITIVE_MATERIALS.get(material.lower())
        return mat.get("requires_authorization", False) if mat else False
    
    @classmethod
    def get_required_certifications(cls, material: str) -> List[str]:
        mat = cls.SENSITIVE_MATERIALS.get(material.lower())
        return mat.get("certifications", []) if mat else []


# Instance globale de configuration
settings = Settings()


def init_directories():
    """Crée les répertoires nécessaires"""
    for dir_path in [settings.DATA_DIR, settings.CACHE_DIR, settings.LOGS_DIR]:
        dir_path.mkdir(parents=True, exist_ok=True)
