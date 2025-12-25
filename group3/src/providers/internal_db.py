"""
===========================================
Internal Supplier Database
===========================================
Base de données interne des fournisseurs vérifiés
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from loguru import logger

from ..config import settings
from ..models.supplier import (
    Supplier, 
    SupplierSearchResult,
    SupplierCategory,
    SupplierStatus,
    SupplierCertification,
    SupplierRating,
    SupplierCompliance
)
from ..models.sourcing import SourcingRequest
from .base import BaseProvider, ProviderResponse


class InternalSupplierDB(BaseProvider):
    """
    Base de données interne des fournisseurs
    Source prioritaire avec fournisseurs vérifiés ANDI/AAPI
    """
    
    PROVIDER_NAME = "internal"
    
    def __init__(self, db_path: Optional[Path] = None):
        super().__init__()
        self.db_path = db_path or settings.DATA_DIR / "suppliers_db.json"
        self._suppliers: Dict[str, Supplier] = {}
        self._load_database()
    
    def _load_database(self):
        """Charge la base de données des fournisseurs"""
        if self.db_path.exists():
            try:
                with open(self.db_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for item in data.get("suppliers", []):
                        supplier = Supplier(**item)
                        self._suppliers[supplier.id] = supplier
                logger.info(f"Loaded {len(self._suppliers)} suppliers from internal DB")
            except Exception as e:
                logger.warning(f"Failed to load suppliers DB: {e}")
                self._init_default_suppliers()
        else:
            self._init_default_suppliers()
    
    def _init_default_suppliers(self):
        """Initialise avec des fournisseurs par défaut"""
        default_suppliers = [
            Supplier(
                id="int_001",
                name="ALLO MAISON Polymères",
                category=SupplierCategory.POLYMERS,
                status=SupplierStatus.APPROVED,
                country="DZ",
                city="Alger",
                products=["PU", "polyuréthane", "mousses", "résines"],
                certifications=[
                    SupplierCertification(name="ISO9001", verified=True),
                    SupplierCertification(name="ANDI", verified=True)
                ],
                rating=SupplierRating(overall=4.8, quality=4.9, delivery=4.7),
                compliance=SupplierCompliance(andi_verified=True, aapi_verified=True),
                source="internal"
            ),
            Supplier(
                id="int_002",
                name="Maghreb Glass Industries",
                category=SupplierCategory.GLASS,
                status=SupplierStatus.APPROVED,
                country="DZ",
                city="Oran",
                products=["verre SGP", "verre trempé", "UTG", "feuilleté"],
                certifications=[
                    SupplierCertification(name="ISO9001", verified=True),
                    SupplierCertification(name="EN12600", verified=True),
                    SupplierCertification(name="ANDI", verified=True)
                ],
                rating=SupplierRating(overall=4.6, quality=4.8, delivery=4.4),
                compliance=SupplierCompliance(andi_verified=True),
                source="internal"
            ),
            Supplier(
                id="int_003",
                name="Équipements Industriels DZ",
                category=SupplierCategory.EQUIPMENT_5_0,
                status=SupplierStatus.APPROVED,
                country="DZ",
                city="Sétif",
                products=["injection plastique", "extrusion", "AGV", "robots"],
                certifications=[
                    SupplierCertification(name="ISO9001", verified=True),
                    SupplierCertification(name="CE", verified=True)
                ],
                rating=SupplierRating(overall=4.4, quality=4.5, delivery=4.3),
                compliance=SupplierCompliance(andi_verified=True),
                source="internal"
            ),
            Supplier(
                id="int_004",
                name="Chimie Pro Maroc",
                category=SupplierCategory.CHEMICALS,
                status=SupplierStatus.VERIFIED,
                country="MA",
                city="Casablanca",
                products=["résines", "catalyseurs", "additifs", "isocyanates"],
                certifications=[
                    SupplierCertification(name="ISO9001", verified=True),
                    SupplierCertification(name="REACH", verified=True)
                ],
                rating=SupplierRating(overall=4.3, quality=4.4, delivery=4.2),
                compliance=SupplierCompliance(reach_compliant=True),
                source="internal"
            ),
        ]
        
        for supplier in default_suppliers:
            self._suppliers[supplier.id] = supplier
        
        self._save_database()
    
    def _save_database(self):
        """Sauvegarde la base de données"""
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            data = {
                "suppliers": [s.model_dump() for s in self._suppliers.values()],
                "updated_at": datetime.now().isoformat()
            }
            with open(self.db_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Failed to save suppliers DB: {e}")
    
    @property
    def is_configured(self) -> bool:
        return True  # Toujours disponible
    
    async def search_suppliers(
        self, 
        request: SourcingRequest
    ) -> ProviderResponse:
        """Recherche dans la base interne"""
        start_time = datetime.now()
        
        results = []
        
        for supplier in self._suppliers.values():
            # Filtrer par catégorie
            if request.category and supplier.category != request.category:
                # Vérifier aussi dans les produits
                if not any(
                    request.product_name.lower() in p.lower() 
                    for p in supplier.products
                ):
                    continue
            
            # Appliquer les filtres
            filtered = self._filter_suppliers([supplier], request.filters)
            if not filtered:
                continue
            
            # Calculer le score
            score = self._calculate_relevance_score(supplier, request)
            
            # Bonus pour fournisseurs internes vérifiés
            if supplier.compliance.andi_verified:
                score += 15
            if supplier.status == SupplierStatus.APPROVED:
                score += 10
            
            results.append(SupplierSearchResult(
                supplier=supplier,
                relevance_score=min(100.0, score),
                match_reasons=self._get_match_reasons(supplier, request)
            ))
        
        # Trier par score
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
            metadata={"source": "internal_database"}
        )
    
    async def get_supplier_details(
        self, 
        supplier_id: str
    ) -> Optional[Supplier]:
        """Récupère un fournisseur par ID"""
        return self._suppliers.get(supplier_id)
    
    async def verify_supplier(
        self, 
        supplier_id: str
    ) -> Dict[str, Any]:
        """Vérifie un fournisseur interne"""
        supplier = self._suppliers.get(supplier_id)
        
        if not supplier:
            return {"verified": False, "reason": "Supplier not found"}
        
        return {
            "verified": supplier.status in [SupplierStatus.VERIFIED, SupplierStatus.APPROVED],
            "status": supplier.status.value,
            "andi_verified": supplier.compliance.andi_verified,
            "aapi_verified": supplier.compliance.aapi_verified,
            "rating": supplier.rating.overall
        }
    
    def _get_match_reasons(
        self, 
        supplier: Supplier, 
        request: SourcingRequest
    ) -> List[str]:
        """Génère les raisons de correspondance"""
        reasons = []
        
        if supplier.compliance.andi_verified:
            reasons.append("ANDI verified supplier")
        
        if supplier.status == SupplierStatus.APPROVED:
            reasons.append("Pre-approved supplier")
        
        if any(request.product_name.lower() in p.lower() for p in supplier.products):
            reasons.append("Product match")
        
        if request.filters.regions and supplier.country in request.filters.regions:
            reasons.append("Local/Regional supplier")
        
        if supplier.rating.overall >= 4.5:
            reasons.append("Highly rated")
        
        return reasons
    
    # === CRUD Operations ===
    
    async def add_supplier(self, supplier: Supplier) -> Supplier:
        """Ajoute un fournisseur"""
        if not supplier.id:
            supplier.id = f"int_{len(self._suppliers) + 1:04d}"
        
        supplier.source = "internal"
        supplier.created_at = datetime.now()
        
        self._suppliers[supplier.id] = supplier
        self._save_database()
        
        logger.info(f"Added supplier: {supplier.name} ({supplier.id})")
        return supplier
    
    async def update_supplier(self, supplier_id: str, data: Dict[str, Any]) -> Optional[Supplier]:
        """Met à jour un fournisseur"""
        supplier = self._suppliers.get(supplier_id)
        if not supplier:
            return None
        
        for key, value in data.items():
            if hasattr(supplier, key):
                setattr(supplier, key, value)
        
        supplier.updated_at = datetime.now()
        self._save_database()
        
        return supplier
    
    async def delete_supplier(self, supplier_id: str) -> bool:
        """Supprime un fournisseur"""
        if supplier_id in self._suppliers:
            del self._suppliers[supplier_id]
            self._save_database()
            return True
        return False
    
    async def get_all_suppliers(
        self, 
        status: Optional[SupplierStatus] = None,
        category: Optional[SupplierCategory] = None
    ) -> List[Supplier]:
        """Récupère tous les fournisseurs avec filtres optionnels"""
        suppliers = list(self._suppliers.values())
        
        if status:
            suppliers = [s for s in suppliers if s.status == status]
        
        if category:
            suppliers = [s for s in suppliers if s.category == category]
        
        return suppliers
