"""
Incident Intelligence Engine — Phase 8

Implements the complete incident lifecycle with alert deduplication,
correlation, severity management, root-cause hypotheses, and maintenance suppression.

CRITICAL: Distinguishes facts from hypotheses. Never presents hypothesis as confirmed root cause.
"""

from typing import Optional, Dict, Any, List, Set, Tuple
from datetime import datetime, timedelta
from uuid import UUID, uuid4
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List, Set, Tuple, Union
from enum import Enum
from collections import defaultdict
import hashlib
import json



def _ensure_enum(value, enum_class):
    """Convert string to enum if needed."""
    if isinstance(value, enum_class):
        return value
    if isinstance(value, str):
        try:
            return enum_class(value)
        except ValueError:
            return enum_class.WARNING  # default
    return enum_class.WARNING

class IncidentSeverity(str, Enum):
    """Incident severity levels."""
    INFORMATIONAL = "informational"
    WARNING = "warning"
    CRITICAL = "critical"


class IncidentStatus(str, Enum):
    """Incident lifecycle states."""
    NEW = "new"
    ACKNOWLEDGED = "acknowledged"
    INVESTIGATING = "investigating"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    CLOSED = "closed"


class AlertType(str, Enum):
    """Types of alerts that can trigger incidents."""
    THRESHOLD_VIOLATION = "threshold_violation"
    DEVICE_UNREACHABLE = "device_unreachable"
    INTERFACE_DOWN = "interface_down"
    HIGH_UTILIZATION = "high_utilization"
    ERROR_RATE_SPIKE = "error_rate_spike"
    BGP_PEER_DOWN = "bgp_peer_down"
    OSPF_NEIGHBOR_DOWN = "ospf_neighbor_down"
    PON_PORT_DOWN = "pon_port_down"
    ONT_OFFLINE = "ont_offline"
    LOS_EVENT = "los_event"
    SNMP_ERROR = "snmp_error"
    CUSTOM = "custom"


@dataclass
class Alert:
    """An alert generated from monitoring data."""
    id: UUID = field(default_factory=uuid4)
    device_id: UUID = None
    incident_id: Optional[UUID] = None  # Link to correlated incident
    event_id: Optional[UUID] = None
    alert_type: AlertType = AlertType.CUSTOM
    severity: Union[str, IncidentSeverity] = IncidentSeverity.WARNING
    title: str = ""
    description: Optional[str] = None
    value: Optional[float] = None
    threshold: Optional[float] = None
    unit: Optional[str] = None
    started_at: datetime = field(default_factory=datetime.utcnow)
    ended_at: Optional[datetime] = None
    deduplication_fingerprint: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)

    def __post_init__(self):
        self.severity = _ensure_enum(self.severity, IncidentSeverity)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "device_id": str(self.device_id) if self.device_id else None,
            "incident_id": str(self.incident_id) if self.incident_id else None,
            "event_id": str(self.event_id) if self.event_id else None,
            "alert_type": self.alert_type.value if isinstance(self.alert_type, AlertType) else str(self.alert_type),
            "severity": self.severity.value if isinstance(self.severity, IncidentSeverity) else str(self.severity),
            "title": self.title,
            "description": self.description,
            "value": self.value,
            "threshold": self.threshold,
            "unit": self.unit,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "deduplication_fingerprint": self.deduplication_fingerprint,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


@dataclass
class Event:
    """Raw monitoring event (before deduplication)."""
    id: UUID = field(default_factory=uuid4)
    device_id: UUID = None
    event_type: str = ""
    severity: Union[str, IncidentSeverity] = IncidentSeverity.WARNING
    title: str = ""
    description: Optional[str] = None
    start_at: datetime = field(default_factory=datetime.utcnow)
    end_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    source: Optional[str] = None  # "snmp", "icmp", "ssh", etc.
    acknowledged_by: Optional[UUID] = None
    acknowledged_at: Optional[datetime] = None
    incident_id: Optional[UUID] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)

    def __post_init__(self):
        self.severity = _ensure_enum(self.severity, IncidentSeverity)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "device_id": str(self.device_id) if self.device_id else None,
            "event_type": self.event_type,
            "severity": self.severity.value if isinstance(self.severity, IncidentSeverity) else str(self.severity),
            "title": self.title,
            "description": self.description,
            "start_at": self.start_at.isoformat() if self.start_at else None,
            "end_at": self.end_at.isoformat() if self.end_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "source": self.source,
            "acknowledged_by": str(self.acknowledged_by) if self.acknowledged_by else None,
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            "incident_id": str(self.incident_id) if self.incident_id else None,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


@dataclass
class Incident:
    """An incident representing a correlated set of alerts/events."""
    id: UUID = field(default_factory=uuid4)
    organization_id: UUID = None
    network_id: Optional[UUID] = None
    site_id: Optional[UUID] = None
    device_id: Optional[UUID] = None
    service_id: Optional[UUID] = None
    severity: Union[str, IncidentSeverity] = IncidentSeverity.WARNING
    status: Union[str, IncidentStatus] = IncidentStatus.NEW
    title: str = ""
    description: Optional[str] = None
    evidence: Dict[str, Any] = field(default_factory=dict)  # Captured data at creation
    probable_cause: Optional[str] = None
    confidence: float = 0.5  # 0.0 - 1.0
    recommended_checks: List[str] = field(default_factory=list)
    assigned_engineer_id: Optional[UUID] = None
    acknowledged_by_id: Optional[UUID] = None
    acknowledged_at: Optional[datetime] = None
    escalated_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    resolution_notes: Optional[str] = None
    # Root cause analysis
    root_cause_hypothesis: Optional[str] = None
    hypothesis_confidence: float = 0.0
    hypothesis_basis: List[str] = field(default_factory=list)  # Evidence supporting hypothesis
    # Related data
    related_alert_ids: List[UUID] = field(default_factory=list)
    related_event_ids: List[UUID] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def __post_init__(self):
        self.severity = _ensure_enum(self.severity, IncidentSeverity)
        self.status = _ensure_enum(self.status, IncidentStatus)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id) if self.organization_id else None,
            "network_id": str(self.network_id) if self.network_id else None,
            "site_id": str(self.site_id) if self.site_id else None,
            "device_id": str(self.device_id) if self.device_id else None,
            "service_id": str(self.service_id) if self.service_id else None,
            "severity": self.severity.value if isinstance(self.severity, IncidentSeverity) else str(self.severity),
            "status": self.status.value if isinstance(self.status, IncidentStatus) else str(self.status),
            "title": self.title,
            "description": self.description,
            "evidence": self.evidence,
            "probable_cause": self.probable_cause,
            "confidence": self.confidence,
            "recommended_checks": self.recommended_checks,
            "assigned_engineer_id": str(self.assigned_engineer_id) if self.assigned_engineer_id else None,
            "acknowledged_by_id": str(self.acknowledged_by_id) if self.acknowledged_by_id else None,
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            "escalated_at": self.escalated_at.isoformat() if self.escalated_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "closed_at": self.closed_at.isoformat() if self.closed_at else None,
            "resolution_notes": self.resolution_notes,
            "root_cause_hypothesis": self.root_cause_hypothesis,
            "hypothesis_confidence": self.hypothesis_confidence,
            "hypothesis_basis": self.hypothesis_basis,
            "related_alert_ids": [str(a) for a in self.related_alert_ids],
            "related_event_ids": [str(e) for e in self.related_event_ids],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class DeduplicationEngine:
    """
    Alert deduplication engine using fingerprinting.
    
    Fingerprint = hash(device_id + alert_type + threshold_key)
    Prevents alert storms from the same underlying issue.
    """

    def __init__(self, cooldown_minutes: int = 15):
        self.cooldown_minutes = cooldown_minutes
        self._active_fingerprints: Dict[str, UUID] = {}  # fingerprint -> alert_id
        self._fingerprint_timestamps: Dict[str, datetime] = {}

    def generate_fingerprint(
        self,
        device_id: UUID,
        alert_type: Union[str, AlertType],
        threshold_key: str,
        interface: Optional[str] = None,
    ) -> str:
        """Generate a deduplication fingerprint."""
        alert_type_str = alert_type.value if isinstance(alert_type, AlertType) else str(alert_type)
        parts = [
            str(device_id),
            alert_type_str,
            threshold_key,
            interface or "",
        ]
        fingerprint = "|".join(parts)
        return hashlib.sha256(fingerprint.encode()).hexdigest()[:32]

    def is_duplicate(self, fingerprint: str) -> Tuple[bool, Optional[UUID]]:
        """Check if an alert with this fingerprint is already active."""
        now = datetime.utcnow()
        
        # Clean up expired fingerprints
        expired = [
            fp for fp, ts in self._fingerprint_timestamps.items()
            if (now - ts) > timedelta(minutes=self.cooldown_minutes)
        ]
        for fp in expired:
            self._active_fingerprints.pop(fp, None)
            self._fingerprint_timestamps.pop(fp, None)
        
        if fingerprint in self._active_fingerprints:
            return True, self._active_fingerprints[fingerprint]
        
        return False, None

    def register(self, fingerprint: str, alert_id: UUID) -> None:
        """Register a new alert fingerprint."""
        self._active_fingerprints[fingerprint] = alert_id
        self._fingerprint_timestamps[fingerprint] = datetime.utcnow()

    def release(self, fingerprint: str) -> bool:
        """Release a fingerprint (when alert ends)."""
        if fingerprint in self._active_fingerprints:
            self._active_fingerprints.pop(fingerprint, None)
            self._fingerprint_timestamps.pop(fingerprint, None)
            return True
        return False


class CorrelationEngine:
    """
    Incident correlation engine.
    
    Correlates alerts/events into incidents based on:
    - Device relationships (topology)
    - Time proximity
    - Alert type patterns
    - Upstream/downstream dependencies
    """

    def __init__(self, topology_manager=None):
        self.topology_manager = topology_manager
        self._correlation_rules: List[Dict[str, Any]] = []

    def add_correlation_rule(
        self,
        name: str,
        alert_types: List[str],
        time_window_minutes: int = 5,
        min_alerts: int = 2,
        correlation_type: str = "device",  # device, upstream, downstream, dependency
    ) -> None:
        """Add a correlation rule."""
        self._correlation_rules.append({
            "name": name,
            "alert_types": alert_types,
            "time_window_minutes": time_window_minutes,
            "min_alerts": min_alerts,
            "correlation_type": correlation_type,
        })

    def correlate(
        self,
        new_alert: Alert,
        existing_alerts: List[Alert],
    ) -> Optional[UUID]:
        """
        Attempt to correlate a new alert with existing alerts.
        
        Returns existing incident ID if correlation found, None otherwise.
        """
        # Check each correlation rule
        for rule in self._correlation_rules:
            if new_alert.alert_type.value not in rule["alert_types"]:
                continue
            
            # Find matching alerts within time window
            window = timedelta(minutes=rule["time_window_minutes"])
            cutoff = new_alert.started_at - window
            
            matching = [
                a for a in existing_alerts
                if a.alert_type.value in rule["alert_types"]
                and a.started_at >= cutoff
                and a.incident_id is not None
            ]
            
            if len(matching) >= rule["min_alerts"]:
                # Check correlation type
                if rule["correlation_type"] == "device":
                    # Same device
                    same_device = [a for a in matching if a.device_id == new_alert.device_id]
                    if len(same_device) >= rule["min_alerts"]:
                        return same_device[0].incident_id
                
                elif rule["correlation_type"] == "upstream" and self.topology_manager:
                    # Check upstream devices
                    upstream = self.topology_manager.get_upstream_devices(new_alert.device_id)
                    upstream_alerts = [a for a in matching if a.device_id in upstream]
                    if len(upstream_alerts) >= rule["min_alerts"]:
                        return upstream_alerts[0].incident_id
                
                elif rule["correlation_type"] == "downstream" and self.topology_manager:
                    # Check downstream devices
                    downstream = self.topology_manager.get_downstream_devices(new_alert.device_id)
                    downstream_alerts = [a for a in matching if a.device_id in downstream]
                    if len(downstream_alerts) >= rule["min_alerts"]:
                        return downstream_alerts[0].incident_id
                
                elif rule["correlation_type"] == "dependency" and self.topology_manager:
                    # Check dependent devices
                    deps = self.topology_manager.get_dependencies_for_device(new_alert.device_id)
                    dep_devices = [d.target_device_id for d in deps]
                    dep_alerts = [a for a in matching if a.device_id in dep_devices]
                    if len(dep_alerts) >= rule["min_alerts"]:
                        return dep_alerts[0].incident_id
        
        return None


class MaintenanceSuppression:
    """
    Maintenance window suppression for alerts/incidents.
    
    Suppresses alert generation during maintenance windows but preserves history.
    """

    def __init__(self):
        self._maintenance_windows: List[Dict[str, Any]] = []

    def add_window(
        self,
        name: str,
        start_time: datetime,
        end_time: datetime,
        device_ids: Optional[List[UUID]] = None,
        service_ids: Optional[List[UUID]] = None,
        recurring: bool = False,
        cron_expression: Optional[str] = None,
    ) -> UUID:
        """Add a maintenance window."""
        window_id = uuid4()
        self._maintenance_windows.append({
            "id": window_id,
            "name": name,
            "start_time": start_time,
            "end_time": end_time,
            "device_ids": device_ids or [],
            "service_ids": service_ids or [],
            "recurring": recurring,
            "cron_expression": cron_expression,
            "created_at": datetime.utcnow(),
        })
        return window_id

    def is_suppressed(
        self,
        device_id: Optional[UUID] = None,
        service_id: Optional[UUID] = None,
        at_time: Optional[datetime] = None,
    ) -> bool:
        """Check if alerts should be suppressed at the given time."""
        if at_time is None:
            at_time = datetime.utcnow()
        
        for window in self._maintenance_windows:
            if window["start_time"] <= at_time <= window["end_time"]:
                if device_id and window["device_ids"] and device_id not in window["device_ids"]:
                    continue
                if service_id and window["service_ids"] and service_id not in window["service_ids"]:
                    continue
                return True
        return False

    def get_active_windows(self, at_time: Optional[datetime] = None) -> List[Dict]:
        """Get all active maintenance windows."""
        if at_time is None:
            at_time = datetime.utcnow()
        
        return [
            w for w in self._maintenance_windows
            if w["start_time"] <= at_time <= w["end_time"]
        ]


class IncidentEngine:
    """
    Main incident management engine coordinating all components.
    
    Coordinates:
    - Event ingestion
    - Alert generation and deduplication
    - Alert correlation into incidents
    - Incident lifecycle management
    - Maintenance suppression
    """

    def __init__(
        self,
        organization_id: UUID,
        topology_manager=None,
        deduplication_cooldown_minutes: int = 15,
    ):
        self.organization_id = organization_id
        self.deduplication = DeduplicationEngine(deduplication_cooldown_minutes)
        self.correlation = CorrelationEngine(topology_manager)
        self.suppression = MaintenanceSuppression()
        
        # Storage
        self._events: Dict[UUID, Event] = {}
        self._alerts: Dict[UUID, Alert] = {}
        self._incidents: Dict[UUID, Incident] = {}
        
        # Default correlation rules
        self._setup_default_rules()

    def _setup_default_rules(self) -> None:
        """Set up default correlation rules."""
        # Same device multiple alerts
        self.correlation.add_correlation_rule(
            name="same_device_correlation",
            alert_types=["threshold_violation", "interface_down", "high_utilization"],
            time_window_minutes=5,
            min_alerts=2,
            correlation_type="device",
        )
        
        # Upstream failure cascade
        self.correlation.add_correlation_rule(
            name="upstream_cascade",
            alert_types=["device_unreachable", "interface_down", "bgp_peer_down"],
            time_window_minutes=10,
            min_alerts=2,
            correlation_type="upstream",
        )
        
        # Downstream impact
        self.correlation.add_correlation_rule(
            name="downstream_impact",
            alert_types=["device_unreachable", "interface_down", "high_utilization"],
            time_window_minutes=10,
            min_alerts=3,
            correlation_type="downstream",
        )

    def ingest_event(self, event: Event) -> Tuple[Optional[Alert], Optional[Incident]]:
        """
        Ingest a raw monitoring event.
        
        Returns (alert_created, incident_created_or_correlated).
        """
        # Check maintenance suppression
        if self.suppression.is_suppressed(device_id=event.device_id):
            # Still store event but don't generate alert
            self._events[event.id] = event
            return None, None
        
        # Generate alert from event
        alert = self._create_alert_from_event(event)
        if not alert:
            self._events[event.id] = event
            return None, None
        
        # Check deduplication
        fingerprint = self.deduplication.generate_fingerprint(
            device_id=alert.device_id or UUID(int=0),
            alert_type=alert.alert_type,
            threshold_key=f"{alert.threshold}_{alert.unit}",
        )
        alert.deduplication_fingerprint = fingerprint
        
        is_dup, existing_alert_id = self.deduplication.is_duplicate(fingerprint)
        if is_dup:
            # Update existing alert instead of creating new
            existing = self._alerts.get(existing_alert_id)
            if existing:
                existing.ended_at = datetime.utcnow()
                existing.value = alert.value
            self._events[event.id] = event
            return None, None
        
        # Register new alert
        self.deduplication.register(fingerprint, alert.id)
        self._alerts[alert.id] = alert
        self._events[event.id] = event
        
        # Try to correlate with existing alerts
        existing_alerts = list(self._alerts.values())
        incident_id = self.correlation.correlate(alert, existing_alerts)
        
        if incident_id:
            # Correlate with existing incident
            incident = self._incidents.get(incident_id)
            if incident:
                incident.related_alert_ids.append(alert.id)
                incident.related_event_ids.append(event.id)
                incident.updated_at = datetime.utcnow()
                alert.incident_id = incident_id
                return alert, incident
        else:
            # Create new incident
            incident = self._create_incident_from_alert(alert, event)
            self._incidents[incident.id] = incident
            alert.incident_id = incident.id
            return alert, incident

    def _create_alert_from_event(self, event: Event) -> Optional[Alert]:
        """Create an alert from an event."""
        alert_type_map = {
            "threshold_violation": AlertType.THRESHOLD_VIOLATION,
            "device_unreachable": AlertType.DEVICE_UNREACHABLE,
            "interface_down": AlertType.INTERFACE_DOWN,
            "high_utilization": AlertType.HIGH_UTILIZATION,
            "error_rate_spike": AlertType.ERROR_RATE_SPIKE,
            "bgp_peer_down": AlertType.BGP_PEER_DOWN,
            "ospf_neighbor_down": AlertType.OSPF_NEIGHBOR_DOWN,
            "pon_port_down": AlertType.PON_PORT_DOWN,
            "ont_offline": AlertType.ONT_OFFLINE,
            "los_event": AlertType.LOS_EVENT,
            "snmp_error": AlertType.SNMP_ERROR,
        }
        
        alert_type = alert_type_map.get(event.event_type, AlertType.CUSTOM)
        
        return Alert(
            device_id=event.device_id,
            alert_type=alert_type,
            severity=event.severity,
            title=event.title,
            description=event.description,
            value=event.metadata.get("value"),
            threshold=event.metadata.get("threshold"),
            unit=event.metadata.get("unit"),
            started_at=event.start_at,
            event_id=event.id,
        )

    def _create_incident_from_alert(self, alert: Alert, event: Event) -> Incident:
        """Create a new incident from an alert."""
        incident = Incident(
            organization_id=self.organization_id,
            device_id=alert.device_id,
            severity=alert.severity,
            status=IncidentStatus.NEW,
            title=alert.title,
            description=alert.description,
            evidence={
                "initial_alert": alert.to_dict(),
                "initial_event": event.to_dict(),
            },
            related_alert_ids=[alert.id],
            related_event_ids=[event.id],
        )
        return incident

    # ─── Incident Lifecycle Management ────────────────────────────────

    def acknowledge_incident(
        self,
        incident_id: UUID,
        engineer_id: UUID,
        notes: Optional[str] = None,
    ) -> bool:
        """Acknowledge an incident."""
        incident = self._incidents.get(incident_id)
        if not incident:
            return False
        
        incident.status = IncidentStatus.ACKNOWLEDGED
        incident.acknowledged_by_id = engineer_id
        incident.acknowledged_at = datetime.utcnow()
        incident.updated_at = datetime.utcnow()
        if notes:
            incident.resolution_notes = (incident.resolution_notes or "") + f"\n[ACK] {notes}"
        return True

    def investigate_incident(
        self,
        incident_id: UUID,
        engineer_id: UUID,
        notes: Optional[str] = None,
    ) -> bool:
        """Mark incident as under investigation."""
        incident = self._incidents.get(incident_id)
        if not incident:
            return False
        
        incident.status = IncidentStatus.INVESTIGATING
        incident.assigned_engineer_id = engineer_id
        incident.updated_at = datetime.utcnow()
        if notes:
            incident.resolution_notes = (incident.resolution_notes or "") + f"\n[INVESTIGATE] {notes}"
        return True

    def escalate_incident(
        self,
        incident_id: UUID,
        engineer_id: UUID,
        notes: Optional[str] = None,
    ) -> bool:
        """Escalate an incident."""
        incident = self._incidents.get(incident_id)
        if not incident:
            return False
        
        incident.status = IncidentStatus.ESCALATED
        incident.escalated_at = datetime.utcnow()
        incident.assigned_engineer_id = engineer_id
        incident.updated_at = datetime.utcnow()
        if notes:
            incident.resolution_notes = (incident.resolution_notes or "") + f"\n[ESCALATE] {notes}"
        return True

    def resolve_incident(
        self,
        incident_id: UUID,
        engineer_id: UUID,
        resolution_notes: str,
        root_cause: Optional[str] = None,
        confidence: float = 0.0,
    ) -> bool:
        """Resolve an incident."""
        incident = self._incidents.get(incident_id)
        if not incident:
            return False
        
        incident.status = IncidentStatus.RESOLVED
        incident.resolved_at = datetime.utcnow()
        incident.resolution_notes = resolution_notes
        incident.assigned_engineer_id = engineer_id
        incident.updated_at = datetime.utcnow()
        
        if root_cause:
            incident.probable_cause = root_cause
            incident.confidence = confidence
        
        # Release deduplication fingerprints for related alerts
        for alert_id in incident.related_alert_ids:
            alert = self._alerts.get(alert_id)
            if alert and alert.deduplication_fingerprint:
                self.deduplication.release(alert.deduplication_fingerprint)
        
        return True

    def close_incident(self, incident_id: UUID, notes: Optional[str] = None) -> bool:
        """Close a resolved incident."""
        incident = self._incidents.get(incident_id)
        if not incident or incident.status != IncidentStatus.RESOLVED:
            return False
        
        incident.status = IncidentStatus.CLOSED
        incident.closed_at = datetime.utcnow()
        incident.updated_at = datetime.utcnow()
        if notes:
            incident.resolution_notes = (incident.resolution_notes or "") + f"\n[CLOSE] {notes}"
        return True

    def add_root_cause_hypothesis(
        self,
        incident_id: UUID,
        hypothesis: str,
        confidence: float,
        basis: List[str],
    ) -> bool:
        """Add a root cause hypothesis to an incident."""
        incident = self._incidents.get(incident_id)
        if not incident:
            return False
        
        incident.root_cause_hypothesis = hypothesis
        incident.hypothesis_confidence = confidence
        incident.hypothesis_basis = basis
        incident.updated_at = datetime.utcnow()
        return True

    def add_recommended_check(self, incident_id: UUID, check: str) -> bool:
        """Add a recommended troubleshooting check."""
        incident = self._incidents.get(incident_id)
        if not incident:
            return False
        
        if check not in incident.recommended_checks:
            incident.recommended_checks.append(check)
            incident.updated_at = datetime.utcnow()
        return True

    # ─── Query Methods ────────────────────────────────────────────────

    def get_incident(self, incident_id: UUID) -> Optional[Incident]:
        return self._incidents.get(incident_id)

    def get_incidents_by_status(self, status: IncidentStatus) -> List[Incident]:
        return [i for i in self._incidents.values() if i.status == status]

    def get_incidents_by_severity(self, severity: IncidentSeverity) -> List[Incident]:
        return [i for i in self._incidents.values() if i.severity == severity]

    def get_incidents_for_device(self, device_id: UUID) -> List[Incident]:
        return [i for i in self._incidents.values() if i.device_id == device_id]

    def get_incidents_for_organization(self) -> List[Incident]:
        return [i for i in self._incidents.values() if i.organization_id == self.organization_id]

    def get_active_incidents(self) -> List[Incident]:
        return [
            i for i in self._incidents.values()
            if i.status in (IncidentStatus.NEW, IncidentStatus.ACKNOWLEDGED, IncidentStatus.INVESTIGATING, IncidentStatus.ESCALATED)
        ]

    def get_alert(self, alert_id: UUID) -> Optional[Alert]:
        return self._alerts.get(alert_id)

    def get_event(self, event_id: UUID) -> Optional[Event]:
        return self._events.get(event_id)


# ─── End of Incident Engine ────────────────────────────────────────────
