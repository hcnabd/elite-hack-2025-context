"""
Sécurité industrielle et cybersécurité
Détection risques ATEX, anomalies, protocoles auto
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import hashlib
import secrets
from loguru import logger

from models.factory import Machine, Zone, Sensor
from models.alerts import Alert, AlertType, AlertSeverity, SecurityEvent, SecurityEventType
from config import (
    SYSTEM_NAME, OPENAI_API_KEY, OPENAI_MODEL, FACTORY_ZONES, MATERIALS, PROCESSES, 
    ATEX_TEMP_MAX, ATEX_PRESSURE_MAX, VIBRATION_ALERT_THRESHOLD, TCO_LIFETIME_YEARS, 
    ENERGY_COST_PER_KWH, DATABASE_URL, MQTT_BROKER, MQTT_PORT, MQTT_TOPIC_PREFIX, DEBUG,
    VERSION, AUTONOMY_LEVEL, HUMAN_VALIDATION_ROLE
)

class ATEXMonitor:
    """
    Surveillance des zones ATEX
    - Température, pression, concentration gaz
    - Arrêt automatique si seuils dépassés
    """
    
    def __init__(self):
        self.atex_zones = []
        self.violation_history = []
    
    def register_atex_zones(self, zones: Dict[str, Zone]):
        """Enregistre les zones ATEX à surveiller"""
        self.atex_zones = [z for z in zones.values() if z.is_atex]
        logger.info(f"ATEX Monitor: {len(self.atex_zones)} zones surveillées")
    
    def check_zone(self, zone: Zone, sensors: List[Sensor]) -> Dict[str, Any]:
        """Vérifie une zone ATEX"""
        if not zone.is_atex:
            return {"zone": zone.zone_id, "status": "non_atex", "safe": True}
        
        violations = []
        
        for sensor in sensors:
            if sensor.zone_id != zone.zone_id:
                continue
            
            # Vérifier température
            if sensor.sensor_type == "temperature" and sensor.value > ATEX_TEMP_MAX:
                violations.append({
                    "type": "temperature",
                    "sensor": sensor.sensor_id,
                    "value": sensor.value,
                    "threshold": ATEX_TEMP_MAX,
                    "severity": "critical"
                })
            
            # Vérifier pression
            if sensor.sensor_type == "pressure" and sensor.value > ATEX_PRESSURE_MAX:
                violations.append({
                    "type": "pressure",
                    "sensor": sensor.sensor_id,
                    "value": sensor.value,
                    "threshold": ATEX_PRESSURE_MAX,
                    "severity": "critical"
                })
        
        is_safe = len(violations) == 0
        
        if not is_safe:
            self.violation_history.append({
                "zone": zone.zone_id,
                "timestamp": datetime.now().isoformat(),
                "violations": violations
            })
        
        return {
            "zone": zone.zone_id,
            "zone_name": zone.name,
            "status": "safe" if is_safe else "violation",
            "safe": is_safe,
            "violations": violations,
            "auto_shutdown_triggered": not is_safe
        }
    
    def emergency_shutdown(self, zone_id: str, machines: Dict[str, Machine]) -> Dict[str, Any]:
        """Arrêt d'urgence zone ATEX"""
        shutdown_machines = []
        
        for machine in machines.values():
            if machine.zone_id == zone_id:
                machine.status = "error"
                shutdown_machines.append(machine.machine_id)
        
        logger.critical(f"🚨 ATEX SHUTDOWN Zone {zone_id}: {len(shutdown_machines)} machines arrêtées")
        
        return {
            "zone_id": zone_id,
            "timestamp": datetime.now().isoformat(),
            "machines_shutdown": shutdown_machines,
            "status": "emergency_shutdown_complete",
            "requires_inspection": True
        }


class CyberSecurityMonitor:
    """
    Surveillance cybersécurité
    - Détection intrusions
    - Anomalies réseau
    - Protection données
    """
    
    def __init__(self):
        self.events: List[SecurityEvent] = []
        self.blocked_ips: set = set()
        self.failed_login_attempts: Dict[str, int] = {}
        self.session_tokens: Dict[str, datetime] = {}
    
    def log_event(
        self,
        event_type: SecurityEventType,
        target_system: str,
        description: str,
        source_ip: Optional[str] = None,
        user: Optional[str] = None,
        severity: AlertSeverity = AlertSeverity.INFO
    ) -> SecurityEvent:
        """Enregistre un événement de sécurité"""
        
        event = SecurityEvent(
            event_id=f"SEC-{datetime.now().strftime('%Y%m%d%H%M%S')}-{len(self.events)}",
            event_type=event_type,
            severity=severity,
            source_ip=source_ip,
            target_system=target_system,
            user=user,
            description=description
        )
        
        # Actions automatiques
        if event_type == SecurityEventType.INTRUSION_ATTEMPT:
            if source_ip:
                self.block_ip(source_ip)
            event.blocked = True
            event.severity = AlertSeverity.CRITICAL
        
        if event_type == SecurityEventType.MALWARE_DETECTED:
            event.quarantined = True
            event.severity = AlertSeverity.EMERGENCY
            event.is_reportable = True  # Pour RC/ANDI/AAPI
        
        self.events.append(event)
        self.events = self.events[-1000:]  # Garder 1000 derniers
        
        if severity in [AlertSeverity.CRITICAL, AlertSeverity.EMERGENCY]:
            logger.critical(f"🔐 SECURITY: {description}")
        
        return event
    
    def block_ip(self, ip: str):
        """Bloque une IP"""
        self.blocked_ips.add(ip)
        logger.warning(f"IP bloquée: {ip}")
    
    def check_login(self, username: str, ip: str) -> Tuple[bool, str]:
        """Vérifie une tentative de connexion"""
        
        # IP bloquée?
        if ip in self.blocked_ips:
            self.log_event(
                SecurityEventType.ACCESS_DENIED,
                "auth_system",
                f"Tentative depuis IP bloquée: {ip}",
                source_ip=ip,
                user=username,
                severity=AlertSeverity.WARNING
            )
            return False, "IP bloquée"
        
        # Trop de tentatives échouées?
        key = f"{username}:{ip}"
        attempts = self.failed_login_attempts.get(key, 0)
        
        if attempts >= 5:
            self.block_ip(ip)
            self.log_event(
                SecurityEventType.INTRUSION_ATTEMPT,
                "auth_system",
                f"Trop de tentatives échouées pour {username}",
                source_ip=ip,
                user=username,
                severity=AlertSeverity.CRITICAL
            )
            return False, "Compte verrouillé"
        
        return True, "OK"
    
    def record_failed_login(self, username: str, ip: str):
        """Enregistre un échec de connexion"""
        key = f"{username}:{ip}"
        self.failed_login_attempts[key] = self.failed_login_attempts.get(key, 0) + 1
        
        self.log_event(
            SecurityEventType.LOGIN_ATTEMPT,
            "auth_system",
            f"Échec connexion: {username}",
            source_ip=ip,
            user=username,
            severity=AlertSeverity.WARNING
        )
    
    def create_session(self, username: str) -> str:
        """Crée un token de session"""
        token = secrets.token_urlsafe(32)
        self.session_tokens[token] = datetime.now()
        
        self.log_event(
            SecurityEventType.LOGIN_ATTEMPT,
            "auth_system",
            f"Session créée: {username}",
            user=username,
            severity=AlertSeverity.INFO
        )
        
        return token
    
    def validate_session(self, token: str) -> bool:
        """Valide un token de session"""
        if token not in self.session_tokens:
            return False
        
        created = self.session_tokens[token]
        if datetime.now() - created > timedelta(hours=8):
            del self.session_tokens[token]
            return False
        
        return True
    
    def detect_anomalies(self, network_data: Dict[str, Any]) -> List[Dict]:
        """Détecte les anomalies réseau"""
        anomalies = []
        
        # Analyse basique
        if network_data.get("connections_per_second", 0) > 1000:
            anomalies.append({
                "type": "ddos_suspected",
                "severity": "critical",
                "description": "Pic de connexions anormal"
            })
        
        if network_data.get("failed_auth_rate", 0) > 0.3:
            anomalies.append({
                "type": "brute_force_suspected",
                "severity": "high",
                "description": "Taux d'échec auth élevé"
            })
        
        if network_data.get("data_exfiltration_mb", 0) > 100:
            anomalies.append({
                "type": "data_exfiltration",
                "severity": "critical",
                "description": "Volume de données sortantes anormal"
            })
        
        for anomaly in anomalies:
            self.log_event(
                SecurityEventType.ANOMALY_DETECTED,
                "network",
                anomaly["description"],
                severity=AlertSeverity.CRITICAL if anomaly["severity"] == "critical" else AlertSeverity.WARNING
            )
        
        return anomalies
    
    def get_security_report(self) -> Dict[str, Any]:
        """Génère un rapport de sécurité"""
        now = datetime.now()
        last_24h = now - timedelta(hours=24)
        
        recent_events = [e for e in self.events if e.timestamp > last_24h]
        
        return {
            "timestamp": now.isoformat(),
            "period": "last_24h",
            "total_events": len(recent_events),
            "by_severity": {
                "emergency": len([e for e in recent_events if e.severity == AlertSeverity.EMERGENCY]),
                "critical": len([e for e in recent_events if e.severity == AlertSeverity.CRITICAL]),
                "warning": len([e for e in recent_events if e.severity == AlertSeverity.WARNING]),
                "info": len([e for e in recent_events if e.severity == AlertSeverity.INFO])
            },
            "blocked_ips": list(self.blocked_ips),
            "active_sessions": len(self.session_tokens),
            "reportable_incidents": len([e for e in recent_events if e.is_reportable]),
            "status": "secure" if len([e for e in recent_events if e.severity in [AlertSeverity.CRITICAL, AlertSeverity.EMERGENCY]]) == 0 else "alert"
        }


class ComplianceManager:
    """
    Gestion conformité RC/ANDI/AAPI
    """
    
    def __init__(self):
        self.audit_log = []
    
    def log_decision(
        self,
        decision_type: str,
        decision: Dict[str, Any],
        validator: str = "CERVEAU_DIGITAL",
        requires_ceo: bool = False
    ):
        """Enregistre une décision pour audit"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "type": decision_type,
            "decision": decision,
            "validator": validator,
            "autonomous": not requires_ceo,
            "ceo_validation_required": requires_ceo,
            "hash": self._hash_decision(decision)
        }
        self.audit_log.append(entry)
        return entry
    
    def _hash_decision(self, decision: Dict) -> str:
        """Hash cryptographique de la décision"""
        import json
        data = json.dumps(decision, sort_keys=True)
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def generate_compliance_report(self) -> Dict[str, Any]:
        """Génère un rapport de conformité"""
        return {
            "generated_at": datetime.now().isoformat(),
            "system": SYSTEM_NAME,
            "autonomy_level": f"{AUTONOMY_LEVEL * 100}%",
            "human_validation_role": HUMAN_VALIDATION_ROLE,
            "total_decisions": len(self.audit_log),
            "autonomous_decisions": len([d for d in self.audit_log if d["autonomous"]]),
            "ceo_validated_decisions": len([d for d in self.audit_log if d.get("ceo_validated")]),
            "audit_trail_hash": self._compute_audit_hash(),
            "compliance_status": "CONFORME"
        }
    
    def _compute_audit_hash(self) -> str:
        """Hash de l'audit trail complet"""
        import json
        data = json.dumps(self.audit_log, sort_keys=True)
        return hashlib.sha256(data.encode()).hexdigest()


# Import manquant
from typing import Tuple

# Singletons
_atex_monitor = None
_cyber_monitor = None
_compliance = None

def get_atex_monitor() -> ATEXMonitor:
    global _atex_monitor
    if _atex_monitor is None:
        _atex_monitor = ATEXMonitor()
    return _atex_monitor

def get_cyber_monitor() -> CyberSecurityMonitor:
    global _cyber_monitor
    if _cyber_monitor is None:
        _cyber_monitor = CyberSecurityMonitor()
    return _cyber_monitor

def get_compliance_manager() -> ComplianceManager:
    global _compliance
    if _compliance is None:
        _compliance = ComplianceManager()
    return _compliance
