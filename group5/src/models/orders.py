"""
Modèles de commandes et spécifications
"""
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
from pydantic import BaseModel, Field

class OrderStatus(str, Enum):
    PENDING = "pending"
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class MaterialSpec(BaseModel):
    """Spécification matière"""
    material_code: str  # PU, POLYUREA, EPOXY, PP, PE, SBR, EPDM, UTG
    grade: str = "standard"
    quantity_kg: float
    color: Optional[str] = None
    additives: List[str] = []
    recycled_content: float = 0.0  # % de contenu recyclé
    
    # Propriétés requises
    density: Optional[float] = None
    tensile_strength: Optional[float] = None
    shore_hardness: Optional[str] = None
    temperature_resistance: Optional[float] = None

class ProcessSpec(BaseModel):
    """Spécification process"""
    process_code: str  # INJ, EXT, THF, PNT, RCY
    machine_requirements: Dict[str, Any] = {}
    
    # Paramètres injection
    injection_pressure: Optional[float] = None  # bar
    melt_temperature: Optional[float] = None  # °C
    mold_temperature: Optional[float] = None  # °C
    cycle_time: Optional[float] = None  # secondes
    
    # Paramètres extrusion
    screw_speed: Optional[float] = None  # RPM
    die_temperature: Optional[float] = None  # °C
    line_speed: Optional[float] = None  # m/min
    
    # Paramètres thermoformage
    heating_time: Optional[float] = None  # secondes
    forming_pressure: Optional[float] = None  # bar

class ProductionOrder(BaseModel):
    """Ordre de production"""
    order_id: str
    customer: str
    product_name: str
    product_code: str
    quantity: int
    unit: str = "pcs"
    
    due_date: datetime
    priority: int = 1  # 1=urgent, 5=normal
    status: OrderStatus = OrderStatus.PENDING
    
    material_spec: MaterialSpec
    process_spec: ProcessSpec
    
    # Affectation
    assigned_line: Optional[str] = None
    assigned_machines: List[str] = []
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    
    # Suivi
    actual_start: Optional[datetime] = None
    actual_end: Optional[datetime] = None
    produced_quantity: int = 0
    scrap_quantity: int = 0
    
    # Destination export
    export_market: Optional[str] = None  # MENA, Afrique, Europe
    
    def get_completion_rate(self) -> float:
        if self.quantity == 0:
            return 0.0
        return (self.produced_quantity / self.quantity) * 100
