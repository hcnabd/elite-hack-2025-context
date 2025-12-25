"""
===========================================
Authorization Checker - Matières Réglementées
===========================================
Gestion des autorisations pour l'import/export
de matières sensibles (PU, isocyanates, résines, etc.)
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum
from pydantic import BaseModel, Field
from loguru import logger

from ..config import settings, MaterialConfig


class AuthorizationStatus(str, Enum):
    """Statuts d'autorisation"""
    DRAFT = "draft"
    SUBMITTED = "submitted"
    PENDING = "pending"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    SUSPENDED = "suspended"


class Ministry(str, Enum):
    """Ministères responsables des autorisations"""
    ENERGIE_MINES = "Ministère de l'Énergie et des Mines"
    INDUSTRIE = "Ministère de l'Industrie"
    COMMERCE = "Ministère du Commerce"
    ENVIRONNEMENT = "Ministère de l'Environnement"
    INTERIEUR = "Ministère de l'Intérieur"


class MaterialAuthorization(BaseModel):
    """Demande d'autorisation pour matière réglementée"""
    
    # Identification
    authorization_id: Optional[str] = None
    reference_number: Optional[str] = None
    
    # Matière
    material_type: str
    material_name: str
    quantity: float
    unit: str = "kg"
    intended_use: str
    
    # Demandeur
    company_name: str
    company_tax_id: str
    contact_name: str
    contact_email: str
    contact_phone: Optional[str] = None
    
    # Fournisseur
    supplier_id: Optional[str] = None
    supplier_name: str
    supplier_country: str
    
    # Autorisation
    ministry: Ministry
    status: AuthorizationStatus = AuthorizationStatus.DRAFT
    
    # Documents
    required_documents: List[str] = Field(default_factory=list)
    submitted_documents: List[Dict[str, str]] = Field(default_factory=list)
    
    # Dates
    created_at: datetime = Field(default_factory=datetime.now)
    submitted_at: Optional[datetime] = None
    approved_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    
    # Notes
    notes: List[str] = Field(default_factory=list)
    rejection_reason: Optional[str] = None


class AuthorizationRequirement(BaseModel):
    """Exigences pour un type de matière"""
    material_type: str
    requires_authorization: bool
    ministry: Ministry
    required_documents: List[str]
    typical_processing_days: int
    validity_months: int
    special_conditions: List[str] = Field(default_factory=list)


class AuthorizationChecker:
    """
    Vérificateur d'autorisations pour matières réglementées
    Gère le processus de demande et de suivi des autorisations
    """
    
    # Exigences par type de matière
    REQUIREMENTS = {
        "PU": AuthorizationRequirement(
            material_type="PU",
            requires_authorization=True,
            ministry=Ministry.ENERGIE_MINES,
            required_documents=[
                "Demande officielle",
                "Registre de commerce",
                "Attestation d'activité industrielle",
                "Fiche technique du produit",
                "Certificat REACH du fournisseur"
            ],
            typical_processing_days=30,
            validity_months=12
        ),
        "isocyanate": AuthorizationRequirement(
            material_type="isocyanate",
            requires_authorization=True,
            ministry=Ministry.ENERGIE_MINES,
            required_documents=[
                "Demande officielle",
                "Registre de commerce",
                "Attestation d'activité industrielle",
                "Fiche de données de sécurité (FDS)",
                "Plan de stockage sécurisé",
                "Certificat de formation personnel"
            ],
            typical_processing_days=45,
            validity_months=12,
            special_conditions=[
                "Stockage dans zone ventilée",
                "Personnel formé aux risques chimiques",
                "Équipements de protection obligatoires"
            ]
        ),
        "résine": AuthorizationRequirement(
            material_type="résine",
            requires_authorization=True,
            ministry=Ministry.INDUSTRIE,
            required_documents=[
                "Demande officielle",
                "Registre de commerce",
                "Fiche technique du produit",
                "Certificat d'origine"
            ],
            typical_processing_days=21,
            validity_months=24
        ),
        "SGP": AuthorizationRequirement(
            material_type="SGP",
            requires_authorization=False,
            ministry=Ministry.COMMERCE,
            required_documents=["Certificat d'origine", "Facture commerciale"],
            typical_processing_days=7,
            validity_months=0
        ),
        "UTG": AuthorizationRequirement(
            material_type="UTG",
            requires_authorization=False,
            ministry=Ministry.COMMERCE,
            required_documents=["Certificat d'origine", "Facture commerciale"],
            typical_processing_days=7,
            validity_months=0
        )
    }
    
    def __init__(self):
        self._authorizations: Dict[str, MaterialAuthorization] = {}
    
    def check_requirements(self, material_type: str) -> Optional[AuthorizationRequirement]:
        """Vérifie les exigences pour un type de matière"""
        return self.REQUIREMENTS.get(material_type.lower())
    
    def requires_authorization(self, material_type: str) -> bool:
        """Vérifie si une matière nécessite une autorisation"""
        req = self.REQUIREMENTS.get(material_type.lower())
        return req.requires_authorization if req else False
    
    def get_required_documents(self, material_type: str) -> List[str]:
        """Récupère la liste des documents requis"""
        req = self.REQUIREMENTS.get(material_type.lower())
        return req.required_documents if req else []
    
    def get_responsible_ministry(self, material_type: str) -> Optional[Ministry]:
        """Récupère le ministère responsable"""
        req = self.REQUIREMENTS.get(material_type.lower())
        return req.ministry if req else None
    
    async def create_authorization_request(
        self,
        material_type: str,
        material_name: str,
        quantity: float,
        intended_use: str,
        company_info: Dict[str, str],
        supplier_info: Dict[str, str]
    ) -> MaterialAuthorization:
        """Crée une nouvelle demande d'autorisation"""
        
        req = self.REQUIREMENTS.get(material_type.lower())
        if not req:
            raise ValueError(f"Unknown material type: {material_type}")
        
        auth_id = f"AUTH-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        authorization = MaterialAuthorization(
            authorization_id=auth_id,
            material_type=material_type,
            material_name=material_name,
            quantity=quantity,
            intended_use=intended_use,
            company_name=company_info["name"],
            company_tax_id=company_info["tax_id"],
            contact_name=company_info["contact_name"],
            contact_email=company_info["contact_email"],
            contact_phone=company_info.get("contact_phone"),
            supplier_id=supplier_info.get("id"),
            supplier_name=supplier_info["name"],
            supplier_country=supplier_info["country"],
            ministry=req.ministry,
            required_documents=req.required_documents.copy()
        )
        
        self._authorizations[auth_id] = authorization
        
        logger.info(f"Created authorization request: {auth_id} for {material_name}")
        
        return authorization
    
    async def submit_document(
        self,
        authorization_id: str,
        document_name: str,
        document_url: str
    ) -> MaterialAuthorization:
        """Soumet un document pour une demande"""
        
        auth = self._authorizations.get(authorization_id)
        if not auth:
            raise ValueError(f"Authorization not found: {authorization_id}")
        
        auth.submitted_documents.append({
            "name": document_name,
            "url": document_url,
            "submitted_at": datetime.now().isoformat()
        })
        
        # Vérifier si tous les documents sont soumis
        submitted_names = [d["name"] for d in auth.submitted_documents]
        all_submitted = all(
            doc in submitted_names for doc in auth.required_documents
        )
        
        if all_submitted and auth.status == AuthorizationStatus.DRAFT:
            auth.status = AuthorizationStatus.PENDING
            auth.notes.append("All required documents submitted")
        
        return auth
    
    async def submit_authorization(
        self,
        authorization_id: str
    ) -> MaterialAuthorization:
        """Soumet officiellement la demande d'autorisation"""
        
        auth = self._authorizations.get(authorization_id)
        if not auth:
            raise ValueError(f"Authorization not found: {authorization_id}")
        
        # Vérifier que tous les documents sont soumis
        submitted_names = [d["name"] for d in auth.submitted_documents]
        missing_docs = [
            doc for doc in auth.required_documents 
            if doc not in submitted_names
        ]
        
        if missing_docs:
            raise ValueError(f"Missing documents: {missing_docs}")
        
        auth.status = AuthorizationStatus.SUBMITTED
        auth.submitted_at = datetime.now()
        auth.notes.append(f"Application submitted to {auth.ministry.value}")
        
        # Générer un numéro de référence
        auth.reference_number = f"REF-{auth.ministry.name[:3]}-{authorization_id[-8:]}"
        
        logger.info(f"Authorization {authorization_id} submitted: {auth.reference_number}")
        
        return auth
    
    async def check_status(
        self,
        authorization_id: str
    ) -> Dict[str, Any]:
        """Vérifie le statut d'une demande"""
        
        auth = self._authorizations.get(authorization_id)
        if not auth:
            raise ValueError(f"Authorization not found: {authorization_id}")
        
        # Simulation du statut (en production: API ministère)
        req = self.REQUIREMENTS.get(auth.material_type.lower())
        
        days_since_submission = 0
        if auth.submitted_at:
            days_since_submission = (datetime.now() - auth.submitted_at).days
        
        estimated_remaining = max(
            0, 
            req.typical_processing_days - days_since_submission
        ) if req else 30
        
        return {
            "authorization_id": authorization_id,
            "reference_number": auth.reference_number,
            "status": auth.status.value,
            "days_since_submission": days_since_submission,
            "estimated_remaining_days": estimated_remaining,
            "ministry": auth.ministry.value,
            "notes": auth.notes
        }
    
    async def approve_authorization(
        self,
        authorization_id: str,
        validity_months: Optional[int] = None
    ) -> MaterialAuthorization:
        """Approuve une demande (simulation ou webhook ministère)"""
        
        auth = self._authorizations.get(authorization_id)
        if not auth:
            raise ValueError(f"Authorization not found: {authorization_id}")
        
        req = self.REQUIREMENTS.get(auth.material_type.lower())
        months = validity_months or (req.validity_months if req else 12)
        
        auth.status = AuthorizationStatus.APPROVED
        auth.approved_at = datetime.now()
        auth.expires_at = datetime.now() + timedelta(days=months * 30)
        auth.notes.append(f"Approved. Valid until {auth.expires_at.date()}")
        
        logger.info(f"Authorization {authorization_id} approved")
        
        return auth
    
    async def reject_authorization(
        self,
        authorization_id: str,
        reason: str
    ) -> MaterialAuthorization:
        """Rejette une demande"""
        
        auth = self._authorizations.get(authorization_id)
        if not auth:
            raise ValueError(f"Authorization not found: {authorization_id}")
        
        auth.status = AuthorizationStatus.REJECTED
        auth.rejection_reason = reason
        auth.notes.append(f"Rejected: {reason}")
        
        logger.info(f"Authorization {authorization_id} rejected: {reason}")
        
        return auth
    
    async def get_authorization(
        self,
        authorization_id: str
    ) -> Optional[MaterialAuthorization]:
        """Récupère une demande d'autorisation"""
        return self._authorizations.get(authorization_id)
    
    async def list_authorizations(
        self,
        status: Optional[AuthorizationStatus] = None,
        material_type: Optional[str] = None
    ) -> List[MaterialAuthorization]:
        """Liste les autorisations avec filtres"""
        
        auths = list(self._authorizations.values())
        
        if status:
            auths = [a for a in auths if a.status == status]
        
        if material_type:
            auths = [
                a for a in auths 
                if a.material_type.lower() == material_type.lower()
            ]
        
        return auths
    
    def validate_import_eligibility(
        self,
        material_type: str,
        supplier_country: str,
        quantity: float
    ) -> Dict[str, Any]:
        """Valide l'éligibilité à l'import"""
        
        req = self.REQUIREMENTS.get(material_type.lower())
        
        result = {
            "material": material_type,
            "quantity": quantity,
            "supplier_country": supplier_country,
            "eligible": True,
            "requirements": []
        }
        
        if not req:
            result["requirements"].append("Standard import procedures apply")
            return result
        
        if req.requires_authorization:
            result["requirements"].append(f"Authorization required from {req.ministry.value}")
            result["requirements"].append(f"Processing time: ~{req.typical_processing_days} days")
            result["requirements"].append(f"Required documents: {', '.join(req.required_documents)}")
        
        if req.special_conditions:
            result["requirements"].extend(req.special_conditions)
        
        return result
