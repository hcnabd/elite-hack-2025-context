"""
===========================================
RIBIF Group 3 - Sourcing & Négociations IA
===========================================
Application FastAPI principale
Version modulaire 2.0

Modules:
- Module 4: Sourcing Intelligent (Accio AI, Keelvar)
- Module 5: Négociation IA Multilingue (Vocal + Texte)

Régions: MENA (DZ, MA, TN), Afrique, Europe
"""

from contextlib import asynccontextmanager
from datetime import datetime
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
import sys

from .config import settings
from .api import (
    main_router,
    sourcing_router,
    negotiations_router,
    compliance_router
)


# === Configuration du logging ===

logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
           "<level>{level: <8}</level> | "
           "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
           "<level>{message}</level>",
    level=settings.LOG_LEVEL
)


# === Lifespan (startup/shutdown) ===

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Gestion du cycle de vie de l'application"""
    # Startup
    logger.info("=" * 60)
    logger.info("RIBIF Group 3 - Sourcing & Négociations v2.0")
    logger.info("=" * 60)
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Debug mode: {settings.DEBUG}")
    logger.info(f"Default regions: {settings.DEFAULT_REGIONS}")
    logger.info("=" * 60)
    
    # Vérifier la configuration
    _log_config_status()
    
    yield
    
    # Shutdown
    logger.info("Shutting down RIBIF Group 3...")
    
    # Fermer les connexions
    from .providers.accio_client import AccioClient
    from .negotiations.voice_engine import VoiceEngine
    
    accio = AccioClient()
    voice = VoiceEngine()
    
    await accio.close()
    await voice.close()
    
    logger.info("Shutdown complete")


def _log_config_status():
    """Log le statut de la configuration"""
    configs = {
        "Accio AI": bool(settings.ACCIO_API_KEY),
        "Keelvar": bool(settings.KEELVAR_API_KEY),
        "ElevenLabs": bool(settings.ELEVENLABS_API_KEY),
        "Retell AI": bool(settings.RETELL_API_KEY),
        "Claude/Anthropic": bool(settings.ANTHROPIC_API_KEY),
        "OpenAI": bool(settings.OPENAI_API_KEY),
        "Twilio": bool(settings.TWILIO_ACCOUNT_SID),
        "DeepL": bool(settings.DEEPL_API_KEY),
        "Redis": bool(settings.REDIS_URL),
        "Database": bool(settings.DATABASE_URL)
    }
    
    for name, configured in configs.items():
        status = "✓" if configured else "✗"
        level = "info" if configured else "warning"
        getattr(logger, level)(f"  {status} {name}")


# === Application FastAPI ===

app = FastAPI(
    title="RIBIF Group 3 - Sourcing & Négociations",
    description="""
## Modules Intelligents de Sourcing et Négociation

### Module 4: Sourcing Intelligent
- Recherche multi-sources (Accio AI, Alibaba, base interne)
- Matching intelligent de fournisseurs
- Vérification et compliance (Keelvar)
- Matières sensibles (PU, isocyanates, SGP, UTG)
- Équipements Industrie 5.0

### Module 5: Négociation IA Multilingue
- Négociation vocale (ElevenLabs V3 + Retell AI)
- Négociation textuelle (Claude 3.5 Sonnet)
- Stratégies adaptées culturellement
- Support multilingue (FR, AR, EN, DE)

### Régions Supportées
- MENA: Algérie, Maroc, Tunisie
- Europe: France, Allemagne
- Compliance: ANDI/AAPI

### API Asynchrone
- Celery + Redis pour tâches longues
- Endpoints temps réel et différé
    """,
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)


# === Middleware ===

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# === Exception handlers ===

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Gestionnaire d'exceptions global"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if settings.DEBUG else "An error occurred",
            "timestamp": datetime.now().isoformat(),
            "path": str(request.url.path)
        }
    )


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """Gestionnaire pour ValueError"""
    return JSONResponse(
        status_code=400,
        content={
            "error": "Bad request",
            "detail": str(exc),
            "timestamp": datetime.now().isoformat()
        }
    )


# === Middleware de logging ===

@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log toutes les requêtes"""
    start_time = datetime.now()
    
    response = await call_next(request)
    
    duration_ms = (datetime.now() - start_time).total_seconds() * 1000
    
    logger.info(
        f"{request.method} {request.url.path} "
        f"- {response.status_code} - {duration_ms:.2f}ms"
    )
    
    return response


# === Inclusion des routers ===

# Routes principales
app.include_router(main_router)

# Routes Sourcing (Module 4)
app.include_router(sourcing_router)

# Routes Négociations (Module 5)
app.include_router(negotiations_router)

# Routes Compliance
app.include_router(compliance_router)


# === Routes additionnelles ===

@app.get("/api/v2/info")
async def api_info():
    """Informations API v2"""
    return {
        "api_version": "2.0",
        "app_version": settings.APP_VERSION,
        "modules": {
            "sourcing": {
                "version": "4.0",
                "providers": ["accio", "alibaba", "internal"],
                "features": ["polymer_search", "equipment_5.0", "vetting"]
            },
            "negotiations": {
                "version": "5.0",
                "modes": ["text", "voice", "email", "hybrid"],
                "ai_models": ["claude-3.5-sonnet", "gpt-4"],
                "voice": ["elevenlabs_v3", "retell"]
            },
            "compliance": {
                "version": "1.0",
                "integrations": ["keelvar"],
                "certifications": ["ANDI", "AAPI", "ISO"]
            }
        },
        "regions": settings.DEFAULT_REGIONS,
        "languages": ["fr-FR", "ar-DZ", "ar-MA", "en-GB", "de-DE"]
    }


@app.get("/api/v2/ready")
async def readiness_check():
    """Vérification de disponibilité"""
    from .providers.accio_client import AccioClient
    from .negotiations.voice_engine import VoiceEngine
    
    checks = {}
    all_ready = True
    
    # Vérifier les services
    try:
        accio = AccioClient()
        checks["accio"] = accio.is_configured
    except Exception:
        checks["accio"] = False
        all_ready = False
    
    try:
        voice = VoiceEngine()
        voice_health = await voice.health_check()
        checks["voice_services"] = voice_health.get("status") == "healthy"
        await voice.close()
    except Exception:
        checks["voice_services"] = False
        all_ready = False
    
    # Vérifier Redis
    checks["redis"] = bool(settings.REDIS_URL)
    
    return {
        "ready": all_ready or settings.ENVIRONMENT == "development",
        "checks": checks,
        "timestamp": datetime.now().isoformat()
    }


# === Point d'entrée ===

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "src.app:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
