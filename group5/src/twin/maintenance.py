"""
Digital Twin - Maintenance prédictive
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import numpy as np
from sklearn.ensemble import RandomForestRegressor, IsolationForest
from sklearn.preprocessing import StandardScaler
import pandas as pd
from loguru import logger

from models.factory import Machine, MachineStatus

class PredictiveMaintenanceEngine:
    """
    Moteur de maintenance prédictive
    - Prédiction pannes
    - Détection anomalies
    - Planification maintenance
    """
    
    def __init__(self):
        self.scaler = StandardScaler()
        self.anomaly_detector = IsolationForest(
            contamination=0.1,
            random_state=42,
            n_estimators=100
        )
        self.failure_model = None
        self._train_models()
    
    def _train_models(self):
        """Entraîne les modèles sur données synthétiques"""
        # Générer données d'entraînement
        np.random.seed(42)
        n_samples = 1000
        
        # Features: health, temp, vibration, uptime, days_since_maint
        X = np.column_stack([
            np.random.uniform(50, 100, n_samples),  # health
            np.random.uniform(40, 90, n_samples),   # temp
            np.random.uniform(1, 10, n_samples),    # vibration
            np.random.uniform(0, 5000, n_samples),  # uptime
            np.random.uniform(1, 60, n_samples)     # days since maint
        ])
        
        # Target: risk score
        y = (
            (100 - X[:, 0]) * 0.4 +          # health impact
            (X[:, 1] - 40) * 0.3 +            # temp impact
            X[:, 2] * 2 +                      # vibration impact
            X[:, 4] * 0.5                      # days impact
        )
        y = np.clip(y, 0, 100)
        
        # Entraîner modèle de risque
        self.failure_model = RandomForestRegressor(
            n_estimators=50,
            max_depth=10,
            random_state=42
        )
        self.failure_model.fit(X, y)
        
        # Entraîner détecteur d'anomalies
        self.scaler.fit(X)
        X_scaled = self.scaler.transform(X)
        self.anomaly_detector.fit(X_scaled)
        
        logger.info("Modèles maintenance prédictive entraînés")
    
    def predict_failure_risk(self, machine: Machine) -> Dict[str, Any]:
        """
        Prédit le risque de panne pour une machine
        """
        days_since_maint = (datetime.now() - machine.last_maintenance).days
        
        features = np.array([[
            machine.health_score,
            machine.temperature,
            machine.vibration,
            machine.uptime_hours,
            days_since_maint
        ]])
        
        # Prédiction ML
        risk_score = 0
        if self.failure_model:
            risk_score = float(self.failure_model.predict(features)[0])
            risk_score = min(100, max(0, risk_score))
        else:
            # Fallback heuristique
            risk_score = self._heuristic_risk(machine, days_since_maint)
        
        # Déterminer niveau de risque
        if risk_score > 80:
            risk_level = "critical"
            mtbf = "< 24 heures"
            action = "🚨 MAINTENANCE URGENTE REQUISE"
        elif risk_score > 60:
            risk_level = "high"
            mtbf = "1-3 jours"
            action = "⚠️ Planifier maintenance préventive"
        elif risk_score > 40:
            risk_level = "medium"
            mtbf = "1-2 semaines"
            action = "📋 Surveiller de près"
        else:
            risk_level = "low"
            mtbf = "> 1 mois"
            action = "✅ Fonctionnement normal"
        
        # Recommandations spécifiques
        recommendations = self._generate_recommendations(machine, risk_score, days_since_maint)
        
        return {
            "machine_id": machine.machine_id,
            "machine_name": machine.name,
            "risk_score": round(risk_score, 1),
            "risk_level": risk_level,
            "estimated_mtbf": mtbf,
            "recommended_action": action,
            "recommendations": recommendations,
            "factors": {
                "health_score": machine.health_score,
                "temperature_c": machine.temperature,
                "vibration_mm_s": machine.vibration,
                "uptime_hours": machine.uptime_hours,
                "days_since_maintenance": days_since_maint
            },
            "analysis_timestamp": datetime.now().isoformat()
        }
    
    def _heuristic_risk(self, machine: Machine, days_since_maint: int) -> float:
        """Calcul heuristique du risque (fallback)"""
        risk = 0
        
        if machine.health_score < 50:
            risk += 40
        elif machine.health_score < 70:
            risk += 20
        elif machine.health_score < 85:
            risk += 10
        
        if machine.temperature > 90:
            risk += 30
        elif machine.temperature > 80:
            risk += 15
        elif machine.temperature > 70:
            risk += 5
        
        if machine.vibration > 10:
            risk += 25
        elif machine.vibration > 5:
            risk += 10
        
        if days_since_maint > 60:
            risk += 20
        elif days_since_maint > 30:
            risk += 10
        
        return min(100, risk)
    
    def _generate_recommendations(
        self, 
        machine: Machine, 
        risk_score: float,
        days_since_maint: int
    ) -> List[str]:
        """Génère des recommandations spécifiques"""
        recommendations = []
        
        if machine.temperature > 80:
            recommendations.append("Vérifier système de refroidissement")
        
        if machine.vibration > 6:
            recommendations.append("Contrôler alignement et équilibrage")
            recommendations.append("Inspecter roulements")
        
        if machine.health_score < 70:
            recommendations.append("Diagnostic approfondi recommandé")
        
        if days_since_maint > 45:
            recommendations.append(f"Maintenance préventive due (dernier: {days_since_maint} jours)")
        
        if machine.uptime_hours > 4000:
            recommendations.append("Révision majeure à planifier")
        
        if not recommendations:
            recommendations.append("Aucune action immédiate requise")
        
        return recommendations
    
    def detect_anomalies(self, sensor_data: pd.DataFrame) -> List[Dict]:
        """
        Détecte les anomalies dans les données capteurs
        """
        if sensor_data.empty or len(sensor_data) < 10:
            return []
        
        required_cols = ['temperature', 'vibration', 'energy']
        available_cols = [c for c in required_cols if c in sensor_data.columns]
        
        if not available_cols:
            return []
        
        features = sensor_data[available_cols].fillna(0).values
        
        try:
            features_scaled = self.scaler.transform(features)
            predictions = self.anomaly_detector.predict(features_scaled)
            
            anomalies = []
            for i, pred in enumerate(predictions):
                if pred == -1:  # Anomalie
                    row = sensor_data.iloc[i]
                    anomalies.append({
                        "index": i,
                        "timestamp": row.get('timestamp', datetime.now()).isoformat() if hasattr(row.get('timestamp', datetime.now()), 'isoformat') else str(row.get('timestamp', '')),
                        "values": {col: float(row[col]) for col in available_cols},
                        "severity": "warning"
                    })
            
            return anomalies
            
        except Exception as e:
            logger.error(f"Erreur détection anomalies: {e}")
            return []
    
    def plan_maintenance_schedule(
        self, 
        machines: List[Machine],
        horizon_days: int = 30
    ) -> List[Dict]:
        """
        Planifie les maintenances sur un horizon
        """
        schedule = []
        
        # Analyser chaque machine
        machine_risks = []
        for machine in machines:
            prediction = self.predict_failure_risk(machine)
            machine_risks.append({
                "machine": machine,
                "risk": prediction["risk_score"],
                "level": prediction["risk_level"]
            })
        
        # Trier par risque décroissant
        machine_risks.sort(key=lambda x: x["risk"], reverse=True)
        
        # Planifier les maintenances
        current_date = datetime.now()
        maintenance_slot = 0
        
        for item in machine_risks:
            machine = item["machine"]
            risk = item["risk"]
            
            if risk > 60:
                # Maintenance urgente dans les 3 jours
                scheduled_date = current_date + timedelta(days=min(3, maintenance_slot))
                priority = "urgent"
            elif risk > 40:
                # Maintenance dans les 2 semaines
                scheduled_date = current_date + timedelta(days=7 + maintenance_slot)
                priority = "planned"
            else:
                # Maintenance préventive
                days_since = (current_date - machine.last_maintenance).days
                if days_since > 45:
                    scheduled_date = current_date + timedelta(days=14 + maintenance_slot)
                    priority = "preventive"
                else:
                    continue  # Pas de maintenance nécessaire
            
            schedule.append({
                "machine_id": machine.machine_id,
                "machine_name": machine.name,
                "scheduled_date": scheduled_date.strftime("%Y-%m-%d"),
                "priority": priority,
                "risk_score": round(risk, 1),
                "estimated_duration_hours": 4 if priority == "urgent" else 2,
                "type": "corrective" if priority == "urgent" else "preventive"
            })
            
            maintenance_slot += 1
        
        return schedule


# Singleton
_maintenance_engine = None

def get_maintenance_engine() -> PredictiveMaintenanceEngine:
    global _maintenance_engine
    if _maintenance_engine is None:
        _maintenance_engine = PredictiveMaintenanceEngine()
    return _maintenance_engine
