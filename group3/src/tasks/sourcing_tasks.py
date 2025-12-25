"""
===========================================
Sourcing Tasks - Tâches Celery Sourcing
===========================================
Tâches asynchrones pour le sourcing et la conformité
"""

from datetime import datetime
from typing import Dict, Any, List, Optional
from celery import shared_task, group, chain
from loguru import logger

from .celery_app import celery_app, async_context


@celery_app.task(
    bind=True,
    name="sourcing.search_suppliers_async",
    max_retries=3,
    default_retry_delay=30,
    queue="sourcing"
)
def search_suppliers_async(
    self,
    search_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Recherche asynchrone de fournisseurs sur plusieurs sources
    """
    task_id = self.request.id
    logger.info(f"[{task_id}] Starting async supplier search")
    
    try:
        from ..providers.accio_client import AdvancedAccioAgent
        from ..providers.internal_db import InternalSupplierDB
        from ..models.sourcing import SourcingRequest
        
        async def run_search():
            # Créer le request
            request = SourcingRequest(**search_data)
            
            # Recherche parallèle sur plusieurs sources
            accio = AdvancedAccioAgent()
            internal = InternalSupplierDB()
            
            try:
                import asyncio
                
                # Lancer les recherches en parallèle
                results = await asyncio.gather(
                    accio.client.search_suppliers(request),
                    internal.search_suppliers(request),
                    return_exceptions=True
                )
                
                # Agréger les résultats
                all_suppliers = []
                sources_checked = []
                
                for result in results:
                    if isinstance(result, Exception):
                        logger.warning(f"Search source error: {result}")
                        continue
                    
                    if result.success:
                        all_suppliers.extend(result.suppliers)
                        sources_checked.append(result.provider)
                
                # Dédupliquer et scorer
                unique_suppliers = {}
                for supplier in all_suppliers:
                    key = supplier.supplier.name.lower()
                    if key not in unique_suppliers or \
                       supplier.relevance_score > unique_suppliers[key].relevance_score:
                        unique_suppliers[key] = supplier
                
                # Trier par score
                sorted_suppliers = sorted(
                    unique_suppliers.values(),
                    key=lambda x: x.relevance_score,
                    reverse=True
                )
                
                return {
                    "suppliers": [s.model_dump() for s in sorted_suppliers[:request.max_suppliers]],
                    "total_found": len(sorted_suppliers),
                    "sources_checked": sources_checked
                }
                
            finally:
                await accio.close()
        
        result = async_context.run(run_search())
        
        logger.info(
            f"[{task_id}] Search completed: {result.get('total_found')} suppliers found"
        )
        
        return {
            "task_id": task_id,
            "status": "completed",
            "result": result
        }
        
    except Exception as e:
        logger.error(f"[{task_id}] Search error: {e}")
        
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e)
        
        return {
            "task_id": task_id,
            "status": "failed",
            "error": str(e)
        }


@celery_app.task(
    bind=True,
    name="sourcing.verify_supplier_async",
    max_retries=2,
    queue="sourcing"
)
def verify_supplier_async(
    self,
    supplier_id: str,
    supplier_name: str,
    verification_type: str = "full"
) -> Dict[str, Any]:
    """
    Vérification asynchrone d'un fournisseur
    """
    task_id = self.request.id
    logger.info(f"[{task_id}] Verifying supplier {supplier_name}")
    
    try:
        from ..providers.accio_client import AccioClient
        from ..compliance.keelvar_integration import SupplierVettingSystem
        
        async def run_verification():
            accio = AccioClient()
            vetting = SupplierVettingSystem()
            
            try:
                results = {
                    "supplier_id": supplier_id,
                    "supplier_name": supplier_name,
                    "verification_type": verification_type,
                    "checks": {}
                }
                
                # Vérification via Accio
                accio_result = await accio.verify_supplier(supplier_id)
                results["checks"]["accio"] = accio_result
                
                # Vérification complète si demandé
                if verification_type == "full":
                    vetting_report = await vetting.vet_supplier(
                        supplier_id=supplier_id,
                        supplier_name=supplier_name
                    )
                    results["checks"]["vetting"] = vetting_report.model_dump()
                    results["overall_score"] = vetting_report.overall_score
                    results["recommendation"] = vetting_report.recommendation
                
                return results
                
            finally:
                await accio.close()
                await vetting.close()
        
        result = async_context.run(run_verification())
        
        logger.info(
            f"[{task_id}] Verification completed for {supplier_name}"
        )
        
        return {
            "task_id": task_id,
            "status": "completed",
            "result": result
        }
        
    except Exception as e:
        logger.error(f"[{task_id}] Verification error: {e}")
        
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e)
        
        return {
            "task_id": task_id,
            "status": "failed",
            "error": str(e)
        }


@celery_app.task(
    name="sourcing.check_authorization_status",
    queue="sourcing"
)
def check_authorization_status() -> Dict[str, Any]:
    """
    Tâche périodique: vérifie le statut des autorisations en cours
    """
    logger.info("Checking pending authorization statuses")
    
    try:
        from ..compliance.authorization_checker import (
            AuthorizationChecker,
            AuthorizationStatus
        )
        
        async def run_check():
            checker = AuthorizationChecker()
            
            # Récupérer les autorisations en attente
            pending = await checker.list_authorizations(
                status=AuthorizationStatus.PENDING
            )
            
            submitted = await checker.list_authorizations(
                status=AuthorizationStatus.SUBMITTED
            )
            
            results = {
                "pending_count": len(pending),
                "submitted_count": len(submitted),
                "checked_at": datetime.now().isoformat(),
                "updates": []
            }
            
            # Vérifier le statut de chaque demande soumise
            for auth in submitted:
                try:
                    status = await checker.check_status(auth.authorization_id)
                    results["updates"].append({
                        "authorization_id": auth.authorization_id,
                        "material": auth.material_type,
                        "status": status.get("status"),
                        "days_remaining": status.get("estimated_remaining_days")
                    })
                except Exception as e:
                    logger.warning(
                        f"Failed to check {auth.authorization_id}: {e}"
                    )
            
            return results
        
        result = async_context.run(run_check())
        
        logger.info(
            f"Authorization check completed: "
            f"{result.get('pending_count')} pending, "
            f"{result.get('submitted_count')} submitted"
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Authorization check error: {e}")
        return {
            "status": "failed",
            "error": str(e)
        }


@celery_app.task(
    name="sourcing.cleanup_expired_results",
    queue="sourcing"
)
def cleanup_expired_results() -> Dict[str, Any]:
    """
    Tâche périodique: nettoie les résultats de recherche expirés
    """
    logger.info("Cleaning up expired results")
    
    from pathlib import Path
    from ..config import settings
    import json
    
    data_dir = settings.DATA_DIR
    cleaned = 0
    errors = 0
    
    try:
        if data_dir.exists():
            for file_path in data_dir.glob("*.json"):
                try:
                    # Vérifier l'âge du fichier
                    file_age_days = (
                        datetime.now() - 
                        datetime.fromtimestamp(file_path.stat().st_mtime)
                    ).days
                    
                    if file_age_days > 7:  # Supprimer après 7 jours
                        file_path.unlink()
                        cleaned += 1
                        
                except Exception as e:
                    logger.warning(f"Failed to clean {file_path}: {e}")
                    errors += 1
        
        return {
            "status": "completed",
            "cleaned_files": cleaned,
            "errors": errors,
            "cleaned_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Cleanup error: {e}")
        return {
            "status": "failed",
            "error": str(e)
        }


@celery_app.task(
    name="sourcing.bulk_supplier_import",
    queue="sourcing"
)
def bulk_supplier_import(
    suppliers_data: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    Import en masse de fournisseurs
    """
    logger.info(f"Importing {len(suppliers_data)} suppliers")
    
    try:
        from ..providers.internal_db import InternalSupplierDB
        from ..models.supplier import Supplier
        
        async def run_import():
            db = InternalSupplierDB()
            
            results = {
                "imported": 0,
                "failed": 0,
                "errors": []
            }
            
            for data in suppliers_data:
                try:
                    supplier = Supplier(**data)
                    await db.add_supplier(supplier)
                    results["imported"] += 1
                except Exception as e:
                    results["failed"] += 1
                    results["errors"].append({
                        "name": data.get("name"),
                        "error": str(e)
                    })
            
            return results
        
        result = async_context.run(run_import())
        
        logger.info(
            f"Import completed: {result.get('imported')} imported, "
            f"{result.get('failed')} failed"
        )
        
        return {
            "status": "completed",
            "result": result
        }
        
    except Exception as e:
        logger.error(f"Bulk import error: {e}")
        return {
            "status": "failed",
            "error": str(e)
        }


# Chaînes de tâches
def create_sourcing_workflow(search_data: Dict[str, Any]) -> chain:
    """
    Crée un workflow de sourcing complet:
    1. Recherche de fournisseurs
    2. Vérification des meilleurs résultats
    3. Génération de RFQ
    """
    return chain(
        search_suppliers_async.s(search_data),
        process_search_results.s(),
    )


@celery_app.task(name="sourcing.process_search_results")
def process_search_results(search_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Traite les résultats de recherche et lance les vérifications
    """
    if search_result.get("status") != "completed":
        return search_result
    
    suppliers = search_result.get("result", {}).get("suppliers", [])
    
    # Lancer les vérifications pour les top 5
    verification_tasks = group(
        verify_supplier_async.s(
            supplier_id=s.get("supplier", {}).get("id"),
            supplier_name=s.get("supplier", {}).get("name"),
            verification_type="basic"
        )
        for s in suppliers[:5]
    )
    
    # Exécuter en parallèle
    verification_results = verification_tasks.apply_async()
    
    return {
        "search_result": search_result,
        "verification_task_group": str(verification_results.id)
    }
