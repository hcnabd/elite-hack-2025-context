"""
===========================================
Main API Router - Routes principales
===========================================
"""

from datetime import datetime
from typing import Dict, Any
from fastapi import APIRouter, Depends
from loguru import logger

from ..config import settings

router = APIRouter(tags=["General"])


@router.get("/")
async def root() -> Dict[str, Any]:
    """Route racine - Informations du service"""
    return {
        "service": "RIBIF Group 3 - Sourcing & Négociations",
        "version": settings.APP_VERSION,
        "modules": [
            "Module 4: Sourcing Intelligent (Accio AI, Keelvar)",
            "Module 5: Négociation IA Multilingue (Vocal + Texte)"
        ],
        "status": "running",
        "features": [
            "B2B Supplier Matching",
            "RFQ Automation",
            "Voice Negotiations (ElevenLabs + Retell)",
            "Compliance & Vetting (ANDI/AAPI)",
            "Multilingual Support (FR, AR, EN, DE)"
        ],
        "timestamp": datetime.now().isoformat()
    }


@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """Healthcheck endpoint"""
    from ..providers.accio_client import AccioClient
    from ..negotiations.voice_engine import VoiceEngine
    
    # Vérifier les services
    accio = AccioClient()
    voice = VoiceEngine()
    
    voice_status = await voice.health_check()
    
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {
            "accio_configured": accio.is_configured,
            "voice_services": voice_status,
            "redis_configured": settings.REDIS_URL is not None,
            "database_configured": settings.DATABASE_URL is not None
        },
        "version": settings.APP_VERSION
    }


@router.get("/config")
async def get_config() -> Dict[str, Any]:
    """Configuration publique (non sensible)"""
    return {
        "default_regions": settings.DEFAULT_REGIONS,
        "sensitive_materials": settings.SENSITIVE_MATERIALS,
        "max_negotiation_rounds": settings.MAX_NEGOTIATION_ROUNDS,
        "voice_latency_target_ms": settings.VOICE_LATENCY_TARGET_MS,
        "cache_ttl_seconds": settings.CACHE_TTL_SECONDS
    }


@router.get("/metrics")
async def get_metrics() -> Dict[str, Any]:
    """Métriques du service"""
    from ..tasks.celery_app import celery_app
    
    # Statistiques Celery
    try:
        inspect = celery_app.control.inspect()
        active_tasks = inspect.active() or {}
        scheduled_tasks = inspect.scheduled() or {}
        
        celery_stats = {
            "active_tasks": sum(len(v) for v in active_tasks.values()),
            "scheduled_tasks": sum(len(v) for v in scheduled_tasks.values()),
            "workers": list(active_tasks.keys())
        }
    except Exception:
        celery_stats = {"status": "unavailable"}
    
    return {
        "timestamp": datetime.now().isoformat(),
        "celery": celery_stats,
        "kpi_targets": {
            "sourcing_time_target_hours": 48,
            "negotiation_success_rate_target": 0.75,
            "savings_target_percent": 15,
            "voice_latency_target_ms": 300
        }
    }


@router.get("/regions")
async def list_regions() -> Dict[str, Any]:
    """Liste les régions supportées"""
    from ..config import RegionConfig
    
    return {
        "regions": RegionConfig.REGIONS,
        "default": settings.DEFAULT_REGIONS
    }


@router.get("/materials")
async def list_materials() -> Dict[str, Any]:
    """Liste les types de matières et leurs exigences"""
    from ..config import MaterialConfig
    
    return {
        "materials": MaterialConfig.SENSITIVE_MATERIALS,
        "sensitive_list": settings.SENSITIVE_MATERIALS
    }
