"""
===========================================
Negotiation Tasks - Tâches Celery Négociation
===========================================
Tâches asynchrones pour les négociations vocales et textuelles
"""

from datetime import datetime
from typing import Dict, Any, Optional
from celery import shared_task
from celery.exceptions import SoftTimeLimitExceeded
from loguru import logger

from .celery_app import celery_app, async_context


@celery_app.task(
    bind=True,
    name="negotiations.initiate_voice_negotiation",
    max_retries=3,
    default_retry_delay=60,
    queue="voice"
)
def initiate_voice_negotiation(
    self,
    supplier_phone: str,
    context: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Tâche asynchrone pour négociation vocale
    Utilise ElevenLabs V3 + Retell AI + Twilio
    """
    task_id = self.request.id
    logger.info(f"[{task_id}] Starting voice negotiation to {supplier_phone}")
    
    try:
        # Import des dépendances (lazy loading)
        from ..negotiations.voice_engine import VoiceEngine
        from ..negotiations.pipeline import SmartNegotiationPipeline
        from ..models.negotiation import (
            NegotiationRequest,
            NegotiationMode,
            NegotiationTerms,
            NegotiationContext,
            NegotiationLanguage
        )
        
        # Construire le request
        request = NegotiationRequest(
            negotiation_id=f"voice_{task_id}",
            supplier_id=context.get("supplier_id", "unknown"),
            supplier_name=context.get("supplier_name", "Unknown Supplier"),
            supplier_phone=supplier_phone,
            product_name=context.get("product_name", "Unknown Product"),
            terms=NegotiationTerms(
                initial_price=context.get("initial_price", 100),
                target_price=context.get("target_price", 80),
                min_acceptable_price=context.get("min_price", 75),
                quantity=context.get("quantity", 1000)
            ),
            mode=NegotiationMode.VOICE,
            context=NegotiationContext(
                country=context.get("country", "FR"),
                language=NegotiationLanguage(context.get("language", "fr-FR"))
            ),
            max_rounds=context.get("max_rounds", 5)
        )
        
        # Exécuter la négociation
        async def run_negotiation():
            pipeline = SmartNegotiationPipeline()
            try:
                result = await pipeline.conduct_negotiation(request)
                return result.model_dump()
            finally:
                await pipeline.close()
        
        result = async_context.run(run_negotiation())
        
        logger.info(
            f"[{task_id}] Voice negotiation completed: "
            f"{result.get('status')} - {result.get('discount_percent')}% discount"
        )
        
        return {
            "task_id": task_id,
            "status": "completed",
            "result": result
        }
        
    except SoftTimeLimitExceeded:
        logger.warning(f"[{task_id}] Voice negotiation timeout")
        return {
            "task_id": task_id,
            "status": "timeout",
            "error": "Task exceeded time limit"
        }
        
    except Exception as e:
        logger.error(f"[{task_id}] Voice negotiation error: {e}")
        
        # Retry logic
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e)
        
        return {
            "task_id": task_id,
            "status": "failed",
            "error": str(e)
        }


@celery_app.task(
    bind=True,
    name="negotiations.conduct_text_negotiation",
    max_retries=3,
    default_retry_delay=30,
    queue="negotiations"
)
def conduct_text_negotiation(
    self,
    negotiation_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Tâche asynchrone pour négociation textuelle
    Utilise Claude 3.5 Sonnet pour la génération
    """
    task_id = self.request.id
    logger.info(f"[{task_id}] Starting text negotiation")
    
    try:
        from ..negotiations.pipeline import NegotiationExecutor
        
        async def run_negotiation():
            executor = NegotiationExecutor()
            try:
                return await executor.execute(negotiation_data)
            finally:
                await executor.close()
        
        result = async_context.run(run_negotiation())
        
        logger.info(
            f"[{task_id}] Text negotiation completed: "
            f"{result.get('status')}"
        )
        
        return {
            "task_id": task_id,
            "status": "completed",
            "result": result
        }
        
    except Exception as e:
        logger.error(f"[{task_id}] Text negotiation error: {e}")
        
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e)
        
        return {
            "task_id": task_id,
            "status": "failed",
            "error": str(e)
        }


@celery_app.task(
    bind=True,
    name="negotiations.send_rfq_batch",
    max_retries=2,
    queue="negotiations"
)
def send_rfq_batch(
    self,
    rfq_data: Dict[str, Any],
    supplier_ids: list
) -> Dict[str, Any]:
    """
    Envoie une RFQ à plusieurs fournisseurs
    """
    task_id = self.request.id
    logger.info(f"[{task_id}] Sending RFQ to {len(supplier_ids)} suppliers")
    
    results = {
        "task_id": task_id,
        "rfq_id": rfq_data.get("rfq_id"),
        "sent_count": 0,
        "failed_count": 0,
        "details": []
    }
    
    try:
        for supplier_id in supplier_ids:
            try:
                # Simulation d'envoi (en production: email/API)
                logger.info(f"[{task_id}] Sending RFQ to supplier {supplier_id}")
                
                results["sent_count"] += 1
                results["details"].append({
                    "supplier_id": supplier_id,
                    "status": "sent",
                    "sent_at": datetime.now().isoformat()
                })
                
            except Exception as e:
                logger.error(f"[{task_id}] Failed to send to {supplier_id}: {e}")
                results["failed_count"] += 1
                results["details"].append({
                    "supplier_id": supplier_id,
                    "status": "failed",
                    "error": str(e)
                })
        
        results["status"] = "completed"
        return results
        
    except Exception as e:
        logger.error(f"[{task_id}] RFQ batch error: {e}")
        results["status"] = "failed"
        results["error"] = str(e)
        return results


@celery_app.task(
    bind=True,
    name="negotiations.process_supplier_vetting",
    max_retries=3,
    default_retry_delay=120,
    queue="negotiations"
)
def process_supplier_vetting(
    self,
    supplier_id: str,
    supplier_name: str,
    material_type: Optional[str] = None,
    target_country: str = "DZ"
) -> Dict[str, Any]:
    """
    Tâche de vetting approfondi d'un fournisseur
    """
    task_id = self.request.id
    logger.info(f"[{task_id}] Starting vetting for {supplier_name}")
    
    try:
        from ..compliance.keelvar_integration import SupplierVettingSystem
        
        async def run_vetting():
            vetting_system = SupplierVettingSystem()
            try:
                report = await vetting_system.vet_supplier(
                    supplier_id=supplier_id,
                    supplier_name=supplier_name,
                    material_type=material_type,
                    target_country=target_country
                )
                return report.model_dump()
            finally:
                await vetting_system.close()
        
        result = async_context.run(run_vetting())
        
        logger.info(
            f"[{task_id}] Vetting completed: "
            f"score={result.get('overall_score')} "
            f"recommendation={result.get('recommendation')}"
        )
        
        return {
            "task_id": task_id,
            "status": "completed",
            "result": result
        }
        
    except Exception as e:
        logger.error(f"[{task_id}] Vetting error: {e}")
        
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e)
        
        return {
            "task_id": task_id,
            "status": "failed",
            "error": str(e)
        }


@celery_app.task(
    name="negotiations.generate_strategy",
    queue="negotiations"
)
def generate_negotiation_strategy(
    negotiation_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Génère une stratégie de négociation avec Claude
    """
    logger.info("Generating negotiation strategy")
    
    try:
        from ..negotiations.strategy_generator import StrategyGenerator
        from ..models.negotiation import NegotiationRequest
        
        async def run_generation():
            generator = StrategyGenerator()
            try:
                request = NegotiationRequest(**negotiation_data)
                script = await generator.generate_strategy(request)
                return script.model_dump()
            finally:
                await generator.close()
        
        result = async_context.run(run_generation())
        
        return {
            "status": "completed",
            "script": result
        }
        
    except Exception as e:
        logger.error(f"Strategy generation error: {e}")
        return {
            "status": "failed",
            "error": str(e)
        }
