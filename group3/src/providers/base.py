"""
===========================================
Base Provider - Classe abstraite
===========================================
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from loguru import logger

from ..models.supplier import Supplier, SupplierSearchResult
from ..models.sourcing import SourcingRequest, SourcingFilter


class ProviderError(Exception):
    """Erreur spécifique aux providers"""
    def __init__(self, message: str, provider: str, code: Optional[str] = None):
        self.message = message
        self.provider = provider
        self.code = code
        super().__init__(self.message)


class ProviderResponse(BaseModel):
    """Réponse standardisée d'un provider"""
    success: bool
    provider: str
    suppliers: List[SupplierSearchResult] = Field(default_factory=list)
    total_found: int = 0
    search_time_ms: float = 0.0
    error: Optional[str] = None
    error_code: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    searched_at: datetime = Field(default_factory=datetime.now)


class BaseProvider(ABC):
    """Classe de base pour tous les providers de sourcing"""
    
    PROVIDER_NAME: str = "base"
    
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key
        self.base_url = base_url
        self._session = None
        self._initialized = False
    
    @property
    def is_configured(self) -> bool:
        """Vérifie si le provider est configuré"""
        return self.api_key is not None
    
    @abstractmethod
    async def search_suppliers(
        self, 
        request: SourcingRequest
    ) -> ProviderResponse:
        """Recherche des fournisseurs"""
        pass
    
    @abstractmethod
    async def get_supplier_details(
        self, 
        supplier_id: str
    ) -> Optional[Supplier]:
        """Récupère les détails d'un fournisseur"""
        pass
    
    @abstractmethod
    async def verify_supplier(
        self, 
        supplier_id: str
    ) -> Dict[str, Any]:
        """Vérifie un fournisseur"""
        pass
    
    async def health_check(self) -> Dict[str, Any]:
        """Vérification de santé du provider"""
        return {
            "provider": self.PROVIDER_NAME,
            "configured": self.is_configured,
            "status": "ok" if self.is_configured else "not_configured"
        }
    
    def _log_search(self, request: SourcingRequest, results_count: int):
        """Log une recherche"""
        logger.info(
            f"[{self.PROVIDER_NAME}] Search: {request.product_name} "
            f"-> {results_count} suppliers found"
        )
    
    def _log_error(self, error: Exception, context: str = ""):
        """Log une erreur"""
        logger.error(
            f"[{self.PROVIDER_NAME}] Error in {context}: {str(error)}"
        )
    
    def _calculate_relevance_score(
        self, 
        supplier: Supplier, 
        request: SourcingRequest
    ) -> float:
        """Calcule le score de pertinence d'un fournisseur"""
        score = 50.0  # Score de base
        
        # Bonus pour correspondance produit
        product_lower = request.product_name.lower()
        for product in supplier.products:
            if product_lower in product.lower():
                score += 20
                break
        
        # Bonus rating
        if supplier.rating.overall > 0:
            score += supplier.rating.overall * 4  # Max +20
        
        # Bonus région
        if request.filters.regions:
            if supplier.country in request.filters.regions:
                score += 10
        
        # Bonus certifications
        if request.filters.required_certifications:
            supplier_certs = [c.name for c in supplier.certifications]
            matched = sum(
                1 for cert in request.filters.required_certifications 
                if cert in supplier_certs
            )
            score += matched * 5
        
        # Bonus conformité
        if request.filters.compliance_verified and supplier.compliance.andi_verified:
            score += 10
        
        return min(100.0, score)
    
    def _filter_suppliers(
        self, 
        suppliers: List[Supplier], 
        filters: SourcingFilter
    ) -> List[Supplier]:
        """Filtre les fournisseurs selon les critères"""
        filtered = []
        
        for supplier in suppliers:
            # Filtre région
            if filters.regions and supplier.country not in filters.regions:
                continue
            
            # Filtre exclusion
            if filters.exclude_regions and supplier.country in filters.exclude_regions:
                continue
            
            # Filtre rating
            if supplier.rating.overall < filters.min_rating:
                continue
            
            # Filtre certifications
            if filters.required_certifications:
                supplier_certs = [c.name for c in supplier.certifications]
                if not all(cert in supplier_certs for cert in filters.required_certifications):
                    continue
            
            # Filtre conformité
            if filters.compliance_verified and not supplier.compliance.andi_verified:
                continue
            
            filtered.append(supplier)
        
        return filtered
