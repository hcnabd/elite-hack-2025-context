"""
API FastAPI - CERVEAU DIGITAL ALLO MAISON 5.0
Endpoints REST pour toutes les fonctions du cerveau
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, List, Optional, Any
from datetime import datetime
import asyncio
from loguru import logger

from config import (
    SYSTEM_NAME, OPENAI_API_KEY, OPENAI_MODEL, FACTORY_ZONES, MATERIALS, PROCESSES, 
    ATEX_TEMP_MAX, ATEX_PRESSURE_MAX, VIBRATION_ALERT_THRESHOLD, TCO_LIFETIME_YEARS, 
    ENERGY_COST_PER_KWH, DATABASE_URL, MQTT_BROKER, MQTT_PORT, MQTT_TOPIC_PREFIX, DEBUG,
    VERSION, AUTONOMY_LEVEL
)
from core import get_decision_engine, get_orchestrator
from twin import get_twin_engine, get_maintenance_engine
from optimization import get_tco_calculator, get_scheduler, get_energy_optimizer
from security import get_atex_monitor, get_cyber_monitor, get_compliance_manager

# ============================================
# App FastAPI
# ============================================
app = FastAPI(
    title="CERVEAU DIGITAL ALLO MAISON 5.0",
    description="Système autonome de pilotage industriel - Industrie 5.0",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================
# Modèles Pydantic pour les requêtes
# ============================================
class ProductSpecsRequest(BaseModel):
    application: str
    dimensions: Optional[Dict[str, Any]] = {}
    quantity: int = 1000
    geometry: Optional[str] = None
    properties: Optional[Dict[str, Any]] = {}

class ConstraintsRequest(BaseModel):
    max_cost: Optional[float] = None
    max_delay_days: Optional[int] = None
    recycled_required: bool = False
    export_market: Optional[str] = None

class DecisionRequest(BaseModel):
    specs: ProductSpecsRequest
    constraints: Optional[ConstraintsRequest] = None

class OrderRequest(BaseModel):
    order_id: str
    customer: str
    product_name: str
    product_code: str
    quantity: int
    due_date: str
    priority: int = 3
    material_code: str
    material_quantity_kg: float
    process_code: str

class TCORequest(BaseModel):
    machine_id: str
    usage_hours_per_year: float = 6000
    maintenance_cost_per_year: float = 5000
    acquisition_cost: float = 100000

class ScheduleRequest(BaseModel):
    order_ids: List[str]
    objective: str = "time"  # time, cost, energy

class SimulationRequest(BaseModel):
    scenario: str = "normal"  # normal, peak, failure, maintenance
    duration_hours: float = 24

# ============================================
# Endpoints Santé
# ============================================
@app.get("/health")
async def health_check():
    """Vérification santé du service"""
    return {
        "status": "healthy",
        "service": SYSTEM_NAME,
        "version": VERSION,
        "timestamp": datetime.now().isoformat(),
        "autonomy_level": f"{AUTONOMY_LEVEL * 100}%"
    }

@app.get("/")
async def root():
    """Page d'accueil API"""
    return {
        "name": SYSTEM_NAME,
        "description": "Système autonome de pilotage industriel Industrie 5.0",
        "version": VERSION,
        "docs": "/docs",
        "endpoints": {
            "decision": "/api/decision",
            "twin": "/api/twin",
            "maintenance": "/api/maintenance",
            "optimization": "/api/optimization",
            "security": "/api/security"
        }
    }

# ============================================
# Endpoints Décision IA
# ============================================
@app.post("/api/decision/material-process")
async def decide_material_process(request: DecisionRequest):
    """
    Décision automatique matière + process
    Autonome à 99%, validation CEO pour stratégique uniquement
    """
    engine = get_decision_engine()
    
    specs = request.specs.dict()
    constraints = request.constraints.dict() if request.constraints else {}
    
    decision = await engine.decide_material_process(specs, constraints)
    
    # Logger pour conformité
    compliance = get_compliance_manager()
    compliance.log_decision("material_process", decision)
    
    return {
        "status": "success",
        "decision": decision,
        "autonomous": not decision.get("requires_ceo_validation", False)
    }

@app.get("/api/decision/materials")
async def list_materials():
    """Liste des matériaux disponibles"""
    return {"materials": MATERIALS}

@app.get("/api/decision/processes")
async def list_processes():
    """Liste des process disponibles"""
    return {"processes": PROCESSES}

# ============================================
# Endpoints Digital Twin
# ============================================
@app.get("/api/twin/state")
async def get_factory_state():
    """État complet du jumeau numérique"""
    twin = get_twin_engine()
    twin.update_simulation(1.0)
    return twin.get_factory_state()

@app.get("/api/twin/kpis")
async def get_kpis():
    """KPIs temps réel (OEE, TRS, etc.)"""
    twin = get_twin_engine()
    return {"kpis": twin.calculate_kpis()}

@app.get("/api/twin/machines")
async def get_machines():
    """Liste des machines"""
    twin = get_twin_engine()
    return {
        "machines": [m.dict() for m in twin.machines.values()]
    }

@app.get("/api/twin/machines/{machine_id}")
async def get_machine_detail(machine_id: str):
    """Détail d'une machine"""
    twin = get_twin_engine()
    detail = twin.get_machine_detail(machine_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Machine non trouvée")
    return detail

@app.get("/api/twin/zones")
async def get_zones():
    """Liste des zones usine"""
    twin = get_twin_engine()
    return {
        "zones": [z.dict() for z in twin.zones.values()]
    }

@app.post("/api/twin/simulate")
async def run_simulation(request: SimulationRequest):
    """Lance une simulation prédictive"""
    twin = get_twin_engine()
    results = twin.run_simulation_scenario(
        request.scenario, 
        request.duration_hours
    )
    return {
        "scenario": request.scenario,
        "duration_hours": request.duration_hours,
        "results": results
    }

# ============================================
# Endpoints Maintenance Prédictive
# ============================================
@app.get("/api/maintenance/predict/{machine_id}")
async def predict_failure(machine_id: str):
    """Prédiction risque de panne"""
    twin = get_twin_engine()
    maintenance = get_maintenance_engine()
    
    machine = twin.machines.get(machine_id)
    if not machine:
        raise HTTPException(status_code=404, detail="Machine non trouvée")
    
    prediction = maintenance.predict_failure_risk(machine)
    return prediction

@app.get("/api/maintenance/schedule")
async def get_maintenance_schedule():
    """Planning maintenance optimisé"""
    twin = get_twin_engine()
    maintenance = get_maintenance_engine()
    
    machines = list(twin.machines.values())
    schedule = maintenance.plan_maintenance_schedule(machines, horizon_days=30)
    
    return {
        "horizon_days": 30,
        "schedule": schedule,
        "total_interventions": len(schedule)
    }

@app.get("/api/maintenance/all-predictions")
async def get_all_predictions():
    """Prédictions pour toutes les machines"""
    twin = get_twin_engine()
    maintenance = get_maintenance_engine()
    
    predictions = []
    for machine in twin.machines.values():
        pred = maintenance.predict_failure_risk(machine)
        predictions.append(pred)
    
    # Trier par risque
    predictions.sort(key=lambda x: x["risk_score"], reverse=True)
    
    return {
        "predictions": predictions,
        "machines_at_risk": len([p for p in predictions if p["risk_level"] in ["critical", "high"]])
    }

# ============================================
# Endpoints Optimisation
# ============================================
@app.post("/api/optimization/tco")
async def calculate_tco(request: TCORequest):
    """Calcul TCO d'une machine"""
    twin = get_twin_engine()
    tco_calc = get_tco_calculator()
    
    machine = twin.machines.get(request.machine_id)
    if not machine:
        raise HTTPException(status_code=404, detail="Machine non trouvée")
    
    result = tco_calc.calculate_tco(
        machine,
        request.usage_hours_per_year,
        request.maintenance_cost_per_year,
        request.acquisition_cost
    )
    return result

@app.get("/api/optimization/energy")
async def analyze_energy():
    """Analyse consommation énergétique"""
    twin = get_twin_engine()
    energy = get_energy_optimizer()
    
    analysis = energy.analyze_consumption(twin.machines)
    return analysis

@app.post("/api/optimization/schedule")
async def optimize_schedule(request: ScheduleRequest):
    """Optimisation ordonnancement"""
    twin = get_twin_engine()
    scheduler = get_scheduler()
    
    # Pour la démo, créer des ordres fictifs
    from models.orders import ProductionOrder, MaterialSpec, ProcessSpec
    
    orders = []
    for i, order_id in enumerate(request.order_ids):
        order = ProductionOrder(
            order_id=order_id,
            customer=f"Client_{i}",
            product_name=f"Produit_{i}",
            product_code=f"P{i:03d}",
            quantity=100 * (i + 1),
            due_date=datetime.now(),
            priority=i % 5 + 1,
            material_spec=MaterialSpec(material_code="PP", quantity_kg=50),
            process_spec=ProcessSpec(process_code="INJ")
        )
        orders.append(order)
    
    result = scheduler.optimize_schedule(orders, twin.machines, request.objective)
    return result

# ============================================
# Endpoints Sécurité
# ============================================
@app.get("/api/security/atex/status")
async def get_atex_status():
    """Statut zones ATEX"""
    twin = get_twin_engine()
    atex = get_atex_monitor()
    atex.register_atex_zones(twin.zones)
    
    results = []
    for zone in twin.zones.values():
        if zone.is_atex:
            sensors = [s for s in twin.sensors.values() if s.zone_id == zone.zone_id]
            check = atex.check_zone(zone, sensors)
            results.append(check)
    
    return {
        "atex_zones": len(results),
        "zones_safe": len([r for r in results if r["safe"]]),
        "zones_violation": len([r for r in results if not r["safe"]]),
        "details": results
    }

@app.get("/api/security/cyber/report")
async def get_security_report():
    """Rapport cybersécurité"""
    cyber = get_cyber_monitor()
    return cyber.get_security_report()

@app.get("/api/security/compliance")
async def get_compliance_report():
    """Rapport conformité RC/ANDI/AAPI"""
    compliance = get_compliance_manager()
    return compliance.generate_compliance_report()

@app.get("/api/security/alerts")
async def get_alerts():
    """Alertes actives"""
    twin = get_twin_engine()
    return {
        "alerts": [a.dict() for a in twin.alerts if not a.resolved],
        "total_active": len([a for a in twin.alerts if not a.resolved])
    }

# ============================================
# Endpoints Production
# ============================================
@app.get("/api/production/status")
async def get_production_status():
    """Statut global production"""
    orchestrator = get_orchestrator()
    return orchestrator.get_production_status()

@app.get("/api/production/agv")
async def get_agv_fleet():
    """Statut flotte AGV"""
    orchestrator = get_orchestrator()
    return {
        "agv_fleet": orchestrator.get_agv_status()
    }

# ============================================
# Fonction pour lancer l'API
# ============================================
def run_api():
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8502)

if __name__ == "__main__":
    run_api()
