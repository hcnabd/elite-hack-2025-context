"""
Modèles Pydantic partagés pour Group 4
"""
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field


# ===========================================
# Enums
# ===========================================

class InvestmentCategory(str, Enum):
    """Catégories d'investissement"""
    EQUIPMENT = "equipment"
    INSTALLATION = "installation"
    TRAINING = "training"
    SOFTWARE = "software"
    INFRASTRUCTURE = "infrastructure"
    OTHER = "other"


class CatalogFormat(str, Enum):
    """Formats de sortie catalogue"""
    HTML = "html"
    PDF = "pdf"
    EXCEL = "excel"
    JSON = "json"
    WEB = "web"  # Export web interactif


class ForecastMethod(str, Enum):
    """Méthodes de prévision"""
    LINEAR = "linear"
    EXPONENTIAL = "exponential"
    AI_ASSISTED = "ai_assisted"
    MONTE_CARLO = "monte_carlo"


# ===========================================
# Business Plan Models
# ===========================================

class InvestmentItem(BaseModel):
    """Élément d'investissement détaillé"""
    category: InvestmentCategory
    name: str
    amount: float
    description: str = ""
    depreciation_years: int = 5
    residual_value: float = 0.0


class OperatingCostItem(BaseModel):
    """Élément de coût opérationnel"""
    name: str
    annual_amount: float
    growth_rate: float = 0.02  # Taux de croissance annuel
    category: str = "general"


class RevenueStream(BaseModel):
    """Flux de revenus"""
    name: str
    initial_amount: float
    growth_rates: List[float] = Field(default_factory=lambda: [0.15, 0.12, 0.10, 0.08, 0.05])
    probability: float = 1.0  # Pour Monte Carlo


class FinancialParameters(BaseModel):
    """Paramètres financiers"""
    discount_rate: float = 0.08
    tax_rate: float = 0.25
    inflation_rate: float = 0.02
    working_capital_ratio: float = 0.10
    depreciation_method: str = "linear"  # linear, declining


class BusinessPlanRequest(BaseModel):
    """Requête de génération Business Plan"""
    project_name: str
    company_name: str = "RIBIF Industries"
    
    # Investissements (simple ou détaillé)
    investments: Dict[str, float] = Field(
        default_factory=lambda: {
            "equipment": 500000,
            "installation": 50000,
            "training": 20000,
            "software": 30000
        }
    )
    detailed_investments: Optional[List[InvestmentItem]] = None
    
    # Revenus projetés
    revenue_projections: List[float] = Field(
        default_factory=lambda: [200000, 350000, 500000, 650000, 800000]
    )
    revenue_streams: Optional[List[RevenueStream]] = None
    
    # Coûts opérationnels
    operating_costs: Dict[str, float] = Field(
        default_factory=lambda: {
            "salaries": 150000,
            "maintenance": 25000,
            "energy": 15000,
            "materials": 50000,
            "other": 10000
        }
    )
    detailed_costs: Optional[List[OperatingCostItem]] = None
    
    # Paramètres financiers
    financial_params: FinancialParameters = Field(default_factory=FinancialParameters)
    
    # Options AI
    use_ai_forecasting: bool = False
    forecast_method: ForecastMethod = ForecastMethod.LINEAR
    
    # Données ANDI/AAPI
    andi_aapi_data: Optional[Dict[str, Any]] = None
    
    @property
    def discount_rate(self) -> float:
        return self.financial_params.discount_rate
    
    @property
    def tax_rate(self) -> float:
        return self.financial_params.tax_rate
    
    @property
    def depreciation_years(self) -> int:
        return 5  # Default


class AIForecastRequest(BaseModel):
    """Requête de prévision AI"""
    historical_data: Optional[List[float]] = None
    industry_sector: str = "manufacturing"
    market_conditions: str = "stable"  # stable, growing, declining
    risk_factors: List[str] = Field(default_factory=list)
    projection_years: int = 5


class BusinessPlanResult(BaseModel):
    """Résultat d'analyse Business Plan"""
    npv: float
    irr: float
    payback_period: float
    profitability_index: float
    breakeven_year: int
    total_investment: float
    cumulative_cash_flows: List[float]
    recommendation: str
    confidence_score: float = 1.0


# ===========================================
# Catalogue Models
# ===========================================

class ProductSpecification(BaseModel):
    """Spécification produit"""
    key: str
    value: str
    unit: Optional[str] = None


class ProductEntry(BaseModel):
    """Entrée produit pour le catalogue"""
    sku: str
    name: str
    category: str
    description: str = ""
    price: float
    currency: str = "EUR"
    unit: str = "pièce"
    lead_time_days: int = 7
    min_order_qty: int = 1
    max_order_qty: Optional[int] = None
    specifications: Dict[str, Any] = Field(default_factory=dict)
    image_url: Optional[str] = None
    datasheet_url: Optional[str] = None
    certifications: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    in_stock: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convertit en dictionnaire"""
        return self.model_dump()


class CatalogStyle(BaseModel):
    """Style du catalogue"""
    primary_color: str = "#1a237e"
    secondary_color: str = "#283593"
    accent_color: str = "#2e7d32"
    font_family: str = "Segoe UI, Arial, sans-serif"
    logo_url: Optional[str] = None
    header_image_url: Optional[str] = None


class CatalogRequest(BaseModel):
    """Requête de génération de catalogue"""
    catalog_name: str
    products: List[ProductEntry]
    format: CatalogFormat = CatalogFormat.HTML
    include_prices: bool = True
    include_specs: bool = True
    include_images: bool = True
    company_logo_url: Optional[str] = None
    style: CatalogStyle = Field(default_factory=CatalogStyle)
    
    # Options CraftMyPDF
    use_craftmypdf: bool = False
    craftmypdf_template_id: Optional[str] = None
    
    # Options export
    group_by_category: bool = True
    sort_by: str = "name"  # name, sku, price, category


# ===========================================
# Result Models
# ===========================================

class GenerationResult(BaseModel):
    """Résultat de génération"""
    filename: str
    filepath: str
    format: str
    size_bytes: int
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    metadata: Dict[str, Any] = Field(default_factory=dict)
    download_url: Optional[str] = None
    preview_url: Optional[str] = None


class ErrorResponse(BaseModel):
    """Réponse d'erreur"""
    error: str
    detail: str
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
