"""
===========================================
Negotiation Pipeline - Pipeline de Négociation
===========================================
Orchestration complète des négociations
textuelles et vocales multilingues
"""

import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
from loguru import logger
from pydantic import BaseModel, Field

from ..config import settings
from ..models.negotiation import (
    NegotiationRequest,
    NegotiationResult,
    NegotiationMessage,
    NegotiationStatus,
    NegotiationMode,
    NegotiationTerms,
    NegotiationContext,
    VoiceCallDetails
)
from .voice_engine import VoiceEngine, VoiceEmotion, AudioResult
from .strategy_generator import (
    StrategyGenerator, 
    NegotiationScript,
    NegotiationPhase
)


class PipelineStage(str, Enum):
    """Étapes du pipeline"""
    INITIALIZATION = "initialization"
    STRATEGY_GENERATION = "strategy_generation"
    CONTACT_PREPARATION = "contact_preparation"
    NEGOTIATION_ACTIVE = "negotiation_active"
    CLOSING = "closing"
    COMPLETED = "completed"
    FAILED = "failed"


class PipelineStatus(BaseModel):
    """Statut du pipeline"""
    negotiation_id: str
    stage: PipelineStage
    progress_percent: float = Field(ge=0, le=100)
    current_action: str = ""
    messages_count: int = 0
    rounds_completed: int = 0
    current_price: Optional[float] = None
    started_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class SmartNegotiationPipeline:
    """
    Pipeline intelligent de négociation
    Gère le flux complet: préparation → exécution → clôture
    """
    
    def __init__(self):
        self.strategy_generator = StrategyGenerator()
        self.voice_engine = VoiceEngine()
        self._active_negotiations: Dict[str, PipelineStatus] = {}
    
    async def conduct_negotiation(
        self,
        request: NegotiationRequest
    ) -> NegotiationResult:
        """
        Conduit une négociation complète de bout en bout
        """
        negotiation_id = (
            request.negotiation_id or 
            f"neg_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        )
        request.negotiation_id = negotiation_id
        
        logger.info(
            f"Starting negotiation pipeline: {negotiation_id} "
            f"with {request.supplier_name}"
        )
        
        # Initialiser le statut
        status = PipelineStatus(
            negotiation_id=negotiation_id,
            stage=PipelineStage.INITIALIZATION,
            progress_percent=0,
            current_action="Initializing negotiation"
        )
        self._active_negotiations[negotiation_id] = status
        
        started_at = datetime.now()
        conversation: List[NegotiationMessage] = []
        
        try:
            # === PHASE 1: Génération de stratégie ===
            status.stage = PipelineStage.STRATEGY_GENERATION
            status.current_action = "Generating negotiation strategy"
            status.progress_percent = 10
            
            script = await self.strategy_generator.generate_strategy(request)
            
            # === PHASE 2: Préparation du contact ===
            status.stage = PipelineStage.CONTACT_PREPARATION
            status.current_action = "Preparing contact materials"
            status.progress_percent = 20
            
            # Préparer le message d'ouverture (avec audio si mode vocal)
            opening_audio = None
            if request.mode in [NegotiationMode.VOICE, NegotiationMode.HYBRID]:
                opening_audio = await self.voice_engine.synthesize_negotiation_speech(
                    text=script.opening_script,
                    language=request.context.language.value,
                    emotion=VoiceEmotion.PROFESSIONAL
                )
            
            # === PHASE 3: Exécution de la négociation ===
            status.stage = PipelineStage.NEGOTIATION_ACTIVE
            status.progress_percent = 30
            
            if request.mode == NegotiationMode.VOICE:
                # Négociation vocale
                result = await self._execute_voice_negotiation(
                    request, script, status, conversation
                )
            else:
                # Négociation textuelle
                result = await self._execute_text_negotiation(
                    request, script, status, conversation
                )
            
            # === PHASE 4: Clôture ===
            status.stage = PipelineStage.CLOSING
            status.progress_percent = 90
            status.current_action = "Finalizing negotiation"
            
            # Calculer les résultats
            final_price = result.get("final_price", request.terms.initial_price)
            discount = (
                (request.terms.initial_price - final_price) / 
                request.terms.initial_price
            ) * 100
            
            status.stage = PipelineStage.COMPLETED
            status.progress_percent = 100
            
            negotiation_result = NegotiationResult(
                negotiation_id=negotiation_id,
                rfq_id=request.rfq_id,
                supplier_id=request.supplier_id,
                supplier_name=request.supplier_name,
                product_name=request.product_name,
                initial_price=request.terms.initial_price,
                final_price=final_price,
                discount_percent=round(discount, 2),
                savings_amount=round(
                    (request.terms.initial_price - final_price) * request.terms.quantity, 
                    2
                ),
                final_quantity=request.terms.quantity,
                final_payment_terms=result.get("payment_terms"),
                additional_benefits=result.get("benefits", []),
                status=NegotiationStatus(result.get("status", "success")),
                rounds_completed=status.rounds_completed,
                conversation=conversation,
                transcript=result.get("transcript"),
                duration_minutes=round(
                    (datetime.now() - started_at).total_seconds() / 60, 
                    2
                ),
                voice_latency_avg_ms=result.get("avg_latency"),
                started_at=started_at,
                completed_at=datetime.now()
            )
            
            logger.info(
                f"Negotiation {negotiation_id} completed: "
                f"{negotiation_result.status.value} - "
                f"{negotiation_result.discount_percent}% discount"
            )
            
            return negotiation_result
            
        except Exception as e:
            logger.error(f"Negotiation pipeline error: {e}")
            status.stage = PipelineStage.FAILED
            
            return NegotiationResult(
                negotiation_id=negotiation_id,
                supplier_id=request.supplier_id,
                supplier_name=request.supplier_name,
                product_name=request.product_name,
                initial_price=request.terms.initial_price,
                final_price=request.terms.initial_price,
                discount_percent=0,
                savings_amount=0,
                final_quantity=request.terms.quantity,
                status=NegotiationStatus.FAILED,
                rounds_completed=status.rounds_completed,
                conversation=conversation,
                started_at=started_at,
                completed_at=datetime.now(),
                notes=[f"Error: {str(e)}"]
            )
        
        finally:
            # Cleanup
            if negotiation_id in self._active_negotiations:
                del self._active_negotiations[negotiation_id]
    
    async def _execute_text_negotiation(
        self,
        request: NegotiationRequest,
        script: NegotiationScript,
        status: PipelineStatus,
        conversation: List[NegotiationMessage]
    ) -> Dict[str, Any]:
        """Exécute une négociation textuelle"""
        
        current_price = request.terms.initial_price
        final_status = "pending"
        
        # Message d'ouverture
        opening_msg = NegotiationMessage(
            role="buyer",
            content=script.opening_script,
            language=request.context.language.value,
            price_mentioned=request.terms.target_price,
            is_offer=True
        )
        conversation.append(opening_msg)
        status.messages_count += 1
        
        # Simulation des rounds de négociation
        for round_num in range(request.max_rounds):
            status.rounds_completed = round_num + 1
            status.current_action = f"Negotiation round {round_num + 1}"
            status.progress_percent = 30 + (round_num / request.max_rounds) * 50
            
            # Simuler réponse fournisseur
            supplier_response = await self._simulate_supplier_response(
                request, conversation, current_price, round_num
            )
            
            supplier_msg = NegotiationMessage(
                role="supplier",
                content=supplier_response["message"],
                language=request.context.language.value,
                price_mentioned=supplier_response.get("price"),
                is_counter_offer=supplier_response.get("is_counter", False)
            )
            conversation.append(supplier_msg)
            status.messages_count += 1
            
            # Vérifier si deal accepté
            if supplier_response.get("accepted"):
                final_status = "success"
                current_price = supplier_response.get("price", current_price)
                break
            
            # Générer réponse acheteur
            buyer_response = await self._generate_buyer_response(
                request, script, conversation, round_num
            )
            
            buyer_msg = NegotiationMessage(
                role="buyer",
                content=buyer_response["message"],
                language=request.context.language.value,
                price_mentioned=buyer_response.get("price"),
                is_offer=True
            )
            conversation.append(buyer_msg)
            status.messages_count += 1
            
            if buyer_response.get("price"):
                current_price = buyer_response["price"]
                status.current_price = current_price
            
            # Petit délai pour simulation réaliste
            await asyncio.sleep(0.1)
        
        if final_status == "pending":
            final_status = "failed"
        
        return {
            "status": final_status,
            "final_price": current_price,
            "benefits": [],
            "payment_terms": "Net 30"
        }
    
    async def _execute_voice_negotiation(
        self,
        request: NegotiationRequest,
        script: NegotiationScript,
        status: PipelineStatus,
        conversation: List[NegotiationMessage]
    ) -> Dict[str, Any]:
        """Exécute une négociation vocale"""
        
        if not request.supplier_phone:
            logger.warning("No phone number for voice negotiation, falling back to text")
            return await self._execute_text_negotiation(
                request, script, status, conversation
            )
        
        status.current_action = "Initiating voice call"
        
        # Initier l'appel vocal
        call_result = await self.voice_engine.initiate_voice_negotiation(
            phone_number=request.supplier_phone,
            negotiation_script=script.opening_script,
            language=request.context.language.value,
            context={
                "negotiation_id": request.negotiation_id,
                "product": request.product_name,
                "target_price": request.terms.target_price
            }
        )
        
        call_id = call_result.get("call_id")
        
        # En production: attendre et monitorer l'appel
        # Ici: simulation
        await asyncio.sleep(1)
        
        # Récupérer la transcription
        transcript = await self.voice_engine.get_negotiation_transcript(call_id)
        
        # Ajouter à la conversation
        voice_msg = NegotiationMessage(
            role="system",
            content=f"Voice negotiation transcript:\n{transcript.text}",
            is_voice=True,
            duration_seconds=transcript.duration_seconds
        )
        conversation.append(voice_msg)
        
        # Simulation du résultat
        return {
            "status": "success",
            "final_price": request.terms.target_price * 1.05,
            "transcript": transcript.text,
            "avg_latency": 250,  # ms
            "benefits": ["Free shipping", "Extended warranty"],
            "payment_terms": "Net 45"
        }
    
    async def _simulate_supplier_response(
        self,
        request: NegotiationRequest,
        conversation: List[NegotiationMessage],
        current_offer: float,
        round_num: int
    ) -> Dict[str, Any]:
        """Simule la réponse du fournisseur"""
        
        import re
        
        # Récupérer le dernier prix mentionné par l'acheteur
        last_buyer_msg = ""
        for msg in reversed(conversation):
            if msg.role == "buyer":
                last_buyer_msg = msg.content
                break
        
        prices = re.findall(r'(\d+(?:[.,]\d+)?)\s*€', last_buyer_msg)
        buyer_offer = float(prices[-1].replace(',', '.')) if prices else current_offer
        
        # Calculer le prix minimum acceptable pour le fournisseur
        cost = request.terms.initial_price * 0.7
        min_acceptable = cost * 1.15
        
        # Logique de réponse basée sur le round
        acceptance_threshold = min_acceptable * (1 - round_num * 0.02)
        
        if buyer_offer >= acceptance_threshold:
            # Accepter avec petite remise finale
            final_price = buyer_offer * 0.99
            return {
                "message": f"Nous acceptons votre proposition. Prix final: {final_price:.2f}€/unité. "
                          f"Nous vous envoyons le contrat.",
                "price": final_price,
                "accepted": True,
                "is_counter": False
            }
        
        elif buyer_offer >= min_acceptable * 0.9:
            # Contre-proposition proche
            counter = (buyer_offer + request.terms.initial_price) / 2
            return {
                "message": f"Nous comprenons votre position. Notre meilleure offre: "
                          f"{counter:.2f}€/unité, avec garantie étendue incluse.",
                "price": counter,
                "accepted": False,
                "is_counter": True
            }
        
        else:
            # Refus avec contre-proposition
            discount_rate = 0.05 + (round_num * 0.02)
            counter = request.terms.initial_price * (1 - discount_rate)
            return {
                "message": f"Ce prix ne couvre pas nos coûts. Le mieux que nous puissions faire: "
                          f"{counter:.2f}€/unité, livraison incluse.",
                "price": counter,
                "accepted": False,
                "is_counter": True
            }
    
    async def _generate_buyer_response(
        self,
        request: NegotiationRequest,
        script: NegotiationScript,
        conversation: List[NegotiationMessage],
        round_num: int
    ) -> Dict[str, Any]:
        """Génère la réponse de l'acheteur"""
        
        # Utiliser la stratégie de concession
        if round_num < len(script.concession_strategy):
            concession = script.concession_strategy[round_num]
            price = concession.get("price", request.terms.target_price)
            condition = concession.get("condition", "")
            
            return {
                "message": f"Nous apprécions votre flexibilité. Nous pourrions accepter "
                          f"{price:.2f}€/unité {f'si vous incluez: {condition}' if condition else ''}.",
                "price": price
            }
        
        # Fallback: proposer le prix cible
        return {
            "message": f"Notre offre finale est de {request.terms.target_price:.2f}€/unité. "
                      f"C'est le maximum que nous pouvons offrir pour ce volume.",
            "price": request.terms.target_price
        }
    
    def get_status(self, negotiation_id: str) -> Optional[PipelineStatus]:
        """Récupère le statut d'une négociation en cours"""
        return self._active_negotiations.get(negotiation_id)
    
    def list_active_negotiations(self) -> List[PipelineStatus]:
        """Liste les négociations actives"""
        return list(self._active_negotiations.values())
    
    async def cancel_negotiation(self, negotiation_id: str) -> bool:
        """Annule une négociation en cours"""
        if negotiation_id in self._active_negotiations:
            status = self._active_negotiations[negotiation_id]
            status.stage = PipelineStage.FAILED
            status.current_action = "Cancelled by user"
            logger.info(f"Negotiation {negotiation_id} cancelled")
            return True
        return False
    
    async def close(self):
        """Ferme les connexions"""
        await self.strategy_generator.close()
        await self.voice_engine.close()


class NegotiationExecutor:
    """
    Exécuteur de négociations pour tâches asynchrones
    Utilisé par Celery pour les négociations en arrière-plan
    """
    
    def __init__(self):
        self.pipeline = SmartNegotiationPipeline()
    
    async def execute(
        self,
        request_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Exécute une négociation à partir de données brutes
        (pour appel depuis Celery)
        """
        # Reconstruire le request
        request = NegotiationRequest(**request_data)
        
        # Exécuter
        result = await self.pipeline.conduct_negotiation(request)
        
        # Retourner en dict pour sérialisation
        return result.model_dump()
    
    async def close(self):
        await self.pipeline.close()
