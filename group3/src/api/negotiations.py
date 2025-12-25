"""
===========================================
Negotiations API Router - Endpoints Négociation
===========================================
"""

from datetime import datetime
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, BackgroundTasks, Query
from loguru import logger

from ..config import settings
from ..models.negotiation import (
    NegotiationRequest,
    NegotiationResult,
    NegotiationMode,
    NegotiationStatus,
    NegotiationStrategy,
    NegotiationTerms,
    NegotiationContext,
    NegotiationLanguage,
    NegotiationMessage,
    NegotiationAnalytics
)
from ..negotiations.pipeline import SmartNegotiationPipeline
from ..negotiations.strategy_generator import StrategyGenerator, NegotiationScript
from ..negotiations.voice_engine import VoiceEngine, VoiceEmotion
from ..tasks.negotiation_tasks import (
    initiate_voice_negotiation,
    conduct_text_negotiation,
    process_supplier_vetting
)

router = APIRouter(prefix="/negotiations", tags=["Negotiations"])


# === Négociations ===

@router.post("/start", response_model=NegotiationResult)
async def start_negotiation(request: NegotiationRequest) -> NegotiationResult:
    """
    Lance une négociation automatique (synchrone)
    Supporte les modes: text, email, voice, hybrid
    """
    logger.info(
        f"Starting negotiation with {request.supplier_name} "
        f"for {request.product_name}"
    )
    
    try:
        pipeline = SmartNegotiationPipeline()
        result = await pipeline.conduct_negotiation(request)
        await pipeline.close()
        
        return result
        
    except Exception as e:
        logger.error(f"Negotiation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/start/async")
async def start_negotiation_async(
    request: NegotiationRequest,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """
    Lance une négociation en arrière-plan
    Retourne immédiatement un task_id
    """
    if request.mode == NegotiationMode.VOICE:
        if not request.supplier_phone:
            raise HTTPException(
                status_code=400,
                detail="Phone number required for voice negotiation"
            )
        
        task = initiate_voice_negotiation.delay(
            supplier_phone=request.supplier_phone,
            context={
                "supplier_id": request.supplier_id,
                "supplier_name": request.supplier_name,
                "product_name": request.product_name,
                "initial_price": request.terms.initial_price,
                "target_price": request.terms.target_price,
                "min_price": request.terms.min_acceptable_price,
                "quantity": request.terms.quantity,
                "country": request.context.country,
                "language": request.context.language.value,
                "max_rounds": request.max_rounds
            }
        )
    else:
        task = conduct_text_negotiation.delay(request.model_dump())
    
    return {
        "status": "accepted",
        "task_id": task.id,
        "mode": request.mode.value,
        "message": f"Negotiation ({request.mode.value}) started in background",
        "check_status_url": f"/negotiations/task/{task.id}"
    }


@router.get("/task/{task_id}")
async def get_negotiation_task_status(task_id: str) -> Dict[str, Any]:
    """Récupère le statut d'une tâche de négociation"""
    from ..tasks.celery_app import get_task_info
    return get_task_info(task_id)


@router.delete("/task/{task_id}")
async def cancel_negotiation_task(task_id: str) -> Dict[str, Any]:
    """Annule une tâche de négociation en cours"""
    from ..tasks.celery_app import revoke_task
    
    success = revoke_task(task_id, terminate=True)
    
    return {
        "task_id": task_id,
        "cancelled": success,
        "message": "Task cancelled" if success else "Failed to cancel task"
    }


# === Génération de stratégie ===

@router.post("/strategy/generate", response_model=NegotiationScript)
async def generate_strategy(request: NegotiationRequest) -> NegotiationScript:
    """
    Génère une stratégie de négociation
    Utilise Claude 3.5 Sonnet avec adaptation culturelle
    """
    logger.info(f"Generating strategy for {request.supplier_name}")
    
    try:
        generator = StrategyGenerator()
        script = await generator.generate_strategy(request)
        await generator.close()
        
        return script
        
    except Exception as e:
        logger.error(f"Strategy generation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/strategy/response")
async def generate_response(
    negotiation_context: Dict[str, Any],
    last_message: str,
    phase: str = "bargaining"
) -> Dict[str, Any]:
    """
    Génère une réponse contextuelle pour une négociation en cours
    """
    from ..negotiations.strategy_generator import NegotiationPhase
    
    try:
        generator = StrategyGenerator()
        
        response = await generator.generate_response(
            negotiation_context=negotiation_context,
            last_message=last_message,
            phase=NegotiationPhase(phase)
        )
        
        await generator.close()
        
        return {
            "response": response,
            "phase": phase,
            "generated_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Response generation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === Négociation vocale ===

@router.post("/voice/call")
async def initiate_voice_call(
    phone_number: str,
    script: str,
    language: str = "fr-FR",
    emotion: str = "professional"
) -> Dict[str, Any]:
    """
    Initie un appel vocal pour négociation
    """
    logger.info(f"Initiating voice call to {phone_number}")
    
    try:
        voice = VoiceEngine()
        
        result = await voice.initiate_voice_negotiation(
            phone_number=phone_number,
            negotiation_script=script,
            language=language,
            context={"emotion": emotion}
        )
        
        await voice.close()
        
        return result
        
    except Exception as e:
        logger.error(f"Voice call error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/voice/synthesize")
async def synthesize_speech(
    text: str,
    language: str = "fr-FR",
    emotion: str = "professional"
) -> Dict[str, Any]:
    """
    Synthétise du texte en parole pour négociation
    Retourne les métadonnées audio (pas le fichier)
    """
    try:
        voice = VoiceEngine()
        
        audio = await voice.synthesize_negotiation_speech(
            text=text,
            language=language,
            emotion=VoiceEmotion(emotion)
        )
        
        await voice.close()
        
        return {
            "duration_seconds": audio.duration_seconds,
            "format": audio.format,
            "sample_rate": audio.sample_rate,
            "latency_ms": audio.latency_ms,
            "generated_at": audio.generated_at.isoformat()
        }
        
    except Exception as e:
        logger.error(f"Speech synthesis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/voice/transcript/{call_id}")
async def get_call_transcript(call_id: str) -> Dict[str, Any]:
    """Récupère la transcription d'un appel vocal"""
    
    try:
        voice = VoiceEngine()
        transcript = await voice.get_negotiation_transcript(call_id)
        await voice.close()
        
        return {
            "call_id": call_id,
            "text": transcript.text,
            "language": transcript.language,
            "confidence": transcript.confidence,
            "duration_seconds": transcript.duration_seconds
        }
        
    except Exception as e:
        logger.error(f"Transcript retrieval error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === Pipeline actif ===

@router.get("/active")
async def list_active_negotiations() -> Dict[str, Any]:
    """Liste les négociations en cours"""
    
    pipeline = SmartNegotiationPipeline()
    active = pipeline.list_active_negotiations()
    
    return {
        "count": len(active),
        "negotiations": [n.model_dump() for n in active]
    }


@router.get("/active/{negotiation_id}")
async def get_negotiation_status(negotiation_id: str) -> Dict[str, Any]:
    """Récupère le statut d'une négociation active"""
    
    pipeline = SmartNegotiationPipeline()
    status = pipeline.get_status(negotiation_id)
    
    if not status:
        raise HTTPException(status_code=404, detail="Negotiation not found")
    
    return status.model_dump()


@router.delete("/active/{negotiation_id}")
async def cancel_active_negotiation(negotiation_id: str) -> Dict[str, Any]:
    """Annule une négociation en cours"""
    
    pipeline = SmartNegotiationPipeline()
    success = await pipeline.cancel_negotiation(negotiation_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Negotiation not found")
    
    return {
        "negotiation_id": negotiation_id,
        "status": "cancelled"
    }


# === Configuration et métadonnées ===

@router.get("/modes")
async def list_negotiation_modes() -> Dict[str, Any]:
    """Liste les modes de négociation disponibles"""
    return {
        "modes": [m.value for m in NegotiationMode],
        "descriptions": {
            "text": "Négociation textuelle via chat/messages",
            "email": "Négociation par emails automatisés",
            "voice": "Négociation vocale avec IA (ElevenLabs + Retell)",
            "hybrid": "Combinaison texte et vocal"
        }
    }


@router.get("/strategies")
async def list_strategies() -> Dict[str, Any]:
    """Liste les stratégies de négociation"""
    return {
        "strategies": [s.value for s in NegotiationStrategy],
        "descriptions": {
            "win-win": "Recherche d'un accord mutuellement bénéfique",
            "aggressive": "Tactiques agressives pour meilleur prix",
            "collaborative": "Approche collaborative et partenariale",
            "competitive": "Mise en concurrence des fournisseurs",
            "compromise": "Recherche du compromis rapide"
        },
        "recommended": "win-win"
    }


@router.get("/languages")
async def list_languages() -> Dict[str, Any]:
    """Liste les langues supportées"""
    return {
        "languages": [l.value for l in NegotiationLanguage],
        "regions": {
            "fr-FR": "France",
            "ar-DZ": "Algérie (Arabe)",
            "ar-MA": "Maroc (Arabe)",
            "ar-TN": "Tunisie (Arabe)",
            "en-GB": "Anglais UK",
            "de-DE": "Allemand",
            "it-IT": "Italien",
            "es-ES": "Espagnol"
        }
    }


@router.get("/voice/status")
async def get_voice_service_status() -> Dict[str, Any]:
    """Vérifie le statut des services vocaux"""
    
    voice = VoiceEngine()
    status = await voice.health_check()
    await voice.close()
    
    return status


# === Analytiques ===

@router.get("/analytics", response_model=NegotiationAnalytics)
async def get_analytics() -> NegotiationAnalytics:
    """Récupère les analytiques de négociation"""
    
    # En production: récupérer depuis la base de données
    return NegotiationAnalytics(
        total_negotiations=150,
        success_rate=0.78,
        average_discount_percent=18.5,
        total_savings=125000.0,
        average_rounds=3.2,
        average_duration_minutes=45,
        by_mode={
            "text": 100,
            "voice": 35,
            "email": 15
        },
        by_strategy={
            "win-win": 120,
            "collaborative": 20,
            "competitive": 10
        },
        by_region={
            "DZ": 60,
            "FR": 40,
            "MA": 25,
            "DE": 15,
            "TN": 10
        }
    )
