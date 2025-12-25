"""
Modèles d'alertes et événements sécurité
"""
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
from pydantic import BaseModel, Field

class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"

class AlertType(str, Enum):
    MACHINE_HEALTH = "machine_health"
    TEMPERATURE = "temperature"
    VIBRATION = "vibration"
    PRESSURE = "pressure"
    ATEX_VIOLATION = "atex_violation"
    CYBER_THREAT = "cyber_threat"
    STOCK_LOW = "stock_low"
    QUALITY_ISSUE = "quality_issue"
    MAINTENANCE_DUE = "maintenance_due"
    PRODUCTION_DELAY = "production_delay"

class Alert(BaseModel):
    """Alerte système"""
    alert_id: str
    alert_type: AlertType
    severity: AlertSeverity
    
    source: str  # machine_id, zone_id, system
    message: str
    details: Dict[str, Any] = {}
    
    timestamp: datetime = Field(default_factory=datetime.now)
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    
    resolved: bool = False
    resolved_at: Optional[datetime] = None
    resolution_notes: Optional[str] = None
    
    # Actions automatiques déclenchées
    auto_actions: List[str] = []
    requires_ceo_validation: bool = False

class SecurityEventType(str, Enum):
    LOGIN_ATTEMPT = "login_attempt"
    ACCESS_DENIED = "access_denied"
    DATA_EXPORT = "data_export"
    CONFIG_CHANGE = "config_change"
    ANOMALY_DETECTED = "anomaly_detected"
    INTRUSION_ATTEMPT = "intrusion_attempt"
    MALWARE_DETECTED = "malware_detected"
    NETWORK_SCAN = "network_scan"

class SecurityEvent(BaseModel):
    """Événement de cybersécurité"""
    event_id: str
    event_type: SecurityEventType
    severity: AlertSeverity
    
    source_ip: Optional[str] = None
    target_system: str
    user: Optional[str] = None
    
    description: str
    raw_data: Dict[str, Any] = {}
    
    timestamp: datetime = Field(default_factory=datetime.now)
    
    # Réponse automatique
    blocked: bool = False
    quarantined: bool = False
    notified_security_team: bool = False
    
    # Conformité
    is_reportable: bool = False  # Pour RC/ANDI/AAPI
    report_generated: bool = False
