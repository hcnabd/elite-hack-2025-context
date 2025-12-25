"""
===========================================
Modèle Supplier - Fournisseur
===========================================
"""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, EmailStr, HttpUrl


class SupplierCategory(str, Enum):
    """Catégories de fournisseurs"""
    MACHINERY = "machinery"
    RAW_MATERIALS = "raw_materials"
    POLYMERS = "polymers"
    GLASS = "glass"
    COMPONENTS = "components"
    ELECTRONICS = "electronics"
    PACKAGING = "packaging"
    CHEMICALS = "chemicals"
    SERVICES = "services"
    EQUIPMENT_5_0 = "equipment_5.0"  # Industrie 5.0


class SupplierStatus(str, Enum):
    """Statut du fournisseur"""
    PENDING = "pending"
    VERIFIED = "verified"
    APPROVED = "approved"
    REJECTED = "rejected"
    BLACKLISTED = "blacklisted"
    INACTIVE = "inactive"


class SupplierContact(BaseModel):
    """Contact fournisseur"""
    name: str
    role: str = "Commercial"
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    preferred_language: str = "fr-FR"
    whatsapp: Optional[str] = None


class SupplierCertification(BaseModel):
    """Certification fournisseur"""
    name: str  # ISO9001, REACH, UL, etc.
    issued_by: Optional[str] = None
    issued_date: Optional[datetime] = None
    expiry_date: Optional[datetime] = None
    certificate_number: Optional[str] = None
    verified: bool = False


class SupplierRating(BaseModel):
    """Notation fournisseur"""
    overall: float = Field(default=0.0, ge=0, le=5)
    quality: float = Field(default=0.0, ge=0, le=5)
    delivery: float = Field(default=0.0, ge=0, le=5)
    price: float = Field(default=0.0, ge=0, le=5)
    communication: float = Field(default=0.0, ge=0, le=5)
    compliance: float = Field(default=0.0, ge=0, le=5)
    total_reviews: int = 0


class SupplierCapacity(BaseModel):
    """Capacité de production/livraison"""
    min_order_quantity: Optional[int] = None
    max_order_quantity: Optional[int] = None
    lead_time_days: Optional[int] = None
    production_capacity: Optional[str] = None
    export_regions: List[str] = Field(default_factory=list)
    payment_terms: List[str] = Field(default_factory=list)


class SupplierCompliance(BaseModel):
    """Conformité fournisseur"""
    andi_verified: bool = False  # ANDI Algérie
    aapi_verified: bool = False  # AAPI Algérie
    rgpd_compliant: bool = False
    reach_compliant: bool = False
    authorized_materials: List[str] = Field(default_factory=list)
    audit_date: Optional[datetime] = None
    risk_score: float = Field(default=0.0, ge=0, le=100)


class SupplierFinancials(BaseModel):
    """Informations financières"""
    credit_score: Optional[float] = Field(default=None, ge=0, le=100)
    annual_revenue: Optional[float] = None
    currency: str = "EUR"
    payment_reliability: Optional[float] = None  # % paiements à temps


class Supplier(BaseModel):
    """Modèle principal Fournisseur"""
    
    # Identité
    id: Optional[str] = None
    name: str
    legal_name: Optional[str] = None
    tax_id: Optional[str] = None
    
    # Catégorie et statut
    category: SupplierCategory
    status: SupplierStatus = SupplierStatus.PENDING
    
    # Localisation
    country: str
    region: Optional[str] = None
    city: Optional[str] = None
    address: Optional[str] = None
    
    # Contact
    website: Optional[HttpUrl] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    contacts: List[SupplierContact] = Field(default_factory=list)
    
    # Produits et services
    products: List[str] = Field(default_factory=list)
    specializations: List[str] = Field(default_factory=list)
    
    # Certifications et conformité
    certifications: List[SupplierCertification] = Field(default_factory=list)
    compliance: SupplierCompliance = Field(default_factory=SupplierCompliance)
    
    # Capacité et pricing
    capacity: SupplierCapacity = Field(default_factory=SupplierCapacity)
    price_range: Optional[str] = None
    
    # Notation et financier
    rating: SupplierRating = Field(default_factory=SupplierRating)
    financials: SupplierFinancials = Field(default_factory=SupplierFinancials)
    
    # Métadonnées
    source: Optional[str] = None  # accio, keelvar, manual, etc.
    source_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "PolymerTech MENA",
                "category": "polymers",
                "country": "DZ",
                "city": "Alger",
                "products": ["PU", "résines", "isocyanates"],
                "certifications": [
                    {"name": "ISO9001", "verified": True},
                    {"name": "REACH", "verified": True}
                ],
                "rating": {"overall": 4.5}
            }
        }


class SupplierSearchResult(BaseModel):
    """Résultat de recherche fournisseur"""
    supplier: Supplier
    relevance_score: float = Field(ge=0, le=100)
    match_reasons: List[str] = Field(default_factory=list)
    price_competitiveness: Optional[float] = None
    distance_km: Optional[float] = None


class SupplierListResponse(BaseModel):
    """Réponse liste fournisseurs"""
    total: int
    page: int = 1
    page_size: int = 20
    suppliers: List[SupplierSearchResult]
    filters_applied: Dict[str, Any] = Field(default_factory=dict)
