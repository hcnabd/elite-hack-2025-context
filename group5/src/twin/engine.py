"""
Digital Twin - Jumeau numérique de l'usine ALLO MAISON
Simulation temps réel avec prédictions
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import random
import math
from loguru import logger

from models.factory import Machine, Zone, Sensor, MachineStatus, ZoneType
from models.alerts import Alert, AlertType, AlertSeverity
from config import SYSTEM_NAME, OPENAI_API_KEY, OPENAI_MODEL, FACTORY_ZONES, MATERIALS, PROCESSES, ATEX_TEMP_MAX, ATEX_PRESSURE_MAX, VIBRATION_ALERT_THRESHOLD, TCO_LIFETIME_YEARS, ENERGY_COST_PER_KWH, DATABASE_URL, MQTT_BROKER, MQTT_PORT, MQTT_TOPIC_PREFIX, DEBUG

class DigitalTwinEngine:
    """
    Jumeau numérique de l'usine ALLO MAISON
    - Réplique virtuelle temps réel
    - Simulations prédictives
    - Zones ATEX, hauteurs XXL
    """
    
    def __init__(self):
        self.machines: Dict[str, Machine] = {}
        self.zones: Dict[str, Zone] = {}
        self.sensors: Dict[str, Sensor] = {}
        self.alerts: List[Alert] = []
        self.simulation_time = datetime.now()
        self.time_factor = 1.0  # 1.0 = temps réel
        
        self._initialize_factory()
        logger.info("Digital Twin initialisé - Usine ALLO MAISON")
    
    def _initialize_factory(self):
        """Initialise la structure de l'usine"""
        
        # Créer les zones
        for zone_config in FACTORY_ZONES:
            zone = Zone(
                zone_id=zone_config["id"],
                name=zone_config["name"],
                zone_type=ZoneType.ATEX if zone_config.get("atex") else ZoneType.PRODUCTION,
                is_atex=zone_config.get("atex", False)
            )
            self.zones[zone.zone_id] = zone
        
        # Machines par zone
        machine_configs = [
            # Zone Injection
            {"id": "INJ-100T-01", "name": "Presse 100T #1", "zone": "Z1", "process": "INJ", "capacity": 80, "tonnage": 100},
            {"id": "INJ-250T-01", "name": "Presse 250T #1", "zone": "Z1", "process": "INJ", "capacity": 70, "tonnage": 250},
            {"id": "INJ-500T-01", "name": "Presse 500T #1", "zone": "Z1", "process": "INJ", "capacity": 60, "tonnage": 500},
            {"id": "INJ-1000T-01", "name": "Presse 1000T #1", "zone": "Z1", "process": "INJ", "capacity": 50, "tonnage": 1000},
            {"id": "INJ-2500T-01", "name": "Presse 2500T #1", "zone": "Z1", "process": "INJ", "capacity": 40, "tonnage": 2500},
            {"id": "INJ-5000T-01", "name": "Presse 5000T #1", "zone": "Z1", "process": "INJ", "capacity": 30, "tonnage": 5000},
            
            # Zone Extrusion
            {"id": "EXT-45-01", "name": "Extrudeuse 45mm", "zone": "Z2", "process": "EXT", "capacity": 100, "screw": 45},
            {"id": "EXT-90-01", "name": "Extrudeuse 90mm", "zone": "Z2", "process": "EXT", "capacity": 200, "screw": 90},
            {"id": "EXT-120-01", "name": "Extrudeuse 120mm", "zone": "Z2", "process": "EXT", "capacity": 300, "screw": 120},
            
            # Zone Thermoformage
            {"id": "THF-2000-01", "name": "Thermoformeuse 2000", "zone": "Z3", "process": "THF", "capacity": 150},
            {"id": "THF-3000-01", "name": "Thermoformeuse 3000", "zone": "Z3", "process": "THF", "capacity": 200},
            
            # Zone Peinture (ATEX)
            {"id": "PNT-KUKA-01", "name": "Robot Peinture KUKA #1", "zone": "Z4", "process": "PNT", "capacity": 50},
            {"id": "PNT-KUKA-02", "name": "Robot Peinture KUKA #2", "zone": "Z4", "process": "PNT", "capacity": 50},
            
            # Zone Recyclage
            {"id": "RCY-GRIND-01", "name": "Broyeur", "zone": "Z6", "process": "RCY", "capacity": 500},
            {"id": "RCY-WASH-01", "name": "Ligne lavage", "zone": "Z6", "process": "RCY", "capacity": 400},
            {"id": "RCY-PELLET-01", "name": "Granulateur", "zone": "Z6", "process": "RCY", "capacity": 300},
            
            # Zone Verre UTG
            {"id": "UTG-CUT-01", "name": "Découpe laser UTG", "zone": "Z7", "process": "UTG", "capacity": 20},
            {"id": "UTG-TREAT-01", "name": "Traitement chimique", "zone": "Z7", "process": "UTG", "capacity": 15},
        ]
        
        for cfg in machine_configs:
            machine = Machine(
                machine_id=cfg["id"],
                name=cfg["name"],
                zone_id=cfg["zone"],
                process_type=cfg["process"],
                capacity_per_hour=cfg["capacity"],
                tonnage=cfg.get("tonnage"),
                screw_diameter=cfg.get("screw")
            )
            
            # État initial aléatoire réaliste
            machine.status = random.choice([MachineStatus.RUNNING, MachineStatus.RUNNING, MachineStatus.RUNNING, MachineStatus.IDLE])
            machine.health_score = 75 + random.uniform(0, 25)
            machine.temperature = 40 + random.uniform(0, 20)
            machine.vibration = 1.5 + random.uniform(0, 2)
            machine.uptime_hours = random.uniform(100, 5000)
            machine.last_maintenance = datetime.now() - timedelta(days=random.randint(1, 45))
            
            self.machines[machine.machine_id] = machine
            self.zones[cfg["zone"]].machines.append(machine.machine_id)
        
        # Créer capteurs
        self._create_sensors()
    
    def _create_sensors(self):
        """Crée les capteurs IoT"""
        sensor_id = 0
        
        for machine in self.machines.values():
            # Capteurs par machine
            for sensor_type in ["temperature", "vibration", "pressure", "energy"]:
                sensor_id += 1
                sensor = Sensor(
                    sensor_id=f"SENS-{sensor_id:04d}",
                    sensor_type=sensor_type,
                    machine_id=machine.machine_id,
                    zone_id=machine.zone_id,
                    unit=self._get_sensor_unit(sensor_type)
                )
                
                # Seuils
                if sensor_type == "temperature":
                    sensor.threshold_max = ATEX_TEMP_MAX if self.zones[machine.zone_id].is_atex else 95
                elif sensor_type == "vibration":
                    sensor.threshold_max = VIBRATION_ALERT_THRESHOLD
                elif sensor_type == "pressure":
                    sensor.threshold_max = ATEX_PRESSURE_MAX
                
                self.sensors[sensor.sensor_id] = sensor
    
    def _get_sensor_unit(self, sensor_type: str) -> str:
        """Retourne l'unité du capteur"""
        units = {
            "temperature": "°C",
            "vibration": "mm/s",
            "pressure": "bar",
            "energy": "kW",
            "flow": "L/min",
            "level": "%"
        }
        return units.get(sensor_type, "")
    
    def update_simulation(self, delta_seconds: float = 1.0):
        """Met à jour la simulation"""
        delta_hours = (delta_seconds * self.time_factor) / 3600
        
        for machine in self.machines.values():
            machine.update_sensors(delta_hours)
            
            # Mettre à jour capteurs associés
            for sensor in self.sensors.values():
                if sensor.machine_id == machine.machine_id:
                    if sensor.sensor_type == "temperature":
                        sensor.value = machine.temperature
                    elif sensor.sensor_type == "vibration":
                        sensor.value = machine.vibration
                    elif sensor.sensor_type == "pressure":
                        sensor.value = machine.pressure
                    elif sensor.sensor_type == "energy":
                        sensor.value = machine.energy_consumption
                    
                    sensor.timestamp = datetime.now()
                    
                    # Vérifier alertes
                    alert_msg = sensor.check_threshold()
                    if alert_msg:
                        self._create_alert(machine, sensor, alert_msg)
        
        self.simulation_time += timedelta(seconds=delta_seconds * self.time_factor)
    
    def _create_alert(self, machine: Machine, sensor: Sensor, message: str):
        """Crée une alerte"""
        severity = AlertSeverity.WARNING
        
        # Alerte critique si zone ATEX
        if self.zones[machine.zone_id].is_atex:
            severity = AlertSeverity.CRITICAL
        
        # Alerte critique si valeur très élevée
        if sensor.threshold_max and sensor.value > sensor.threshold_max * 1.2:
            severity = AlertSeverity.EMERGENCY
        
        alert = Alert(
            alert_id=f"ALT-{datetime.now().strftime('%Y%m%d%H%M%S')}-{len(self.alerts)}",
            alert_type=AlertType.TEMPERATURE if sensor.sensor_type == "temperature" else AlertType.VIBRATION,
            severity=severity,
            source=machine.machine_id,
            message=message,
            details={
                "machine": machine.name,
                "zone": machine.zone_id,
                "sensor": sensor.sensor_id,
                "value": sensor.value,
                "threshold": sensor.threshold_max,
                "is_atex": self.zones[machine.zone_id].is_atex
            }
        )
        
        # Actions automatiques
        if severity in [AlertSeverity.CRITICAL, AlertSeverity.EMERGENCY]:
            if self.zones[machine.zone_id].is_atex:
                alert.auto_actions.append("ATEX_SHUTDOWN_INITIATED")
                machine.status = MachineStatus.ERROR
        
        self.alerts.append(alert)
        self.alerts = self.alerts[-100:]  # Garder les 100 dernières
        
        logger.warning(f"Alerte: {message}")
    
    def get_factory_state(self) -> Dict[str, Any]:
        """Retourne l'état complet de l'usine"""
        return {
            "timestamp": self.simulation_time.isoformat(),
            "zones": {z.zone_id: z.dict() for z in self.zones.values()},
            "machines": {m.machine_id: m.dict() for m in self.machines.values()},
            "kpis": self.calculate_kpis(),
            "alerts_count": len([a for a in self.alerts if not a.resolved])
        }
    
    def calculate_kpis(self) -> Dict[str, Any]:
        """Calcule les KPIs globaux"""
        machines = list(self.machines.values())
        running = sum(1 for m in machines if m.status == MachineStatus.RUNNING)
        total = len(machines)
        
        # OEE simplifié
        availability = running / total if total > 0 else 0
        performance = 0.85  # Simulé
        quality = 0.98  # Simulé
        oee = availability * performance * quality * 100
        
        # TRS (Taux de Rendement Synthétique)
        trs = oee * 0.95
        
        return {
            "oee": round(oee, 1),
            "trs": round(trs, 1),
            "availability": round(availability * 100, 1),
            "machines_running": running,
            "machines_total": total,
            "avg_health": round(sum(m.health_score for m in machines) / total, 1) if total > 0 else 0,
            "total_production": sum(m.production_count for m in machines),
            "total_energy_kw": round(sum(m.energy_consumption for m in machines), 1),
            "active_alerts": len([a for a in self.alerts if a.severity in [AlertSeverity.CRITICAL, AlertSeverity.EMERGENCY] and not a.resolved])
        }
    
    def get_machine_detail(self, machine_id: str) -> Optional[Dict[str, Any]]:
        """Détail d'une machine"""
        machine = self.machines.get(machine_id)
        if not machine:
            return None
        
        # Capteurs de cette machine
        machine_sensors = [s.dict() for s in self.sensors.values() if s.machine_id == machine_id]
        
        # Alertes récentes
        machine_alerts = [a.dict() for a in self.alerts if a.source == machine_id][-10:]
        
        return {
            "machine": machine.dict(),
            "zone": self.zones[machine.zone_id].dict(),
            "sensors": machine_sensors,
            "recent_alerts": machine_alerts
        }
    
    def run_simulation_scenario(
        self, 
        scenario: str, 
        duration_hours: float = 24
    ) -> List[Dict[str, Any]]:
        """
        Exécute un scénario de simulation prédictive
        
        Scénarios:
        - "normal": Production normale
        - "peak": Pic de production
        - "failure": Simulation panne
        - "maintenance": Planning maintenance
        """
        results = []
        steps = int(duration_hours * 60)  # 1 step par minute
        
        original_time_factor = self.time_factor
        self.time_factor = 60  # 1 seconde = 1 minute
        
        for step in range(steps):
            # Appliquer scénario
            if scenario == "peak":
                for m in self.machines.values():
                    if m.status == MachineStatus.IDLE:
                        m.status = MachineStatus.RUNNING
            elif scenario == "failure" and step == steps // 2:
                # Simuler une panne au milieu
                machine = random.choice(list(self.machines.values()))
                machine.status = MachineStatus.ERROR
                machine.health_score = 0
            
            self.update_simulation(1.0)
            
            # Enregistrer état toutes les 15 minutes simulées
            if step % 15 == 0:
                results.append({
                    "time": self.simulation_time.isoformat(),
                    "kpis": self.calculate_kpis(),
                    "alerts": len(self.alerts)
                })
        
        self.time_factor = original_time_factor
        
        return results


# Singleton
_twin_engine = None

def get_twin_engine() -> DigitalTwinEngine:
    global _twin_engine
    if _twin_engine is None:
        _twin_engine = DigitalTwinEngine()
    return _twin_engine
