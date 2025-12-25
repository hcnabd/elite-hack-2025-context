"""
===========================================
Alibaba/Global Sources Client
===========================================
Provider secondaire pour recherche internationale
"""

import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any
from loguru import logger

from ..config import settings
from ..models.supplier import (
    Supplier, 
    SupplierSearchResult,
    SupplierCategory,
    SupplierStatus,
    SupplierCertification,
    SupplierRating
)
from ..models.sourcing import SourcingRequest
from .base import BaseProvider, ProviderResponse


class AlibabaClient(BaseProvider):
    """
    Client pour Alibaba/Made-in-China
    Utilisé comme source complémentaire pour le sourcing international
    """
    
    PROVIDER_NAME = "alibaba"
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = "https://api.alibaba.com/v2"
    ):
        super().__init__(api_key=api_key, base_url=base_url)
    
    async def search_suppliers(
        self, 
        request: SourcingRequest
    ) -> ProviderResponse:
        """
        Recherche sur Alibaba
        Note: En production, utiliserait l'API officielle ou scraping
        """
        start_time = datetime.now()
        
        # Mode simulation
        await asyncio.sleep(0.3)
        
        # Fournisseurs mock Asie pour diversité
        mock_suppliers = self._get_mock_suppliers(request)
        
        results = []
        for supplier in mock_suppliers:
            score = self._calculate_relevance_score(supplier, request)
            results.append(SupplierSearchResult(
                supplier=supplier,
                relevance_score=score,
                match_reasons=["International supplier", "Competitive pricing"]
            ))
        
        results.sort(key=lambda x: x.relevance_score, reverse=True)
        results = results[:request.max_suppliers]
        
        search_time = (datetime.now() - start_time).total_seconds() * 1000
        
        self._log_search(request, len(results))
        
        return ProviderResponse(
            success=True,
            provider=self.PROVIDER_NAME,
            suppliers=results,
            total_found=len(results),
            search_time_ms=search_time,
            metadata={"mode": "simulation", "market": "asia"}
        )
    
    async def get_supplier_details(
        self, 
        supplier_id: str
    ) -> Optional[Supplier]:
        """Récupère les détails d'un fournisseur Alibaba"""
        # Simulation
        return None
    
    async def verify_supplier(
        self, 
        supplier_id: str
    ) -> Dict[str, Any]:
        """Vérifie un fournisseur Alibaba"""
        return {
            "verified": False,
            "reason": "Alibaba verification not implemented",
            "gold_supplier": True,
            "trade_assurance": True
        }
    
    def _get_mock_suppliers(self, request: SourcingRequest) -> List[Supplier]:
        """Génère des fournisseurs mock asiatiques"""
        
        mock_data = [
            {
                "name": "Shenzhen Polymer Co., Ltd",
                "country": "CN",
                "city": "Shenzhen",
                "category": SupplierCategory.POLYMERS,
                "products": ["PU foam", "polyurethane", "TPU"],
                "rating": 4.4,
                "certifications": ["ISO9001", "SGS"]
            },
            {
                "name": "Guangzhou Chemical Materials",
                "country": "CN",
                "city": "Guangzhou",
                "category": SupplierCategory.CHEMICALS,
                "products": ["resins", "adhesives", "coatings"],
                "rating": 4.2,
                "certifications": ["ISO9001"]
            },
            {
                "name": "Ningbo Industrial Glass",
                "country": "CN",
                "city": "Ningbo",
                "category": SupplierCategory.GLASS,
                "products": ["tempered glass", "laminated glass", "SGP"],
                "rating": 4.3,
                "certifications": ["ISO9001", "CE"]
            },
            {
                "name": "Taiwan Precision Machinery",
                "country": "TW",
                "city": "Taipei",
                "category": SupplierCategory.MACHINERY,
                "products": ["injection molding", "CNC machines"],
                "rating": 4.7,
                "certifications": ["ISO9001", "CE", "TÜV"]
            },
        ]
        
        suppliers = []
        for i, data in enumerate(mock_data):
            supplier = Supplier(
                id=f"ali_{i+1:04d}",
                name=data["name"],
                category=data["category"],
                country=data["country"],
                city=data["city"],
                products=data["products"],
                certifications=[
                    SupplierCertification(name=cert, verified=True)
                    for cert in data["certifications"]
                ],
                rating=SupplierRating(overall=data["rating"]),
                source="alibaba"
            )
            suppliers.append(supplier)
        
        return suppliers
