"""
===========================================
Modèle Sourcing - Recherche fournisseurs
===========================================
"""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field

from .supplier import Supplier, SupplierCategory, SupplierSearchResult


class MaterialType(str, Enum):
    """Types de matières"""
    POLYMER = "polymer"
    POLYURETHANE = "polyurethane"
    ISOCYANATE = "isocyanate"
    RESIN = "resin"
    GLASS_SGP = "glass_sgp"
    GLASS_UTG = "glass_utg"
    METAL = "metal"
    COMPOSITE = "composite"
    CHEMICAL = "chemical"
    ELECTRONIC = "electronic"
    OTHER = "other"


class SourcingPriority(str, Enum):
    """Priorité de sourcing"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SourcingSource(str, Enum):
    """Sources de données"""
    ACCIO = "accio"
    KEELVAR = "keelvar"
    ALIBABA = "alibaba"
    EUROPAGES = "europages"
    KOMPASS = "kompass"
    INTERNAL = "internal"
    MANUAL = "manual"


class SourcingFilter(BaseModel):
    """Filtres de recherche sourcing"""
    
    # Géographie
    regions: List[str] = Field(
        default=["DZ", "MA", "TN", "FR"],
        description="Codes pays cibles"
    )
    exclude_regions: List[str] = Field(default_factory=list)
    max_distance_km: Optional[int] = None
    
    # Certifications
    required_certifications: List[str] = Field(
        default_factory=list,
        description="Certifications requises (ISO9001, REACH, UL, etc.)"
    )
    
    # Capacité
    min_order_quantity: Optional[int] = None
    max_lead_time_days: Optional[int] = None
    
    # Rating
    min_rating: float = Field(default=3.0, ge=0, le=5)
    
    # Conformité
    compliance_verified: bool = False
    andi_approved: bool = False
    
    # Prix
    max_price: Optional[float] = None
    currency: str = "EUR"


class SourcingRequest(BaseModel):
    """Requête de sourcing"""
    
    # Identification
    request_id: Optional[str] = None
    
    # Produit recherché
    product_name: str
    product_description: Optional[str] = None
    category: SupplierCategory
    material_type: Optional[MaterialType] = None
    
    # Quantité
    quantity: int = Field(gt=0)
    unit: str = "pièces"
    
    # Spécifications techniques
    specifications: Dict[str, Any] = Field(default_factory=dict)
    
    # Budget
    target_price: Optional[float] = None
    max_price: Optional[float] = None
    currency: str = "EUR"
    
    # Filtres
    filters: SourcingFilter = Field(default_factory=SourcingFilter)
    
    # Sources
    sources: List[SourcingSource] = Field(
        default=[SourcingSource.ACCIO, SourcingSource.INTERNAL]
    )
    
    # Résultats
    max_suppliers: int = Field(default=20, ge=1, le=100)
    
    # Options
    priority: SourcingPriority = SourcingPriority.MEDIUM
    include_alternatives: bool = True  # Produits alternatifs
    auto_rfq: bool = False  # Générer RFQ automatiquement
    
    # Conformité matières sensibles
    requires_authorization: bool = False
    authorization_ministry: Optional[str] = None
    
    # Métadonnées
    requested_by: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    deadline: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        json_schema_extra = {
            "example": {
                "product_name": "Polyuréthane haute densité",
                "category": "polymers",
                "material_type": "polyurethane",
                "quantity": 5000,
                "unit": "kg",
                "target_price": 8.50,
                "filters": {
                    "regions": ["DZ", "FR", "DE"],
                    "required_certifications": ["ISO9001", "REACH"],
                    "min_rating": 4.0
                },
                "requires_authorization": True
            }
        }


class SourcingResult(BaseModel):
    """Résultat de sourcing"""
    
    # Identification
    request_id: str
    
    # Requête originale
    product_name: str
    category: str
    quantity: int
    
    # Résultats
    suppliers: List[SupplierSearchResult] = Field(default_factory=list)
    total_found: int = 0
    
    # Alternatives suggérées
    alternatives: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Sources consultées
    sources_checked: List[str] = Field(default_factory=list)
    sources_success: Dict[str, bool] = Field(default_factory=dict)
    
    # Analyse
    best_match_id: Optional[str] = None
    average_price: Optional[float] = None
    price_range: Optional[Dict[str, float]] = None
    
    # Conformité
    authorization_status: Optional[str] = None
    compliant_suppliers_count: int = 0
    
    # Timing
    searched_at: datetime = Field(default_factory=datetime.now)
    search_duration_ms: float = 0.0
    
    # Recommandations
    recommendations: List[str] = Field(default_factory=list)
    
    # Métadonnées
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        json_schema_extra = {
            "example": {
                "request_id": "SRC-2025-001",
                "product_name": "Polyuréthane haute densité",
                "total_found": 15,
                "best_match_id": "SUP-456",
                "average_price": 8.25,
                "compliant_suppliers_count": 8
            }
        }


class SourcingAnalytics(BaseModel):
    """Analytiques de sourcing"""
    total_requests: int = 0
    average_suppliers_found: float = 0.0
    average_search_time_ms: float = 0.0
    success_rate: float = 0.0
    by_category: Dict[str, int] = Field(default_factory=dict)
    by_region: Dict[str, int] = Field(default_factory=dict)
    by_source: Dict[str, int] = Field(default_factory=dict)
    top_products: List[Dict[str, Any]] = Field(default_factory=list)
    compliance_stats: Dict[str, Any] = Field(default_factory=dict)


class MaterialAuthorization(BaseModel):
    """Autorisation pour matière réglementée"""
    material_type: MaterialType
    material_name: str
    
    # Demande
    requested_by: str
    requested_at: datetime = Field(default_factory=datetime.now)
    quantity: int
    purpose: str
    
    # Autorisation
    ministry: str
    authorization_number: Optional[str] = None
    status: str = "pending"  # pending, approved, rejected
    approved_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    
    # Documents
    required_documents: List[str] = Field(default_factory=list)
    submitted_documents: List[str] = Field(default_factory=list)
    
    # Notes
    notes: List[str] = Field(default_factory=list)
