"""
Modèles logistique - AGV, Stocks, Expéditions
"""
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
from pydantic import BaseModel, Field

class AGVStatus(str, Enum):
    IDLE = "idle"
    MOVING = "moving"
    LOADING = "loading"
    UNLOADING = "unloading"
    CHARGING = "charging"
    ERROR = "error"

class AGV(BaseModel):
    """Véhicule Guidé Automatique"""
    agv_id: str
    name: str
    status: AGVStatus = AGVStatus.IDLE
    
    # Position
    current_zone: str
    position_x: float = 0.0
    position_y: float = 0.0
    heading: float = 0.0  # degrés
    
    # Mission
    current_mission: Optional[str] = None
    destination_zone: Optional[str] = None
    payload: Optional[str] = None
    payload_weight: float = 0.0
    
    # État
    battery_level: float = 100.0
    speed: float = 0.0  # m/s
    max_speed: float = 2.0  # m/s
    max_payload: float = 500.0  # kg
    
    # Tracking
    rfid_tag: str = ""
    last_update: datetime = Field(default_factory=datetime.now)

class StockLocation(BaseModel):
    """Emplacement de stock"""
    location_id: str
    zone_id: str
    rack: str
    level: int
    position: int
    
    # Contenu
    material_code: Optional[str] = None
    lot_number: Optional[str] = None
    quantity: float = 0.0
    unit: str = "kg"
    
    # État
    is_empty: bool = True
    is_reserved: bool = False
    reserved_for: Optional[str] = None

class Stock(BaseModel):
    """Gestion des stocks"""
    material_code: str
    material_name: str
    
    # Quantités
    quantity_available: float = 0.0
    quantity_reserved: float = 0.0
    quantity_ordered: float = 0.0
    unit: str = "kg"
    
    # Seuils
    min_stock: float = 100.0
    max_stock: float = 10000.0
    reorder_point: float = 500.0
    
    # Localisation
    locations: List[str] = []  # Liste des location_id
    storage_type: str = "ASRS"  # ASRS, silo, rack
    
    # Traçabilité
    lots: List[Dict[str, Any]] = []
    
    def get_stock_status(self) -> str:
        if self.quantity_available <= 0:
            return "rupture"
        elif self.quantity_available < self.min_stock:
            return "critique"
        elif self.quantity_available < self.reorder_point:
            return "commande"
        else:
            return "ok"

class Shipment(BaseModel):
    """Expédition"""
    shipment_id: str
    order_id: str
    destination: str
    export_market: str  # MENA, Afrique, Europe
    
    # Contenu
    products: List[Dict[str, Any]] = []
    total_weight: float = 0.0
    total_volume: float = 0.0
    
    # Planning
    scheduled_date: datetime
    actual_date: Optional[datetime] = None
    
    # Transport
    transport_mode: str = "road"  # road, sea, air
    carrier: Optional[str] = None
    tracking_number: Optional[str] = None
    
    # État
    status: str = "pending"  # pending, packed, shipped, delivered
    customs_cleared: bool = False
