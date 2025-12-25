"""
Core IA - Orchestration production et logistique
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from loguru import logger
import asyncio

from models.orders import ProductionOrder, OrderStatus
from models.logistics import AGV, Stock, AGVStatus
from config import SYSTEM_NAME, OPENAI_API_KEY, OPENAI_MODEL, FACTORY_ZONES, MATERIALS, PROCESSES, ATEX_TEMP_MAX, ATEX_PRESSURE_MAX, VIBRATION_ALERT_THRESHOLD, TCO_LIFETIME_YEARS, ENERGY_COST_PER_KWH, DATABASE_URL, MQTT_BROKER, MQTT_PORT, MQTT_TOPIC_PREFIX, DEBUG

class ProductionOrchestrator:
    """
    Pilotage automatique production & logistique
    - Intégration MES, APS, WMS
    - Contrôle AGV/AMR
    - Gestion flux tirés avec buffers intelligents
    """
    
    def __init__(self):
        self.active_orders: Dict[str, ProductionOrder] = {}
        self.agv_fleet: Dict[str, AGV] = {}
        self.stock_levels: Dict[str, Stock] = {}
        self.production_queue: List[str] = []
        
        # Buffers intelligents
        self.buffers = {
            "raw_material": {"capacity": 1000, "current": 500, "min": 100},
            "wip": {"capacity": 500, "current": 200, "min": 50},
            "finished": {"capacity": 2000, "current": 800, "min": 200}
        }
        
        self._initialize_simulation()
    
    def _initialize_simulation(self):
        """Initialise les données de simulation"""
        # Flotte AGV
        for i in range(1, 6):
            agv_id = f"AGV-{i:03d}"
            self.agv_fleet[agv_id] = AGV(
                agv_id=agv_id,
                name=f"AGV {i}",
                current_zone="Z8",
                battery_level=80 + i * 4
            )
        
        # Stocks matières
        for mat in MATERIALS:
            code = mat["code"]
            self.stock_levels[code] = Stock(
                material_code=code,
                material_name=mat["name"],
                quantity_available=1000 + hash(code) % 5000,
                min_stock=100,
                reorder_point=500
            )
    
    async def process_order(self, order: ProductionOrder) -> Dict[str, Any]:
        """
        Traite un ordre de production de bout en bout
        """
        logger.info(f"Traitement ordre {order.order_id}")
        
        steps = []
        
        # 1. Vérifier stock matière
        material_check = await self._check_material_availability(order)
        steps.append(material_check)
        
        if not material_check["available"]:
            return {
                "order_id": order.order_id,
                "status": "blocked",
                "reason": "Matière insuffisante",
                "steps": steps
            }
        
        # 2. Réserver matière
        reservation = await self._reserve_material(order)
        steps.append(reservation)
        
        # 3. Planifier production
        schedule = await self._schedule_production(order)
        steps.append(schedule)
        
        # 4. Dispatcher AGV pour approvisionnement
        agv_mission = await self._dispatch_agv_for_material(order)
        steps.append(agv_mission)
        
        # 5. Mettre à jour statut
        order.status = OrderStatus.SCHEDULED
        self.active_orders[order.order_id] = order
        
        return {
            "order_id": order.order_id,
            "status": "scheduled",
            "scheduled_start": schedule.get("start_time"),
            "estimated_completion": schedule.get("end_time"),
            "steps": steps
        }
    
    async def _check_material_availability(self, order: ProductionOrder) -> Dict:
        """Vérifie disponibilité matière"""
        material_code = order.material_spec.material_code
        required_qty = order.material_spec.quantity_kg
        
        stock = self.stock_levels.get(material_code)
        if not stock:
            return {"step": "material_check", "available": False, "reason": "Matière non gérée"}
        
        available = stock.quantity_available - stock.quantity_reserved
        
        return {
            "step": "material_check",
            "material": material_code,
            "required": required_qty,
            "available": available >= required_qty,
            "stock_available": available,
            "stock_status": stock.get_stock_status()
        }
    
    async def _reserve_material(self, order: ProductionOrder) -> Dict:
        """Réserve la matière pour l'ordre"""
        material_code = order.material_spec.material_code
        qty = order.material_spec.quantity_kg
        
        stock = self.stock_levels.get(material_code)
        if stock:
            stock.quantity_reserved += qty
        
        return {
            "step": "material_reservation",
            "material": material_code,
            "quantity_reserved": qty,
            "reservation_id": f"RES-{order.order_id}"
        }
    
    async def _schedule_production(self, order: ProductionOrder) -> Dict:
        """Planifie la production"""
        # Estimation basique
        cycle_time = 45  # secondes par pièce
        total_time_hours = (order.quantity * cycle_time) / 3600
        
        start_time = datetime.now() + timedelta(hours=1)
        end_time = start_time + timedelta(hours=total_time_hours)
        
        order.scheduled_start = start_time
        order.scheduled_end = end_time
        
        return {
            "step": "scheduling",
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "duration_hours": round(total_time_hours, 1),
            "assigned_line": order.assigned_line
        }
    
    async def _dispatch_agv_for_material(self, order: ProductionOrder) -> Dict:
        """Dispatch un AGV pour l'approvisionnement"""
        # Trouver un AGV disponible
        available_agv = None
        for agv in self.agv_fleet.values():
            if agv.status == AGVStatus.IDLE and agv.battery_level > 20:
                available_agv = agv
                break
        
        if not available_agv:
            return {
                "step": "agv_dispatch",
                "success": False,
                "reason": "Aucun AGV disponible"
            }
        
        # Créer mission
        available_agv.status = AGVStatus.MOVING
        available_agv.current_mission = f"SUPPLY-{order.order_id}"
        available_agv.destination_zone = order.assigned_machines[0] if order.assigned_machines else "Z1"
        available_agv.payload = order.material_spec.material_code
        
        return {
            "step": "agv_dispatch",
            "success": True,
            "agv_id": available_agv.agv_id,
            "mission": available_agv.current_mission,
            "destination": available_agv.destination_zone
        }
    
    def get_production_status(self) -> Dict[str, Any]:
        """Statut global production"""
        return {
            "active_orders": len(self.active_orders),
            "orders_pending": sum(1 for o in self.active_orders.values() if o.status == OrderStatus.PENDING),
            "orders_in_progress": sum(1 for o in self.active_orders.values() if o.status == OrderStatus.IN_PROGRESS),
            "agv_available": sum(1 for a in self.agv_fleet.values() if a.status == AGVStatus.IDLE),
            "agv_total": len(self.agv_fleet),
            "buffers": self.buffers
        }
    
    def get_agv_status(self) -> List[Dict]:
        """Statut de la flotte AGV"""
        return [
            {
                "agv_id": agv.agv_id,
                "name": agv.name,
                "status": agv.status.value,
                "zone": agv.current_zone,
                "mission": agv.current_mission,
                "battery": agv.battery_level
            }
            for agv in self.agv_fleet.values()
        ]


# Singleton
_orchestrator = None

def get_orchestrator() -> ProductionOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = ProductionOrchestrator()
    return _orchestrator
