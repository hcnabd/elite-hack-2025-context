"""
Modèles de l'usine - Machines, Zones, Capteurs
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum
from pydantic import BaseModel, Field
import random

class MachineStatus(str, Enum):
    RUNNING = "running"
    IDLE = "idle"
    MAINTENANCE = "maintenance"
    ERROR = "error"
    SETUP = "setup"

class ZoneType(str, Enum):
    PRODUCTION = "production"
    STORAGE = "storage"
    LOGISTICS = "logistics"
    ATEX = "atex"

class Machine(BaseModel):
    """Représentation d'une machine industrielle"""
    machine_id: str
    name: str
    zone_id: str
    process_type: str  # INJ, EXT, THF, PNT, RCY
    capacity_per_hour: float = 100.0
    status: MachineStatus = MachineStatus.IDLE
    health_score: float = 100.0
    uptime_hours: float = 0.0
    production_count: int = 0
    last_maintenance: datetime = Field(default_factory=datetime.now)
    
    # Données capteurs temps réel
    temperature: float = 45.0
    vibration: float = 2.0
    pressure: float = 1.0
    energy_consumption: float = 50.0
    
    # Specs machine
    tonnage: Optional[int] = None  # Pour presses injection
    screw_diameter: Optional[int] = None  # Pour extrudeuses
    
    def update_sensors(self, delta_hours: float = 0.1):
        """Mise à jour des capteurs (simulation)"""
        if self.status == MachineStatus.RUNNING:
            self.uptime_hours += delta_hours
            self.production_count += int(self.capacity_per_hour * delta_hours * random.uniform(0.85, 1.0))
            
            # Dégradation progressive
            self.health_score = max(0, self.health_score - random.uniform(0.01, 0.03))
            self.temperature += random.uniform(-0.3, 0.8)
            self.vibration += random.uniform(-0.05, 0.15)
            self.energy_consumption = 50 + random.uniform(-5, 15)
            
            # Limites physiques
            self.temperature = max(20, min(120, self.temperature))
            self.vibration = max(0, min(20, self.vibration))
    
    def reset_after_maintenance(self):
        """Reset après maintenance"""
        self.health_score = 100.0
        self.temperature = 45.0
        self.vibration = 2.0
        self.last_maintenance = datetime.now()
        self.status = MachineStatus.IDLE

class ProductionLine(BaseModel):
    """Ligne de production complète"""
    line_id: str
    name: str
    machines: List[str]  # Liste des machine_id
    current_product: Optional[str] = None
    takt_time: float = 60.0  # secondes
    oee: float = 85.0  # %
    
class Zone(BaseModel):
    """Zone de l'usine"""
    zone_id: str
    name: str
    zone_type: ZoneType
    is_atex: bool = False
    machines: List[str] = []
    max_capacity: int = 100
    current_occupancy: int = 0
    temperature_ambient: float = 22.0
    humidity: float = 45.0

class Sensor(BaseModel):
    """Capteur IoT"""
    sensor_id: str
    sensor_type: str  # temperature, vibration, pressure, flow, level
    machine_id: Optional[str] = None
    zone_id: str
    value: float = 0.0
    unit: str = ""
    timestamp: datetime = Field(default_factory=datetime.now)
    is_critical: bool = False
    threshold_min: Optional[float] = None
    threshold_max: Optional[float] = None
    
    def check_threshold(self) -> Optional[str]:
        """Vérifie les seuils et retourne alerte si dépassement"""
        if self.threshold_max and self.value > self.threshold_max:
            return f"ALERT: {self.sensor_type} above max ({self.value} > {self.threshold_max})"
        if self.threshold_min and self.value < self.threshold_min:
            return f"ALERT: {self.sensor_type} below min ({self.value} < {self.threshold_min})"
        return None
