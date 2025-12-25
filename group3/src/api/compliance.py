"""
===========================================
Compliance API Router - Endpoints Conformité
===========================================
"""

from datetime import datetime
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, Query
from loguru import logger

from ..config import settings, MaterialConfig
from ..compliance.keelvar_integration import (
    KeelvarClient,
    SupplierVettingSystem,
    SupplierVettingReport,
    RiskLevel
)
from ..compliance.authorization_checker import (
    AuthorizationChecker,
    MaterialAuthorization,
    AuthorizationStatus,
    Ministry
)

router = APIRouter(prefix="/compliance", tags=["Compliance"])


# === Vetting fournisseurs ===

@router.post("/vetting/{supplier_id}", response_model=SupplierVettingReport)
async def vet_supplier(
    supplier_id: str,
    supplier_name: str = Query(...),
    material_type: Optional[str] = None,
    target_country: str = Query(default="DZ")
) -> SupplierVettingReport:
    """
    Lance un vetting approfondi d'un fournisseur
    Vérifie: identité, finances, conformité, qualité, logistique
    """
    logger.info(f"Vetting supplier: {supplier_name} ({supplier_id})")
    
    try:
        vetting = SupplierVettingSystem()
        
        report = await vetting.vet_supplier(
            supplier_id=supplier_id,
            supplier_name=supplier_name,
            material_type=material_type,
            target_country=target_country
        )
        
        await vetting.close()
        
        return report
        
    except Exception as e:
        logger.error(f"Vetting error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/vetting/sensitive-material")
async def vet_for_sensitive_material(
    supplier_id: str,
    supplier_name: str,
    material_type: str
) -> Dict[str, Any]:
    """
    Vérification spéciale pour fournisseurs de matières sensibles
    (PU, isocyanates, résines, etc.)
    """
    from ..providers.accio_client import AdvancedAccioAgent
    
    try:
        accio = AdvancedAccioAgent()
        
        result = await accio.vet_supplier_for_sensitive_materials(
            supplier_id=supplier_id,
            material_type=material_type
        )
        
        await accio.close()
        
        return {
            "supplier_id": supplier_id,
            "supplier_name": supplier_name,
            "material_type": material_type,
            "vetting_result": result
        }
        
    except Exception as e:
        logger.error(f"Sensitive material vetting error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === Autorisations matières ===

@router.get("/authorizations/requirements/{material_type}")
async def get_authorization_requirements(material_type: str) -> Dict[str, Any]:
    """
    Récupère les exigences d'autorisation pour un type de matière
    """
    checker = AuthorizationChecker()
    req = checker.check_requirements(material_type)
    
    if not req:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown material type: {material_type}"
        )
    
    return {
        "material_type": material_type,
        "requires_authorization": req.requires_authorization,
        "ministry": req.ministry.value,
        "required_documents": req.required_documents,
        "typical_processing_days": req.typical_processing_days,
        "validity_months": req.validity_months,
        "special_conditions": req.special_conditions
    }


@router.post("/authorizations/create", response_model=MaterialAuthorization)
async def create_authorization_request(
    material_type: str,
    material_name: str,
    quantity: float,
    intended_use: str,
    company_info: Dict[str, str],
    supplier_info: Dict[str, str]
) -> MaterialAuthorization:
    """
    Crée une nouvelle demande d'autorisation pour matière réglementée
    """
    logger.info(f"Creating authorization request for {material_name}")
    
    try:
        checker = AuthorizationChecker()
        
        authorization = await checker.create_authorization_request(
            material_type=material_type,
            material_name=material_name,
            quantity=quantity,
            intended_use=intended_use,
            company_info=company_info,
            supplier_info=supplier_info
        )
        
        return authorization
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Authorization creation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/authorizations/{authorization_id}/document")
async def submit_authorization_document(
    authorization_id: str,
    document_name: str,
    document_url: str
) -> MaterialAuthorization:
    """
    Soumet un document pour une demande d'autorisation
    """
    try:
        checker = AuthorizationChecker()
        
        authorization = await checker.submit_document(
            authorization_id=authorization_id,
            document_name=document_name,
            document_url=document_url
        )
        
        return authorization
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Document submission error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/authorizations/{authorization_id}/submit")
async def submit_authorization(authorization_id: str) -> MaterialAuthorization:
    """
    Soumet officiellement la demande d'autorisation au ministère
    """
    try:
        checker = AuthorizationChecker()
        
        authorization = await checker.submit_authorization(authorization_id)
        
        return authorization
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Authorization submission error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/authorizations/{authorization_id}")
async def get_authorization(authorization_id: str) -> MaterialAuthorization:
    """
    Récupère une demande d'autorisation
    """
    checker = AuthorizationChecker()
    authorization = await checker.get_authorization(authorization_id)
    
    if not authorization:
        raise HTTPException(status_code=404, detail="Authorization not found")
    
    return authorization


@router.get("/authorizations/{authorization_id}/status")
async def check_authorization_status(authorization_id: str) -> Dict[str, Any]:
    """
    Vérifie le statut d'une demande d'autorisation
    """
    try:
        checker = AuthorizationChecker()
        status = await checker.check_status(authorization_id)
        return status
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Status check error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/authorizations")
async def list_authorizations(
    status: Optional[AuthorizationStatus] = None,
    material_type: Optional[str] = None
) -> Dict[str, Any]:
    """
    Liste les demandes d'autorisation avec filtres
    """
    checker = AuthorizationChecker()
    authorizations = await checker.list_authorizations(
        status=status,
        material_type=material_type
    )
    
    return {
        "count": len(authorizations),
        "authorizations": [a.model_dump() for a in authorizations]
    }


# === Import eligibility ===

@router.get("/import-eligibility")
async def check_import_eligibility(
    material_type: str,
    supplier_country: str,
    quantity: float
) -> Dict[str, Any]:
    """
    Vérifie l'éligibilité à l'import d'une matière
    """
    checker = AuthorizationChecker()
    
    result = checker.validate_import_eligibility(
        material_type=material_type,
        supplier_country=supplier_country,
        quantity=quantity
    )
    
    return result


# === Keelvar RFQ Stratégique ===

@router.post("/rfq/strategic")
async def create_strategic_rfq(
    rfq_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Crée un événement RFQ stratégique dans Keelvar
    """
    try:
        keelvar = KeelvarClient()
        result = await keelvar.create_rfq_event(rfq_data)
        await keelvar.close()
        
        return result
        
    except Exception as e:
        logger.error(f"Keelvar RFQ error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/rfq/{rfq_id}/optimize")
async def optimize_rfq(
    rfq_id: str,
    constraints: Dict[str, Any] = {}
) -> Dict[str, Any]:
    """
    Lance l'optimisation Keelvar pour un RFQ
    """
    try:
        keelvar = KeelvarClient()
        result = await keelvar.run_optimization(rfq_id, constraints)
        await keelvar.close()
        
        return result
        
    except Exception as e:
        logger.error(f"Keelvar optimization error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/supplier-assessment")
async def assess_supplier(
    supplier_id: str,
    criteria: List[str] = Query(default=["quality", "price", "delivery", "compliance"])
) -> Dict[str, Any]:
    """
    Évalue un fournisseur selon des critères Keelvar
    """
    try:
        keelvar = KeelvarClient()
        result = await keelvar.get_supplier_assessment(supplier_id, criteria)
        await keelvar.close()
        
        return result
        
    except Exception as e:
        logger.error(f"Supplier assessment error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === Métadonnées conformité ===

@router.get("/materials")
async def list_sensitive_materials() -> Dict[str, Any]:
    """
    Liste les matières sensibles et leurs exigences
    """
    return {
        "materials": MaterialConfig.SENSITIVE_MATERIALS,
        "ministries": [m.value for m in Ministry]
    }


@router.get("/risk-levels")
async def list_risk_levels() -> Dict[str, Any]:
    """
    Liste les niveaux de risque
    """
    return {
        "levels": [r.value for r in RiskLevel],
        "descriptions": {
            "low": "Risque faible - Fournisseur recommandé",
            "medium": "Risque modéré - Vérifications supplémentaires conseillées",
            "high": "Risque élevé - Attention particulière requise",
            "critical": "Risque critique - Non recommandé"
        }
    }


@router.get("/statuses")
async def list_authorization_statuses() -> Dict[str, Any]:
    """
    Liste les statuts d'autorisation possibles
    """
    return {
        "statuses": [s.value for s in AuthorizationStatus],
        "descriptions": {
            "draft": "Brouillon - En préparation",
            "submitted": "Soumise - En attente de traitement",
            "pending": "En attente - Documents manquants",
            "under_review": "En cours d'examen",
            "approved": "Approuvée",
            "rejected": "Rejetée",
            "expired": "Expirée",
            "suspended": "Suspendue"
        }
    }
