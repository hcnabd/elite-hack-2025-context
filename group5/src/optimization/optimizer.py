"""
Optimisation - Coûts, Délais, Énergie
Ordonnancement IA avec PuLP
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import numpy as np
from pulp import (
    LpProblem, LpMinimize, LpVariable, LpBinary, 
    lpSum, LpStatus, PULP_CBC_CMD
)
from loguru import logger

from models.factory import Machine, MachineStatus
from models.orders import ProductionOrder
from config import SYSTEM_NAME, OPENAI_API_KEY, OPENAI_MODEL, FACTORY_ZONES, MATERIALS, PROCESSES, ATEX_TEMP_MAX, ATEX_PRESSURE_MAX, VIBRATION_ALERT_THRESHOLD, TCO_LIFETIME_YEARS, ENERGY_COST_PER_KWH, DATABASE_URL, MQTT_BROKER, MQTT_PORT, MQTT_TOPIC_PREFIX, DEBUG

class TCOCalculator:
    """
    Calcul du TCO (Total Cost of Ownership)
    """
    
    def __init__(self):
        self.energy_cost = ENERGY_COST_PER_KWH
        self.lifetime_years = TCO_LIFETIME_YEARS
    
    def calculate_tco(
        self,
        machine: Machine,
        usage_hours_per_year: float = 6000,
        maintenance_cost_per_year: float = 5000,
        acquisition_cost: float = 100000
    ) -> Dict[str, Any]:
        """
        Calcule le TCO d'une machine
        """
        years = self.lifetime_years
        
        # Coût énergie
        annual_energy_kwh = machine.energy_consumption * usage_hours_per_year
        total_energy_cost = annual_energy_kwh * self.energy_cost * years
        
        # Coût maintenance (augmente avec l'âge)
        total_maintenance = 0
        for year in range(1, years + 1):
            factor = 1 + (year - 1) * 0.1  # +10% par an
            total_maintenance += maintenance_cost_per_year * factor
        
        # Coût indisponibilité (estimé)
        downtime_hours_per_year = usage_hours_per_year * 0.05  # 5% downtime
        opportunity_cost_per_hour = 100  # €/heure
        total_downtime_cost = downtime_hours_per_year * opportunity_cost_per_hour * years
        
        # TCO total
        tco = acquisition_cost + total_energy_cost + total_maintenance + total_downtime_cost
        
        return {
            "machine_id": machine.machine_id,
            "machine_name": machine.name,
            "lifetime_years": years,
            "tco_total": round(tco, 2),
            "tco_per_year": round(tco / years, 2),
            "breakdown": {
                "acquisition": acquisition_cost,
                "energy": round(total_energy_cost, 2),
                "maintenance": round(total_maintenance, 2),
                "downtime": round(total_downtime_cost, 2)
            },
            "breakdown_percentage": {
                "acquisition": round(acquisition_cost / tco * 100, 1),
                "energy": round(total_energy_cost / tco * 100, 1),
                "maintenance": round(total_maintenance / tco * 100, 1),
                "downtime": round(total_downtime_cost / tco * 100, 1)
            }
        }
    
    def compare_alternatives(
        self,
        alternatives: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Compare plusieurs alternatives machines"""
        results = []
        
        for alt in alternatives:
            # Créer machine fictive
            machine = Machine(
                machine_id=alt.get("id", "ALT"),
                name=alt.get("name", "Alternative"),
                zone_id="Z1",
                process_type="INJ",
                energy_consumption=alt.get("power_kw", 50)
            )
            
            tco = self.calculate_tco(
                machine,
                usage_hours_per_year=alt.get("usage_hours", 6000),
                maintenance_cost_per_year=alt.get("maintenance_cost", 5000),
                acquisition_cost=alt.get("acquisition_cost", 100000)
            )
            
            results.append({
                "name": alt.get("name"),
                "tco": tco["tco_total"],
                "tco_per_year": tco["tco_per_year"],
                "breakdown": tco["breakdown"]
            })
        
        # Trier par TCO
        results.sort(key=lambda x: x["tco"])
        
        return {
            "alternatives": results,
            "best_option": results[0]["name"] if results else None,
            "savings_vs_worst": round(results[-1]["tco"] - results[0]["tco"], 2) if len(results) > 1 else 0
        }


class SchedulingOptimizer:
    """
    Optimisation d'ordonnancement avec PuLP
    """
    
    def __init__(self):
        self.solver = PULP_CBC_CMD(msg=0)  # Silencieux
    
    def optimize_schedule(
        self,
        orders: List[ProductionOrder],
        machines: Dict[str, Machine],
        objective: str = "time"  # "time", "cost", "energy"
    ) -> Dict[str, Any]:
        """
        Optimise l'ordonnancement des ordres sur les machines
        
        Objectifs:
        - time: minimiser le temps total
        - cost: minimiser le coût total
        - energy: minimiser la consommation énergétique
        """
        if not orders:
            return {"status": "empty", "schedule": [], "message": "Aucun ordre à planifier"}
        
        # Filtrer machines disponibles
        available_machines = [
            m for m in machines.values()
            if m.status in [MachineStatus.RUNNING, MachineStatus.IDLE]
        ]
        
        if not available_machines:
            return {"status": "no_machines", "schedule": [], "message": "Aucune machine disponible"}
        
        # Créer le problème
        prob = LpProblem("Production_Scheduling", LpMinimize)
        
        # Variables de décision: x[order_id, machine_id] = 1 si ordre assigné à machine
        x = {}
        for order in orders:
            for machine in available_machines:
                var_name = f"x_{order.order_id}_{machine.machine_id}"
                x[(order.order_id, machine.machine_id)] = LpVariable(var_name, cat=LpBinary)
        
        # Contrainte: chaque ordre assigné à exactement une machine
        for order in orders:
            prob += lpSum(
                x[(order.order_id, m.machine_id)] 
                for m in available_machines
            ) == 1, f"assign_{order.order_id}"
        
        # Fonction objectif selon le critère
        if objective == "time":
            # Minimiser le makespan (temps total)
            prob += lpSum(
                x[(o.order_id, m.machine_id)] * (o.quantity / m.capacity_per_hour)
                for o in orders 
                for m in available_machines
            )
        elif objective == "cost":
            # Minimiser le coût (énergie * temps)
            prob += lpSum(
                x[(o.order_id, m.machine_id)] * (o.quantity / m.capacity_per_hour) * m.energy_consumption * ENERGY_COST_PER_KWH
                for o in orders 
                for m in available_machines
            )
        elif objective == "energy":
            # Minimiser l'énergie totale
            prob += lpSum(
                x[(o.order_id, m.machine_id)] * (o.quantity / m.capacity_per_hour) * m.energy_consumption
                for o in orders 
                for m in available_machines
            )
        
        # Résoudre
        prob.solve(self.solver)
        
        # Extraire le planning
        schedule = []
        current_time = datetime.now()
        machine_end_times = {m.machine_id: current_time for m in available_machines}
        
        for order in orders:
            for machine in available_machines:
                if x[(order.order_id, machine.machine_id)].varValue == 1:
                    duration_hours = order.quantity / machine.capacity_per_hour
                    start_time = machine_end_times[machine.machine_id]
                    end_time = start_time + timedelta(hours=duration_hours)
                    
                    schedule.append({
                        "order_id": order.order_id,
                        "product": order.product_name,
                        "quantity": order.quantity,
                        "machine_id": machine.machine_id,
                        "machine_name": machine.name,
                        "start_time": start_time.isoformat(),
                        "end_time": end_time.isoformat(),
                        "duration_hours": round(duration_hours, 2),
                        "energy_kwh": round(duration_hours * machine.energy_consumption, 2),
                        "priority": order.priority
                    })
                    
                    machine_end_times[machine.machine_id] = end_time
        
        # Trier par heure de début
        schedule.sort(key=lambda x: x["start_time"])
        
        # Calculer métriques
        total_time = sum(s["duration_hours"] for s in schedule)
        total_energy = sum(s["energy_kwh"] for s in schedule)
        total_cost = total_energy * ENERGY_COST_PER_KWH
        
        return {
            "status": LpStatus[prob.status],
            "objective": objective,
            "schedule": schedule,
            "metrics": {
                "total_time_hours": round(total_time, 2),
                "total_energy_kwh": round(total_energy, 2),
                "total_cost_eur": round(total_cost, 2),
                "orders_scheduled": len(schedule),
                "machines_used": len(set(s["machine_id"] for s in schedule))
            }
        }
    
    def optimize_multi_objective(
        self,
        orders: List[ProductionOrder],
        machines: Dict[str, Machine],
        weights: Dict[str, float] = None
    ) -> Dict[str, Any]:
        """
        Optimisation multi-objectif (temps, coût, énergie)
        """
        weights = weights or {"time": 0.4, "cost": 0.3, "energy": 0.3}
        
        results = {}
        for obj in ["time", "cost", "energy"]:
            results[obj] = self.optimize_schedule(orders, machines, obj)
        
        # Calculer score pondéré
        best_score = float('inf')
        best_solution = None
        
        for obj, result in results.items():
            if result["status"] == "Optimal":
                score = (
                    weights["time"] * result["metrics"]["total_time_hours"] +
                    weights["cost"] * result["metrics"]["total_cost_eur"] +
                    weights["energy"] * result["metrics"]["total_energy_kwh"] / 100
                )
                if score < best_score:
                    best_score = score
                    best_solution = result
        
        return {
            "best_solution": best_solution,
            "all_solutions": results,
            "weights_used": weights
        }


class EnergyOptimizer:
    """
    Optimisation énergétique
    """
    
    def analyze_consumption(
        self,
        machines: Dict[str, Machine],
        hours: float = 24
    ) -> Dict[str, Any]:
        """Analyse la consommation énergétique"""
        
        running_machines = [m for m in machines.values() if m.status == MachineStatus.RUNNING]
        
        total_power = sum(m.energy_consumption for m in running_machines)
        total_energy = total_power * hours
        total_cost = total_energy * ENERGY_COST_PER_KWH
        
        # Par zone
        zone_consumption = {}
        for m in running_machines:
            zone = m.zone_id
            if zone not in zone_consumption:
                zone_consumption[zone] = {"power_kw": 0, "machines": 0}
            zone_consumption[zone]["power_kw"] += m.energy_consumption
            zone_consumption[zone]["machines"] += 1
        
        # Top consommateurs
        sorted_machines = sorted(running_machines, key=lambda x: x.energy_consumption, reverse=True)
        top_consumers = [
            {"machine": m.name, "power_kw": m.energy_consumption}
            for m in sorted_machines[:5]
        ]
        
        return {
            "period_hours": hours,
            "total_power_kw": round(total_power, 2),
            "total_energy_kwh": round(total_energy, 2),
            "total_cost_eur": round(total_cost, 2),
            "machines_running": len(running_machines),
            "zone_breakdown": zone_consumption,
            "top_consumers": top_consumers,
            "recommendations": self._energy_recommendations(machines)
        }
    
    def _energy_recommendations(self, machines: Dict[str, Machine]) -> List[str]:
        """Génère des recommandations d'économie d'énergie"""
        recommendations = []
        
        idle_machines = [m for m in machines.values() if m.status == MachineStatus.IDLE]
        if len(idle_machines) > 3:
            recommendations.append(f"🔌 {len(idle_machines)} machines en veille - considérer arrêt pour économies")
        
        high_consumers = [m for m in machines.values() if m.energy_consumption > 100]
        if high_consumers:
            recommendations.append(f"⚡ {len(high_consumers)} machines haute consommation - optimiser les cycles")
        
        # Heures creuses
        current_hour = datetime.now().hour
        if 6 <= current_hour <= 22:
            recommendations.append("💡 Décaler charges non-urgentes vers heures creuses (22h-6h)")
        
        return recommendations


# Singletons
_tco_calculator = None
_scheduler = None
_energy_optimizer = None

def get_tco_calculator() -> TCOCalculator:
    global _tco_calculator
    if _tco_calculator is None:
        _tco_calculator = TCOCalculator()
    return _tco_calculator

def get_scheduler() -> SchedulingOptimizer:
    global _scheduler
    if _scheduler is None:
        _scheduler = SchedulingOptimizer()
    return _scheduler

def get_energy_optimizer() -> EnergyOptimizer:
    global _energy_optimizer
    if _energy_optimizer is None:
        _energy_optimizer = EnergyOptimizer()
    return _energy_optimizer
