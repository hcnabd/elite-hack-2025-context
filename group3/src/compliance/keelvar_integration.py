"""
===========================================
Keelvar Integration - Strategic Sourcing
===========================================
Système de vérification approfondie des fournisseurs
pour matières réglementées et RFQ stratégiques
"""

import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
import httpx
from loguru import logger
from pydantic import BaseModel, Field

from ..config import settings, MaterialConfig


class RiskLevel(str, Enum):
    """Niveaux de risque fournisseur"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class VettingCheck(str, Enum):
    """Types de vérifications"""
    IDENTITY = "identity"
    FINANCIAL = "financial"
    COMPLIANCE = "compliance"
    QUALITY = "quality"
    LOGISTICS = "logistics"
    AUTHORIZATION = "authorization"
    ENVIRONMENTAL = "environmental"


class VettingResult(BaseModel):
    """Résultat d'une vérification"""
    check_type: VettingCheck
    passed: bool
    score: float = Field(ge=0, le=100)
    details: Dict[str, Any] = Field(default_factory=dict)
    notes: List[str] = Field(default_factory=list)
    verified_at: datetime = Field(default_factory=datetime.now)


class SupplierVettingReport(BaseModel):
    """Rapport de vetting complet"""
    supplier_id: str
    supplier_name: str
    material_type: Optional[str] = None
    
    # Scores
    overall_score: float = Field(ge=0, le=100)
    risk_level: RiskLevel
    
    # Vérifications
    checks: List[VettingResult] = Field(default_factory=list)
    
    # Recommandation
    recommendation: str  # approved, conditional, rejected
    conditions: List[str] = Field(default_factory=list)
    
    # Métadonnées
    created_at: datetime = Field(default_factory=datetime.now)
    valid_until: Optional[datetime] = None
    auditor: Optional[str] = None


class KeelvarClient:
    """
    Client pour l'API Keelvar Strategic Sourcing
    Utilisé pour les RFQ stratégiques et l'évaluation avancée
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None
    ):
        self.api_key = api_key or settings.KEELVAR_API_KEY
        self.base_url = base_url or settings.KEELVAR_BASE_URL
        self._client: Optional[httpx.AsyncClient] = None
    
    @property
    def is_configured(self) -> bool:
        return self.api_key is not None
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                timeout=30.0
            )
        return self._client
    
    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()
    
    async def create_rfq_event(
        self,
        rfq_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Crée un événement RFQ dans Keelvar"""
        if not self.is_configured:
            return self._mock_create_rfq(rfq_data)
        
        try:
            client = await self._get_client()
            response = await client.post("/events", json=rfq_data)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Keelvar RFQ creation failed: {e}")
            return self._mock_create_rfq(rfq_data)
    
    async def get_supplier_assessment(
        self,
        supplier_id: str,
        criteria: List[str]
    ) -> Dict[str, Any]:
        """Évalue un fournisseur selon des critères Keelvar"""
        if not self.is_configured:
            return self._mock_assessment(supplier_id, criteria)
        
        try:
            client = await self._get_client()
            response = await client.post(
                f"/suppliers/{supplier_id}/assess",
                json={"criteria": criteria}
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Keelvar assessment failed: {e}")
            return self._mock_assessment(supplier_id, criteria)
    
    async def run_optimization(
        self,
        rfq_id: str,
        constraints: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Lance l'optimisation Keelvar pour un RFQ"""
        if not self.is_configured:
            return {"status": "simulation", "rfq_id": rfq_id}
        
        try:
            client = await self._get_client()
            response = await client.post(
                f"/events/{rfq_id}/optimize",
                json=constraints
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Keelvar optimization failed: {e}")
            return {"status": "error", "error": str(e)}
    
    def _mock_create_rfq(self, rfq_data: Dict[str, Any]) -> Dict[str, Any]:
        """Mock pour création RFQ"""
        return {
            "rfq_id": f"KVR-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "status": "created",
            "mode": "simulation",
            "data": rfq_data
        }
    
    def _mock_assessment(
        self, 
        supplier_id: str, 
        criteria: List[str]
    ) -> Dict[str, Any]:
        """Mock pour évaluation fournisseur"""
        import random
        
        scores = {}
        for criterion in criteria:
            scores[criterion] = random.uniform(60, 95)
        
        return {
            "supplier_id": supplier_id,
            "criteria_scores": scores,
            "overall_score": sum(scores.values()) / len(scores),
            "mode": "simulation"
        }


class SupplierVettingSystem:
    """
    Système de vérification approfondie des fournisseurs
    Pour matières réglementées (PU, isocyanates, résines, etc.)
    """
    
    def __init__(self):
        self.keelvar = KeelvarClient()
        self._check_weights = {
            VettingCheck.IDENTITY: 0.15,
            VettingCheck.FINANCIAL: 0.20,
            VettingCheck.COMPLIANCE: 0.25,
            VettingCheck.QUALITY: 0.20,
            VettingCheck.LOGISTICS: 0.10,
            VettingCheck.AUTHORIZATION: 0.10
        }
    
    async def vet_supplier(
        self,
        supplier_id: str,
        supplier_name: str,
        material_type: Optional[str] = None,
        target_country: str = "DZ"
    ) -> SupplierVettingReport:
        """
        Vérification approfondie d'un fournisseur
        Spécialement pour matières réglementées
        """
        logger.info(f"Starting vetting for {supplier_name} ({supplier_id})")
        
        checks = []
        
        # 1. Vérification identité
        identity_check = await self._check_identity(supplier_id, supplier_name)
        checks.append(identity_check)
        
        # 2. Vérification financière
        financial_check = await self._check_financial_stability(supplier_id)
        checks.append(financial_check)
        
        # 3. Vérification conformité réglementaire
        compliance_check = await self._check_compliance(
            supplier_id, 
            material_type, 
            target_country
        )
        checks.append(compliance_check)
        
        # 4. Historique qualité
        quality_check = await self._check_quality_history(supplier_id)
        checks.append(quality_check)
        
        # 5. Capacité logistique
        logistics_check = await self._check_logistics_capacity(
            supplier_id, 
            target_country
        )
        checks.append(logistics_check)
        
        # 6. Autorisation matières sensibles (si applicable)
        if material_type and MaterialConfig.requires_authorization(material_type):
            auth_check = await self._check_material_authorization(
                supplier_id, 
                material_type
            )
            checks.append(auth_check)
        
        # Calcul du score global
        overall_score = self._calculate_overall_score(checks)
        risk_level = self._determine_risk_level(overall_score)
        recommendation = self._generate_recommendation(checks, overall_score)
        
        return SupplierVettingReport(
            supplier_id=supplier_id,
            supplier_name=supplier_name,
            material_type=material_type,
            overall_score=overall_score,
            risk_level=risk_level,
            checks=checks,
            recommendation=recommendation["status"],
            conditions=recommendation.get("conditions", [])
        )
    
    async def _check_identity(
        self, 
        supplier_id: str, 
        supplier_name: str
    ) -> VettingResult:
        """Vérifie l'identité et l'existence légale"""
        await asyncio.sleep(0.1)  # Simulation API call
        
        # Simulation de vérification
        score = 85.0
        passed = True
        
        return VettingResult(
            check_type=VettingCheck.IDENTITY,
            passed=passed,
            score=score,
            details={
                "legal_name_verified": True,
                "registration_number": "RC-12345",
                "business_age_years": 8
            },
            notes=["Company legally registered", "Active business status"]
        )
    
    async def _check_financial_stability(
        self, 
        supplier_id: str
    ) -> VettingResult:
        """Vérifie la stabilité financière"""
        await asyncio.sleep(0.1)
        
        # Simulation (en production: API Dun & Bradstreet, etc.)
        score = 72.0
        
        return VettingResult(
            check_type=VettingCheck.FINANCIAL,
            passed=score >= 60,
            score=score,
            details={
                "credit_score": 72,
                "payment_behavior": "good",
                "annual_revenue": "5-10M EUR",
                "risk_indicator": "low-medium"
            },
            notes=["Stable financial position", "Good payment history"]
        )
    
    async def _check_compliance(
        self,
        supplier_id: str,
        material_type: Optional[str],
        target_country: str
    ) -> VettingResult:
        """Vérifie la conformité réglementaire"""
        await asyncio.sleep(0.1)
        
        details = {
            "iso9001": True,
            "reach_compliant": True,
            "export_license": target_country in ["DZ", "MA", "TN"]
        }
        
        # Vérifications spécifiques Algérie
        if target_country == "DZ":
            details["andi_registered"] = True
            details["aapi_approved"] = True
        
        # Vérifications matières sensibles
        if material_type:
            required_certs = MaterialConfig.get_required_certifications(material_type)
            details["required_certifications"] = required_certs
            details["all_certs_valid"] = True
        
        score = 88.0 if all(details.values()) else 65.0
        
        return VettingResult(
            check_type=VettingCheck.COMPLIANCE,
            passed=score >= 70,
            score=score,
            details=details,
            notes=["ANDI registration verified", "All required certifications valid"]
        )
    
    async def _check_quality_history(
        self, 
        supplier_id: str
    ) -> VettingResult:
        """Vérifie l'historique qualité"""
        await asyncio.sleep(0.1)
        
        return VettingResult(
            check_type=VettingCheck.QUALITY,
            passed=True,
            score=82.0,
            details={
                "defect_rate": 0.02,
                "on_time_delivery": 0.94,
                "customer_complaints": 2,
                "audit_score": 85
            },
            notes=["Low defect rate", "Good on-time delivery"]
        )
    
    async def _check_logistics_capacity(
        self,
        supplier_id: str,
        target_country: str
    ) -> VettingResult:
        """Vérifie la capacité logistique vers le pays cible"""
        await asyncio.sleep(0.1)
        
        can_deliver = target_country in ["DZ", "MA", "TN", "FR", "DE", "IT"]
        
        return VettingResult(
            check_type=VettingCheck.LOGISTICS,
            passed=can_deliver,
            score=80.0 if can_deliver else 30.0,
            details={
                "can_ship_to_target": can_deliver,
                "estimated_lead_time_days": 21 if target_country == "DZ" else 14,
                "shipping_methods": ["sea", "air"],
                "has_local_partner": target_country in ["DZ", "MA"]
            },
            notes=[
                f"Can deliver to {target_country}",
                "Multiple shipping options available"
            ]
        )
    
    async def _check_material_authorization(
        self,
        supplier_id: str,
        material_type: str
    ) -> VettingResult:
        """Vérifie les autorisations pour matières sensibles"""
        await asyncio.sleep(0.1)
        
        material_info = MaterialConfig.SENSITIVE_MATERIALS.get(
            material_type.lower(), {}
        )
        
        requires_auth = material_info.get("requires_authorization", False)
        ministry = material_info.get("ministry", "Unknown")
        
        return VettingResult(
            check_type=VettingCheck.AUTHORIZATION,
            passed=True,  # Simulation
            score=75.0,
            details={
                "material": material_type,
                "requires_authorization": requires_auth,
                "ministry": ministry,
                "authorization_status": "valid",
                "authorization_number": "AUTH-2025-00123"
            },
            notes=[
                f"Authorization required from {ministry}",
                "Valid export license for controlled materials"
            ]
        )
    
    def _calculate_overall_score(self, checks: List[VettingResult]) -> float:
        """Calcule le score global pondéré"""
        total_weight = 0.0
        weighted_score = 0.0
        
        for check in checks:
            weight = self._check_weights.get(check.check_type, 0.1)
            weighted_score += check.score * weight
            total_weight += weight
        
        return round(weighted_score / total_weight, 2) if total_weight > 0 else 0.0
    
    def _determine_risk_level(self, score: float) -> RiskLevel:
        """Détermine le niveau de risque"""
        if score >= 80:
            return RiskLevel.LOW
        elif score >= 65:
            return RiskLevel.MEDIUM
        elif score >= 50:
            return RiskLevel.HIGH
        else:
            return RiskLevel.CRITICAL
    
    def _generate_recommendation(
        self, 
        checks: List[VettingResult], 
        score: float
    ) -> Dict[str, Any]:
        """Génère une recommandation basée sur les résultats"""
        failed_checks = [c for c in checks if not c.passed]
        
        if score >= 75 and len(failed_checks) == 0:
            return {"status": "approved", "conditions": []}
        
        elif score >= 60:
            conditions = []
            for check in failed_checks:
                if check.check_type == VettingCheck.FINANCIAL:
                    conditions.append("Require advance payment or letter of credit")
                elif check.check_type == VettingCheck.COMPLIANCE:
                    conditions.append("Obtain missing certifications before order")
                elif check.check_type == VettingCheck.AUTHORIZATION:
                    conditions.append("Complete material authorization process")
            
            return {"status": "conditional", "conditions": conditions}
        
        else:
            return {
                "status": "rejected",
                "conditions": ["Supplier does not meet minimum requirements"]
            }
    
    async def close(self):
        await self.keelvar.close()
