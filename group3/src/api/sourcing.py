"""
===========================================
Sourcing API Router - Endpoints Sourcing
===========================================
"""

from datetime import datetime
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, BackgroundTasks, Query
from loguru import logger

from ..config import settings
from ..models.sourcing import (
    SourcingRequest, 
    SourcingResult,
    MaterialType,
    SourcingFilter
)
from ..models.supplier import (
    Supplier,
    SupplierCategory,
    SupplierSearchResult,
    SupplierListResponse
)
from ..models.rfq import RFQRequest, RFQResponse, RFQStatus
from ..providers.accio_client import AdvancedAccioAgent
from ..providers.internal_db import InternalSupplierDB
from ..tasks.sourcing_tasks import search_suppliers_async, verify_supplier_async

router = APIRouter(prefix="/sourcing", tags=["Sourcing"])


# === Recherche de fournisseurs ===

@router.post("/search", response_model=SourcingResult)
async def search_suppliers(request: SourcingRequest) -> SourcingResult:
    """
    Recherche des fournisseurs selon critères
    Utilise Accio AI + base interne
    """
    logger.info(f"Sourcing search: {request.product_name}")
    
    try:
        # Initialiser les providers
        accio = AdvancedAccioAgent()
        internal = InternalSupplierDB()
        
        start_time = datetime.now()
        all_suppliers: List[SupplierSearchResult] = []
        sources_checked = []
        
        # Recherche Accio
        accio_result = await accio.client.search_suppliers(request)
        if accio_result.success:
            all_suppliers.extend(accio_result.suppliers)
            sources_checked.append("accio")
        
        # Recherche interne
        internal_result = await internal.search_suppliers(request)
        if internal_result.success:
            all_suppliers.extend(internal_result.suppliers)
            sources_checked.append("internal")
        
        # Dédupliquer par nom
        unique = {}
        for s in all_suppliers:
            key = s.supplier.name.lower()
            if key not in unique or s.relevance_score > unique[key].relevance_score:
                unique[key] = s
        
        sorted_suppliers = sorted(
            unique.values(),
            key=lambda x: x.relevance_score,
            reverse=True
        )[:request.max_suppliers]
        
        search_time = (datetime.now() - start_time).total_seconds() * 1000
        
        # Fermer les connexions
        await accio.close()
        
        # Construire le résultat
        request_id = f"src_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        result = SourcingResult(
            request_id=request_id,
            product_name=request.product_name,
            category=request.category.value,
            quantity=request.quantity,
            suppliers=sorted_suppliers,
            total_found=len(sorted_suppliers),
            sources_checked=sources_checked,
            sources_success={s: True for s in sources_checked},
            search_duration_ms=search_time,
            authorization_status="required" if request.requires_authorization else "not_required",
            compliant_suppliers_count=sum(
                1 for s in sorted_suppliers 
                if s.supplier.compliance.andi_verified
            )
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Sourcing search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search/async")
async def search_suppliers_background(
    request: SourcingRequest,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """
    Lance une recherche de fournisseurs en arrière-plan
    Retourne immédiatement un task_id
    """
    task = search_suppliers_async.delay(request.model_dump())
    
    return {
        "status": "accepted",
        "task_id": task.id,
        "message": "Search started in background",
        "check_status_url": f"/sourcing/task/{task.id}"
    }


@router.get("/task/{task_id}")
async def get_task_status(task_id: str) -> Dict[str, Any]:
    """Récupère le statut d'une tâche de sourcing"""
    from ..tasks.celery_app import get_task_info
    return get_task_info(task_id)


# === Recherche spécialisée polymères ===

@router.post("/polymers/search")
async def search_polymer_suppliers(
    material: str,
    quantity: int = Query(default=1000, ge=1),
    regions: Optional[List[str]] = Query(default=None)
) -> Dict[str, Any]:
    """
    Recherche spécialisée pour matières polymères sensibles
    (PU, isocyanates, résines, etc.)
    """
    logger.info(f"Polymer search: {material}, qty={quantity}")
    
    try:
        accio = AdvancedAccioAgent()
        
        result = await accio.find_polymer_suppliers(
            material=material,
            quantity=str(quantity),
            regions=regions or settings.DEFAULT_REGIONS
        )
        
        await accio.close()
        
        return {
            "material": material,
            "quantity": quantity,
            "requires_authorization": result.metadata.get("requires_authorization", False),
            "required_certifications": result.metadata.get("required_certifications", []),
            "suppliers_found": result.total_found,
            "suppliers": [s.model_dump() for s in result.suppliers]
        }
        
    except Exception as e:
        logger.error(f"Polymer search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === Recherche équipements 5.0 ===

@router.post("/equipment/search")
async def search_equipment_suppliers(
    equipment_type: str,
    specifications: Dict[str, Any] = {},
    regions: Optional[List[str]] = Query(default=None)
) -> Dict[str, Any]:
    """
    Recherche pour équipements industriels 5.0
    (injection 5000T, extrusion SPC, AGV, robots)
    """
    logger.info(f"Equipment search: {equipment_type}")
    
    try:
        accio = AdvancedAccioAgent()
        
        result = await accio.find_equipment_suppliers(
            equipment_type=equipment_type,
            specifications=specifications,
            regions=regions
        )
        
        await accio.close()
        
        return {
            "equipment_type": equipment_type,
            "specifications": specifications,
            "suppliers_found": result.total_found,
            "suppliers": [s.model_dump() for s in result.suppliers]
        }
        
    except Exception as e:
        logger.error(f"Equipment search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# === Gestion fournisseurs internes ===

@router.get("/suppliers")
async def list_internal_suppliers(
    category: Optional[SupplierCategory] = None,
    country: Optional[str] = None,
    limit: int = Query(default=50, le=100)
) -> SupplierListResponse:
    """Liste les fournisseurs de la base interne"""
    
    internal = InternalSupplierDB()
    suppliers = await internal.get_all_suppliers(category=category)
    
    # Filtrer par pays si spécifié
    if country:
        suppliers = [s for s in suppliers if s.country == country.upper()]
    
    # Convertir en résultats de recherche
    results = [
        SupplierSearchResult(
            supplier=s,
            relevance_score=s.rating.overall * 20,
            match_reasons=["Internal database"]
        )
        for s in suppliers[:limit]
    ]
    
    return SupplierListResponse(
        total=len(suppliers),
        suppliers=results,
        filters_applied={"category": category, "country": country}
    )


@router.get("/suppliers/{supplier_id}")
async def get_supplier(supplier_id: str) -> Supplier:
    """Récupère un fournisseur par ID"""
    
    internal = InternalSupplierDB()
    supplier = await internal.get_supplier_details(supplier_id)
    
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
    
    return supplier


@router.post("/suppliers")
async def add_supplier(supplier: Supplier) -> Supplier:
    """Ajoute un nouveau fournisseur"""
    
    internal = InternalSupplierDB()
    return await internal.add_supplier(supplier)


@router.put("/suppliers/{supplier_id}")
async def update_supplier(
    supplier_id: str,
    data: Dict[str, Any]
) -> Supplier:
    """Met à jour un fournisseur"""
    
    internal = InternalSupplierDB()
    supplier = await internal.update_supplier(supplier_id, data)
    
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
    
    return supplier


@router.delete("/suppliers/{supplier_id}")
async def delete_supplier(supplier_id: str) -> Dict[str, Any]:
    """Supprime un fournisseur"""
    
    internal = InternalSupplierDB()
    success = await internal.delete_supplier(supplier_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Supplier not found")
    
    return {"status": "deleted", "supplier_id": supplier_id}


# === Vérification fournisseur ===

@router.post("/suppliers/{supplier_id}/verify")
async def verify_supplier(
    supplier_id: str,
    supplier_name: str = Query(...),
    material_type: Optional[str] = None
) -> Dict[str, Any]:
    """
    Lance une vérification approfondie d'un fournisseur
    Pour matières sensibles
    """
    from ..compliance.keelvar_integration import SupplierVettingSystem
    
    try:
        vetting = SupplierVettingSystem()
        
        report = await vetting.vet_supplier(
            supplier_id=supplier_id,
            supplier_name=supplier_name,
            material_type=material_type
        )
        
        await vetting.close()
        
        return report.model_dump()
        
    except Exception as e:
        logger.error(f"Verification error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/suppliers/{supplier_id}/verify/async")
async def verify_supplier_background(
    supplier_id: str,
    supplier_name: str = Query(...),
    material_type: Optional[str] = None
) -> Dict[str, Any]:
    """Lance une vérification en arrière-plan"""
    
    task = verify_supplier_async.delay(
        supplier_id=supplier_id,
        supplier_name=supplier_name,
        verification_type="full"
    )
    
    return {
        "status": "accepted",
        "task_id": task.id,
        "message": "Verification started in background"
    }


# === Catégories et métadonnées ===

@router.get("/categories")
async def list_categories() -> Dict[str, Any]:
    """Liste les catégories de fournisseurs"""
    return {
        "categories": [c.value for c in SupplierCategory],
        "descriptions": {
            "machinery": "Machines industrielles",
            "raw_materials": "Matières premières",
            "polymers": "Polymères et plastiques",
            "glass": "Verre industriel (SGP, UTG)",
            "components": "Composants mécaniques",
            "electronics": "Électronique industrielle",
            "packaging": "Emballage",
            "chemicals": "Produits chimiques",
            "services": "Services industriels",
            "equipment_5.0": "Équipements Industrie 5.0"
        }
    }


@router.get("/materials")
async def list_material_types() -> Dict[str, Any]:
    """Liste les types de matières"""
    from ..config import MaterialConfig
    
    return {
        "types": [m.value for m in MaterialType],
        "sensitive_materials": MaterialConfig.SENSITIVE_MATERIALS
    }
