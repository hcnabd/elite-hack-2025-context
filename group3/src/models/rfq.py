"""
===========================================
Modèle RFQ - Request for Quotation
===========================================
"""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, EmailStr


class RFQStatus(str, Enum):
    """Statut de la RFQ"""
    DRAFT = "draft"
    SENT = "sent"
    PENDING_RESPONSE = "pending_response"
    QUOTES_RECEIVED = "quotes_received"
    UNDER_REVIEW = "under_review"
    NEGOTIATING = "negotiating"
    AWARDED = "awarded"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class RFQPriority(str, Enum):
    """Priorité de la RFQ"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class RFQItem(BaseModel):
    """Article dans une RFQ"""
    item_id: Optional[str] = None
    name: str
    description: Optional[str] = None
    quantity: int = Field(gt=0)
    unit: str = "pièces"
    specifications: Dict[str, Any] = Field(default_factory=dict)
    target_price: Optional[float] = None
    max_price: Optional[float] = None
    required_certifications: List[str] = Field(default_factory=list)
    delivery_date: Optional[datetime] = None


class RFQDelivery(BaseModel):
    """Informations de livraison RFQ"""
    destination_country: str
    destination_city: Optional[str] = None
    destination_address: Optional[str] = None
    incoterm: str = "DAP"  # DDP, CIF, FOB, etc.
    required_by: Optional[datetime] = None
    partial_delivery_allowed: bool = False


class RFQPaymentTerms(BaseModel):
    """Conditions de paiement"""
    payment_method: str = "virement"
    payment_days: int = 30
    advance_percentage: Optional[float] = None
    currency: str = "EUR"
    lc_required: bool = False  # Letter of Credit


class RFQRequest(BaseModel):
    """Demande de devis (RFQ)"""
    
    # Identification
    rfq_id: Optional[str] = None
    reference: Optional[str] = None
    
    # Détails
    title: str
    description: Optional[str] = None
    items: List[RFQItem]
    
    # Catégorisation
    category: str = "general"
    is_sensitive_material: bool = False  # Matières réglementées
    
    # Fournisseurs cibles
    target_suppliers: List[str] = Field(default_factory=list)  # IDs fournisseurs
    target_regions: List[str] = Field(default_factory=list)
    min_supplier_rating: float = Field(default=3.0, ge=0, le=5)
    
    # Livraison et paiement
    delivery: RFQDelivery
    payment_terms: RFQPaymentTerms = Field(default_factory=RFQPaymentTerms)
    
    # Timing
    priority: RFQPriority = RFQPriority.MEDIUM
    deadline: Optional[datetime] = None
    validity_days: int = 30
    
    # Options
    negotiation_enabled: bool = True
    auto_award: bool = False  # Attribution automatique au moins-disant
    
    # Métadonnées
    created_by: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RFQQuote(BaseModel):
    """Devis reçu d'un fournisseur"""
    
    quote_id: Optional[str] = None
    rfq_id: str
    supplier_id: str
    supplier_name: str
    
    # Prix
    items_pricing: List[Dict[str, Any]] = Field(default_factory=list)
    subtotal: float
    taxes: float = 0.0
    shipping_cost: float = 0.0
    total: float
    currency: str = "EUR"
    
    # Conditions
    validity_date: Optional[datetime] = None
    lead_time_days: int
    payment_terms: str
    incoterm: str = "DAP"
    
    # Qualité
    certifications_provided: List[str] = Field(default_factory=list)
    warranty_months: int = 12
    
    # Statut
    is_compliant: bool = True
    compliance_notes: Optional[str] = None
    score: float = Field(default=0.0, ge=0, le=100)
    
    # Timing
    received_at: datetime = Field(default_factory=datetime.now)
    
    class Config:
        json_schema_extra = {
            "example": {
                "rfq_id": "RFQ-2025-001",
                "supplier_id": "SUP-123",
                "supplier_name": "PolymerTech MENA",
                "total": 50000.0,
                "lead_time_days": 21,
                "score": 85.5
            }
        }


class RFQResponse(BaseModel):
    """Réponse complète RFQ avec devis"""
    
    rfq: RFQRequest
    status: RFQStatus = RFQStatus.DRAFT
    
    # Devis reçus
    quotes: List[RFQQuote] = Field(default_factory=list)
    quotes_count: int = 0
    
    # Analyse
    best_quote_id: Optional[str] = None
    savings_potential: Optional[float] = None
    average_price: Optional[float] = None
    
    # Timeline
    sent_at: Optional[datetime] = None
    deadline: Optional[datetime] = None
    awarded_at: Optional[datetime] = None
    awarded_to: Optional[str] = None
    
    # Notes
    notes: List[str] = Field(default_factory=list)
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "quotes_received",
                "quotes_count": 5,
                "best_quote_id": "QUOTE-123",
                "savings_potential": 15.5
            }
        }


class RFQAnalytics(BaseModel):
    """Analytiques RFQ"""
    total_rfqs: int = 0
    pending_rfqs: int = 0
    average_response_time_hours: float = 0.0
    average_quotes_per_rfq: float = 0.0
    average_savings_percent: float = 0.0
    top_suppliers: List[Dict[str, Any]] = Field(default_factory=list)
    by_category: Dict[str, int] = Field(default_factory=dict)
    by_region: Dict[str, int] = Field(default_factory=dict)
