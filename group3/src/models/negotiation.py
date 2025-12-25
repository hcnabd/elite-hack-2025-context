"""
===========================================
Modèle Negotiation - Négociation IA
===========================================
"""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field


class NegotiationMode(str, Enum):
    """Mode de négociation"""
    TEXT = "text"
    EMAIL = "email"
    VOICE = "voice"
    HYBRID = "hybrid"  # Texte + Voice


class NegotiationStatus(str, Enum):
    """Statut de la négociation"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    AWAITING_RESPONSE = "awaiting_response"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"
    STALLED = "stalled"


class NegotiationStrategy(str, Enum):
    """Stratégie de négociation"""
    WIN_WIN = "win-win"
    AGGRESSIVE = "aggressive"
    COLLABORATIVE = "collaborative"
    COMPETITIVE = "competitive"
    COMPROMISE = "compromise"


class NegotiationLanguage(str, Enum):
    """Langues supportées pour négociation"""
    FR_FR = "fr-FR"
    AR_DZ = "ar-DZ"
    AR_MA = "ar-MA"
    AR_TN = "ar-TN"
    EN_GB = "en-GB"
    DE_DE = "de-DE"
    IT_IT = "it-IT"
    ES_ES = "es-ES"


class NegotiationMessage(BaseModel):
    """Message dans une négociation"""
    message_id: Optional[str] = None
    role: str  # "buyer", "supplier", "system"
    content: str
    language: str = "fr-FR"
    
    # Prix et offres
    price_mentioned: Optional[float] = None
    is_offer: bool = False
    is_counter_offer: bool = False
    is_acceptance: bool = False
    is_rejection: bool = False
    
    # Vocal
    is_voice: bool = False
    audio_url: Optional[str] = None
    duration_seconds: Optional[float] = None
    
    # Métadonnées
    timestamp: datetime = Field(default_factory=datetime.now)
    sentiment: Optional[str] = None  # positive, neutral, negative
    confidence_score: Optional[float] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class NegotiationTerms(BaseModel):
    """Termes de négociation"""
    # Prix
    initial_price: float
    target_price: float
    min_acceptable_price: float
    max_acceptable_price: Optional[float] = None
    
    # Quantité
    quantity: int
    unit: str = "pièces"
    
    # Conditions
    payment_terms: Optional[str] = None
    delivery_terms: Optional[str] = None
    warranty_months: Optional[int] = None
    
    # Leviers de négociation
    volume_commitment: Optional[str] = None
    long_term_contract: bool = False
    exclusivity_offer: bool = False


class NegotiationContext(BaseModel):
    """Contexte culturel et stratégique"""
    country: str
    language: NegotiationLanguage = NegotiationLanguage.FR_FR
    cultural_notes: List[str] = Field(default_factory=list)
    previous_relationship: bool = False
    urgency_level: str = "normal"  # low, normal, high, critical
    competitor_offers: List[Dict[str, Any]] = Field(default_factory=list)


class NegotiationRequest(BaseModel):
    """Requête de négociation"""
    
    # Identification
    negotiation_id: Optional[str] = None
    rfq_id: Optional[str] = None
    
    # Fournisseur
    supplier_id: str
    supplier_name: str
    supplier_phone: Optional[str] = None
    supplier_email: Optional[str] = None
    
    # Produit
    product_name: str
    product_category: Optional[str] = None
    
    # Termes
    terms: NegotiationTerms
    
    # Mode et stratégie
    mode: NegotiationMode = NegotiationMode.TEXT
    strategy: NegotiationStrategy = NegotiationStrategy.WIN_WIN
    
    # Contexte
    context: NegotiationContext
    
    # Configuration
    max_rounds: int = Field(default=5, ge=1, le=20)
    timeout_minutes: int = Field(default=60, ge=5)
    auto_accept_threshold: Optional[float] = None  # % du target
    
    # Métadonnées
    created_by: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    priority: str = "normal"
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        json_schema_extra = {
            "example": {
                "supplier_name": "PolymerTech MENA",
                "product_name": "Polyuréthane industriel",
                "terms": {
                    "initial_price": 150.0,
                    "target_price": 120.0,
                    "min_acceptable_price": 110.0,
                    "quantity": 1000
                },
                "mode": "voice",
                "strategy": "win-win",
                "context": {
                    "country": "DZ",
                    "language": "ar-DZ"
                }
            }
        }


class NegotiationResult(BaseModel):
    """Résultat de négociation"""
    
    # Identification
    negotiation_id: str
    rfq_id: Optional[str] = None
    
    # Parties
    supplier_id: str
    supplier_name: str
    product_name: str
    
    # Résultat financier
    initial_price: float
    final_price: float
    discount_percent: float
    savings_amount: float
    
    # Termes finaux
    final_quantity: int
    final_payment_terms: Optional[str] = None
    final_delivery_date: Optional[datetime] = None
    additional_benefits: List[str] = Field(default_factory=list)
    
    # Statut
    status: NegotiationStatus
    rounds_completed: int
    
    # Conversation
    conversation: List[NegotiationMessage] = Field(default_factory=list)
    transcript: Optional[str] = None  # Pour vocal
    
    # Métriques
    duration_minutes: float = 0.0
    voice_latency_avg_ms: Optional[float] = None
    
    # Timing
    started_at: datetime
    completed_at: datetime = Field(default_factory=datetime.now)
    
    # Notes
    notes: List[str] = Field(default_factory=list)
    follow_up_actions: List[str] = Field(default_factory=list)
    
    class Config:
        json_schema_extra = {
            "example": {
                "negotiation_id": "NEG-2025-001",
                "supplier_name": "PolymerTech MENA",
                "product_name": "Polyuréthane industriel",
                "initial_price": 150.0,
                "final_price": 118.0,
                "discount_percent": 21.3,
                "status": "success",
                "rounds_completed": 4
            }
        }


class NegotiationAnalytics(BaseModel):
    """Analytiques de négociation"""
    total_negotiations: int = 0
    success_rate: float = 0.0
    average_discount_percent: float = 0.0
    total_savings: float = 0.0
    average_rounds: float = 0.0
    average_duration_minutes: float = 0.0
    by_mode: Dict[str, int] = Field(default_factory=dict)
    by_strategy: Dict[str, int] = Field(default_factory=dict)
    by_region: Dict[str, int] = Field(default_factory=dict)
    top_suppliers: List[Dict[str, Any]] = Field(default_factory=list)


class VoiceCallDetails(BaseModel):
    """Détails d'un appel vocal"""
    call_sid: Optional[str] = None
    negotiation_id: str
    phone_number: str
    
    # Statut
    status: str = "pending"  # pending, ringing, in_progress, completed, failed
    direction: str = "outbound"
    
    # Timing
    initiated_at: datetime = Field(default_factory=datetime.now)
    answered_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    duration_seconds: float = 0.0
    
    # Qualité
    latency_ms: Optional[float] = None
    audio_quality: Optional[str] = None
    
    # Transcription
    transcript: Optional[str] = None
    language_detected: Optional[str] = None
    
    # Enregistrement
    recording_url: Optional[str] = None
    recording_consent: bool = False
