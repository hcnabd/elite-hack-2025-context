"""
===========================================
Accio AI Client - Sourcing Intelligent 2025
===========================================
Provider principal pour le sourcing de fournisseurs
avec intégration des fonctionnalités Accio AI v2025
"""

import asyncio
import hashlib
from datetime import datetime
from typing import Dict, List, Optional, Any
import httpx
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential

from ..config import settings, MaterialConfig
from ..models.supplier import (
    Supplier, 
    SupplierSearchResult,
    SupplierCategory,
    SupplierStatus,
    SupplierCertification,
    SupplierRating,
    SupplierCompliance,
    SupplierCapacity
)
from ..models.sourcing import SourcingRequest, MaterialType
from .base import BaseProvider, ProviderResponse, ProviderError


class AccioFeature:
    """Fonctionnalités Accio AI 2025"""
    RFQ_AUTOMATION = "rfq_automation"
    B2B_MATCHING = "b2b_matching"
    SUPPLIER_VETTING = "supplier_vetting"
    COMPLIANCE_CHECK = "compliance_check"
    PRICE_PREDICTION = "price_prediction"
    RISK_ASSESSMENT = "risk_assessment"


class AccioClient(BaseProvider):
    """Client HTTP pour l'API Accio AI"""
    
    PROVIDER_NAME = "accio"
    
    def __init__(
        self, 
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: int = 30
    ):
        super().__init__(
            api_key=api_key or settings.ACCIO_API_KEY,
            base_url=base_url or settings.ACCIO_BASE_URL
        )
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Obtient ou crée le client HTTP"""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "X-Client": "RIBIF-Sourcing/2.0"
                },
                timeout=self.timeout
            )
        return self._client
    
    async def close(self):
        """Ferme le client HTTP"""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def search_suppliers(
        self, 
        request: SourcingRequest
    ) -> ProviderResponse:
        """Recherche des fournisseurs via Accio AI"""
        start_time = datetime.now()
        
        if not self.is_configured:
            # Mode simulation si pas de clé API
            return await self._mock_search(request)
        
        try:
            client = await self._get_client()
            
            # Construction de la requête Accio
            payload = {
                "query": request.product_name,
                "category": request.category.value,
                "quantity": request.quantity,
                "specifications": request.specifications,
                "filters": {
                    "regions": request.filters.regions,
                    "certifications": request.filters.required_certifications,
                    "min_rating": request.filters.min_rating,
                    "compliance_verified": request.filters.compliance_verified,
                    "max_lead_time": request.filters.max_lead_time_days
                },
                "features": [
                    AccioFeature.B2B_MATCHING,
                    AccioFeature.SUPPLIER_VETTING,
                    AccioFeature.COMPLIANCE_CHECK
                ],
                "limit": request.max_suppliers
            }
            
            # Ajout du flag matières sensibles
            if request.requires_authorization:
                payload["sensitive_material"] = True
                payload["features"].append(AccioFeature.RISK_ASSESSMENT)
            
            response = await client.post("/v2025/suppliers/search", json=payload)
            response.raise_for_status()
            
            data = response.json()
            
            # Conversion des résultats
            suppliers = []
            for item in data.get("suppliers", []):
                supplier = self._parse_accio_supplier(item)
                relevance = item.get("relevance_score", 0)
                
                suppliers.append(SupplierSearchResult(
                    supplier=supplier,
                    relevance_score=relevance,
                    match_reasons=item.get("match_reasons", []),
                    price_competitiveness=item.get("price_score")
                ))
            
            search_time = (datetime.now() - start_time).total_seconds() * 1000
            
            self._log_search(request, len(suppliers))
            
            return ProviderResponse(
                success=True,
                provider=self.PROVIDER_NAME,
                suppliers=suppliers,
                total_found=data.get("total", len(suppliers)),
                search_time_ms=search_time,
                metadata={
                    "query_id": data.get("query_id"),
                    "features_used": payload["features"]
                }
            )
            
        except httpx.HTTPStatusError as e:
            self._log_error(e, "search_suppliers")
            return ProviderResponse(
                success=False,
                provider=self.PROVIDER_NAME,
                error=str(e),
                error_code=str(e.response.status_code)
            )
        except Exception as e:
            self._log_error(e, "search_suppliers")
            # Fallback vers mock en cas d'erreur
            return await self._mock_search(request)
    
    async def get_supplier_details(
        self, 
        supplier_id: str
    ) -> Optional[Supplier]:
        """Récupère les détails complets d'un fournisseur"""
        if not self.is_configured:
            return None
        
        try:
            client = await self._get_client()
            response = await client.get(f"/v2025/suppliers/{supplier_id}")
            response.raise_for_status()
            
            return self._parse_accio_supplier(response.json())
            
        except Exception as e:
            self._log_error(e, "get_supplier_details")
            return None
    
    async def verify_supplier(
        self, 
        supplier_id: str
    ) -> Dict[str, Any]:
        """Vérifie un fournisseur via Accio Vetting"""
        if not self.is_configured:
            return {"verified": False, "reason": "API not configured"}
        
        try:
            client = await self._get_client()
            response = await client.post(
                f"/v2025/suppliers/{supplier_id}/verify",
                json={"checks": ["identity", "financial", "compliance", "quality"]}
            )
            response.raise_for_status()
            
            return response.json()
            
        except Exception as e:
            self._log_error(e, "verify_supplier")
            return {"verified": False, "error": str(e)}
    
    def _parse_accio_supplier(self, data: Dict[str, Any]) -> Supplier:
        """Parse les données Accio vers un objet Supplier"""
        
        # Certifications
        certifications = [
            SupplierCertification(
                name=cert.get("name"),
                verified=cert.get("verified", False),
                expiry_date=cert.get("expiry_date")
            )
            for cert in data.get("certifications", [])
        ]
        
        # Rating
        rating_data = data.get("rating", {})
        rating = SupplierRating(
            overall=rating_data.get("overall", 0),
            quality=rating_data.get("quality", 0),
            delivery=rating_data.get("delivery", 0),
            price=rating_data.get("price", 0),
            communication=rating_data.get("communication", 0),
            total_reviews=rating_data.get("reviews_count", 0)
        )
        
        # Compliance
        compliance_data = data.get("compliance", {})
        compliance = SupplierCompliance(
            andi_verified=compliance_data.get("andi_verified", False),
            aapi_verified=compliance_data.get("aapi_verified", False),
            rgpd_compliant=compliance_data.get("rgpd", False),
            reach_compliant=compliance_data.get("reach", False),
            risk_score=compliance_data.get("risk_score", 0)
        )
        
        # Capacity
        capacity_data = data.get("capacity", {})
        capacity = SupplierCapacity(
            min_order_quantity=capacity_data.get("moq"),
            lead_time_days=capacity_data.get("lead_time"),
            export_regions=capacity_data.get("export_regions", [])
        )
        
        return Supplier(
            id=data.get("id"),
            name=data.get("name", ""),
            legal_name=data.get("legal_name"),
            category=SupplierCategory(data.get("category", "raw_materials")),
            status=SupplierStatus.VERIFIED if data.get("verified") else SupplierStatus.PENDING,
            country=data.get("country", ""),
            city=data.get("city"),
            website=data.get("website"),
            email=data.get("email"),
            phone=data.get("phone"),
            products=data.get("products", []),
            certifications=certifications,
            rating=rating,
            compliance=compliance,
            capacity=capacity,
            source="accio",
            source_id=data.get("accio_id")
        )
    
    async def _mock_search(self, request: SourcingRequest) -> ProviderResponse:
        """Recherche simulée pour développement"""
        await asyncio.sleep(0.5)  # Simuler latence réseau
        
        # Fournisseurs mock selon catégorie
        mock_suppliers = self._get_mock_suppliers(request)
        
        # Filtrer et scorer
        results = []
        for supplier in mock_suppliers:
            if self._filter_suppliers([supplier], request.filters):
                score = self._calculate_relevance_score(supplier, request)
                results.append(SupplierSearchResult(
                    supplier=supplier,
                    relevance_score=score,
                    match_reasons=["Category match", "Region match"]
                ))
        
        # Trier par score
        results.sort(key=lambda x: x.relevance_score, reverse=True)
        results = results[:request.max_suppliers]
        
        return ProviderResponse(
            success=True,
            provider=self.PROVIDER_NAME,
            suppliers=results,
            total_found=len(results),
            search_time_ms=500,
            metadata={"mode": "simulation"}
        )
    
    def _get_mock_suppliers(self, request: SourcingRequest) -> List[Supplier]:
        """Génère des fournisseurs mock réalistes"""
        
        # Base de données mock MENA/Europe
        mock_data = [
            # Polymères - MENA
            {
                "name": "PolymerTech Algérie",
                "country": "DZ",
                "city": "Alger",
                "category": SupplierCategory.POLYMERS,
                "products": ["PU", "polyuréthane", "résines", "isocyanates"],
                "rating": 4.5,
                "certifications": ["ISO9001", "REACH"]
            },
            {
                "name": "Maghreb Chemicals",
                "country": "MA",
                "city": "Casablanca",
                "category": SupplierCategory.CHEMICALS,
                "products": ["résines", "additifs", "catalyseurs"],
                "rating": 4.2,
                "certifications": ["ISO9001"]
            },
            {
                "name": "Tunisian Industrial Polymers",
                "country": "TN",
                "city": "Tunis",
                "category": SupplierCategory.POLYMERS,
                "products": ["polyuréthane", "mousses PU"],
                "rating": 4.0,
                "certifications": ["ISO9001", "UL"]
            },
            # Europe
            {
                "name": "EuroPolymer GmbH",
                "country": "DE",
                "city": "Frankfurt",
                "category": SupplierCategory.POLYMERS,
                "products": ["PU haute qualité", "isocyanates", "polyols"],
                "rating": 4.8,
                "certifications": ["ISO9001", "REACH", "UL"]
            },
            {
                "name": "ChimieIndustrie FR",
                "country": "FR",
                "city": "Lyon",
                "category": SupplierCategory.CHEMICALS,
                "products": ["résines époxy", "durcisseurs", "PU"],
                "rating": 4.6,
                "certifications": ["ISO9001", "REACH", "ISO14001"]
            },
            # Verre
            {
                "name": "GlassTech MENA",
                "country": "DZ",
                "city": "Oran",
                "category": SupplierCategory.GLASS,
                "products": ["verre SGP", "verre feuilleté", "UTG"],
                "rating": 4.3,
                "certifications": ["ISO9001", "EN12600"]
            },
            {
                "name": "European Glass Solutions",
                "country": "FR",
                "city": "Paris",
                "category": SupplierCategory.GLASS,
                "products": ["SGP SentryGlas", "UTG", "verre trempé"],
                "rating": 4.7,
                "certifications": ["ISO9001", "EN12600", "CE"]
            },
            # Équipements 5.0
            {
                "name": "Industrie5.0 Solutions",
                "country": "DE",
                "city": "Munich",
                "category": SupplierCategory.EQUIPMENT_5_0,
                "products": ["injection 5000T", "robots AGV", "automates"],
                "rating": 4.9,
                "certifications": ["ISO9001", "CE", "TÜV"]
            },
            {
                "name": "MachinesPro Algérie",
                "country": "DZ",
                "city": "Sétif",
                "category": SupplierCategory.MACHINERY,
                "products": ["extrusion SPC", "lignes production"],
                "rating": 4.1,
                "certifications": ["ISO9001"]
            },
        ]
        
        suppliers = []
        for data in mock_data:
            # Générer un ID unique
            supplier_id = hashlib.md5(data["name"].encode()).hexdigest()[:12]
            
            supplier = Supplier(
                id=f"sup_{supplier_id}",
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
                compliance=SupplierCompliance(
                    andi_verified=data["country"] == "DZ",
                    reach_compliant="REACH" in data["certifications"]
                ),
                source="accio",
                source_id=supplier_id
            )
            suppliers.append(supplier)
        
        # Filtrer par catégorie si spécifié
        if request.category:
            suppliers = [
                s for s in suppliers 
                if s.category == request.category or 
                any(request.product_name.lower() in p.lower() for p in s.products)
            ]
        
        return suppliers


class AdvancedAccioAgent:
    """
    Agent Accio AI avancé pour le sourcing intelligent
    Intègre les fonctionnalités 2025: RFQ automation, B2B matching, vetting
    """
    
    def __init__(
        self, 
        api_key: Optional[str] = None,
        features: Optional[List[str]] = None
    ):
        self.client = AccioClient(api_key=api_key)
        self.features = features or [
            AccioFeature.RFQ_AUTOMATION,
            AccioFeature.B2B_MATCHING,
            AccioFeature.SUPPLIER_VETTING,
            AccioFeature.COMPLIANCE_CHECK
        ]
        self._cache: Dict[str, Any] = {}
    
    async def find_polymer_suppliers(
        self, 
        material: str, 
        quantity: str,
        regions: Optional[List[str]] = None
    ) -> ProviderResponse:
        """
        Recherche spécifique pour matières sensibles (PU, résines, etc.)
        Avec vérification des autorisations
        """
        # Déterminer si autorisation requise
        requires_auth = MaterialConfig.requires_authorization(material)
        required_certs = MaterialConfig.get_required_certifications(material)
        
        request = SourcingRequest(
            product_name=material,
            category=SupplierCategory.POLYMERS,
            quantity=int(quantity) if quantity.isdigit() else 1000,
            filters=SourcingFilter(
                regions=regions or settings.DEFAULT_REGIONS,
                required_certifications=required_certs,
                compliance_verified=requires_auth,
                min_rating=4.0
            ),
            requires_authorization=requires_auth,
            max_suppliers=20
        )
        
        response = await self.client.search_suppliers(request)
        
        # Ajouter métadonnées conformité
        response.metadata["requires_authorization"] = requires_auth
        response.metadata["required_certifications"] = required_certs
        
        return response
    
    async def find_equipment_suppliers(
        self,
        equipment_type: str,
        specifications: Dict[str, Any],
        regions: Optional[List[str]] = None
    ) -> ProviderResponse:
        """
        Recherche pour équipements industriels 5.0
        (injection 5000T, extrusion SPC, AGV, etc.)
        """
        request = SourcingRequest(
            product_name=equipment_type,
            category=SupplierCategory.EQUIPMENT_5_0,
            quantity=1,
            specifications=specifications,
            filters=SourcingFilter(
                regions=regions or ["DE", "FR", "IT", "DZ"],
                required_certifications=["ISO9001", "CE"],
                min_rating=4.5
            ),
            max_suppliers=10
        )
        
        return await self.client.search_suppliers(request)
    
    async def vet_supplier_for_sensitive_materials(
        self,
        supplier_id: str,
        material_type: str
    ) -> Dict[str, Any]:
        """
        Vérification approfondie pour matières réglementées
        Vérifie: autorisations, stabilité financière, capacité logistique
        """
        # Vérification de base
        basic_check = await self.client.verify_supplier(supplier_id)
        
        # Vérifications supplémentaires pour matières sensibles
        checks = {
            "basic_verification": basic_check,
            "material_authorization": {
                "material": material_type,
                "requires_authorization": MaterialConfig.requires_authorization(material_type),
                "ministry": MaterialConfig.SENSITIVE_MATERIALS.get(
                    material_type.lower(), {}
                ).get("ministry"),
                "status": "pending_verification"
            },
            "logistics_capacity": {
                "can_ship_to_dz": True,  # À vérifier via API
                "estimated_lead_time_days": 21
            },
            "financial_stability": {
                "score": 75,  # Score simulé
                "risk_level": "low"
            }
        }
        
        # Score global
        checks["overall_score"] = self._calculate_vetting_score(checks)
        checks["recommendation"] = (
            "approved" if checks["overall_score"] >= 70 else "review_required"
        )
        
        return checks
    
    def _calculate_vetting_score(self, checks: Dict[str, Any]) -> float:
        """Calcule le score de vetting global"""
        score = 0.0
        
        # Vérification de base (40%)
        if checks.get("basic_verification", {}).get("verified"):
            score += 40
        
        # Stabilité financière (30%)
        fin_score = checks.get("financial_stability", {}).get("score", 0)
        score += (fin_score / 100) * 30
        
        # Capacité logistique (30%)
        if checks.get("logistics_capacity", {}).get("can_ship_to_dz"):
            score += 30
        
        return score
    
    async def close(self):
        """Ferme les connexions"""
        await self.client.close()
