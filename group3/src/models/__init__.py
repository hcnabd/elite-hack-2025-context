"""
===========================================
Modèles de données - Groupe 3
===========================================
"""

from .supplier import (
    Supplier,
    SupplierCategory,
    SupplierStatus,
    SupplierContact,
    SupplierCertification,
    SupplierRating
)

from .rfq import (
    RFQRequest,
    RFQResponse,
    RFQStatus,
    RFQItem,
    RFQQuote
)

from .negotiation import (
    NegotiationRequest,
    NegotiationResult,
    NegotiationMessage,
    NegotiationMode,
    NegotiationStatus,
    NegotiationStrategy
)

from .sourcing import (
    SourcingRequest,
    SourcingResult,
    SourcingFilter,
    MaterialType
)

__all__ = [
    # Supplier
    "Supplier",
    "SupplierCategory",
    "SupplierStatus",
    "SupplierContact",
    "SupplierCertification",
    "SupplierRating",
    # RFQ
    "RFQRequest",
    "RFQResponse",
    "RFQStatus",
    "RFQItem",
    "RFQQuote",
    # Negotiation
    "NegotiationRequest",
    "NegotiationResult",
    "NegotiationMessage",
    "NegotiationMode",
    "NegotiationStatus",
    "NegotiationStrategy",
    # Sourcing
    "SourcingRequest",
    "SourcingResult",
    "SourcingFilter",
    "MaterialType"
]
