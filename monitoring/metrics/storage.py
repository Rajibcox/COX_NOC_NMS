"""
Metric Storage — Phase 3

Stores collected metrics with timestamps. Provides stale metric detection
and configurable retention/aggregation hooks.

CRITICAL: Pure-Python fallback for environments without SQLAlchemy.
SQLAlchemy 2.0 migration path documented below.
"""

from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
import threading




class MetricRecord:
    """
    A single metric data point.

    Attributes:
        id: UUID — primary key
        device_id: UUID — FK → devices
        capability_name: str — metric type (cpu_usage, interface_traffic, etc.)
        value: float — metric value
        unit: Optional[str] — unit of measurement (percent, bits/sec, ms)
        collected_at: datetime — when the metric was collected
        source: Optional[str] — source adapter (snmp, icmp, ssh, routeros_api)
        metadata: Dict[str, Any] — additional context (interface_index, oid, etc.)
    """

    def __init__(
        self,
        device_id: UUID,
        capability_name: str,
        value: Any,
        unit: Optional[str] = None,
        collected_at: Optional[datetime] = None,
        source: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.id = uuid4()
        self.device_id = device_id
        self.capability_name = capability_name
        self.value = value
        self.unit = unit
        self.collected_at = collected_at or datetime.now(timezone.utc)
        self.source = source
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "device_id": str(self.device_id),
            "capability_name": self.capability_name,
            "value": self.value,
            "unit": self.unit,
            "collected_at": self.collected_at.isoformat() if self.collected_at else None,
            "source": self.source,
            "metadata": self.metadata,
        }

    def __repr__(self) -> str:
        return f"<MetricRecord device={self.device_id} cap={self.capability_name} value={self.value} unit={self.unit}>"


class MetricStorage:
    """
    Thread-safe in-memory metric storage with retention support.

    Provides:
    - Store metrics with timestamps
    - Query metrics by device, capability, time range
    - Stale metric detection (metrics older than threshold)
    - Retention cleanup hooks
    """

    def __init__(self, retention_days: int = 30):
        self._metrics: List[MetricRecord] = []
        self._lock = threading.Lock()
        self._retention_days = retention_days

    def store(self, record: MetricRecord) -> None:
        """Store a single metric record."""
        with self._lock:
            self._metrics.append(record)

    def store_batch(self, records: List[MetricRecord]) -> None:
        """Store multiple metric records atomically."""
        with self._lock:
            self._metrics.extend(records)

    def get_latest(
        self,
        device_id: UUID,
        capability_name: str,
        since: Optional[datetime] = None,
    ) -> Optional[MetricRecord]:
        """Get the most recent metric for a device/capability."""
        with self._lock:
            candidates = [
                m for m in self._metrics
                if str(m.device_id) == str(device_id)
                and m.capability_name == capability_name
                and (since is None or m.collected_at >= since)
            ]
            if not candidates:
                return None
            return max(candidates, key=lambda m: m.collected_at)

    def get_history(
        self,
        device_id: UUID,
        capability_name: str,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        limit: int = 1000,
    ) -> List[MetricRecord]:
        """Get metric history for a device/capability within a time range."""
        with self._lock:
            candidates = [
                m for m in self._metrics
                if str(m.device_id) == str(device_id)
                and m.capability_name == capability_name
                and (start is None or m.collected_at >= start)
                and (end is None or m.collected_at <= end)
            ]
            candidates.sort(key=lambda m: m.collected_at, reverse=True)
            return candidates[:limit]

    def get_all_devices_latest(
        self,
        capability_name: str,
        since: Optional[datetime] = None,
    ) -> Dict[str, MetricRecord]:
        """Get the latest metric for each device for a given capability."""
        with self._lock:
            latest: Dict[str, MetricRecord] = {}
            for m in self._metrics:
                if m.capability_name != capability_name:
                    continue
                if since is not None and m.collected_at < since:
                    continue
                device_key = str(m.device_id)
                if device_key not in latest or m.collected_at > latest[device_key].collected_at:
                    latest[device_key] = m
            return latest

    def is_stale(
        self,
        device_id: UUID,
        capability_name: str,
        max_age_minutes: int = 15,
    ) -> bool:
        """Check if the latest metric for a device/capability is stale."""
        latest = self.get_latest(device_id, capability_name)
        if latest is None:
            return True  # No data = stale

        age = datetime.now(timezone.utc) - latest.collected_at
        return age > timedelta(minutes=max_age_minutes)

    def cleanup_old_metrics(self, older_than_days: Optional[int] = None) -> int:
        """Remove metrics older than retention period. Returns count removed."""
        if older_than_days is None:
            older_than_days = self._retention_days

        cutoff = datetime.now(timezone.utc) - timedelta(days=older_than_days)
        with self._lock:
            before = len(self._metrics)
            self._metrics = [
                m for m in self._metrics
                if m.collected_at >= cutoff
            ]
            after = len(self._metrics)
            return before - after

    def count(self) -> int:
        """Return total number of stored metrics."""
        with self._lock:
            return len(self._metrics)

    def count_by_device(self, device_id: UUID) -> int:
        """Return metric count for a specific device."""
        with self._lock:
            return sum(1 for m in self._metrics if str(m.device_id) == str(device_id))


# Module-level singleton (configured during app initialization)
_metric_storage: Optional[MetricStorage] = None


def get_metric_storage() -> MetricStorage:
    """Get the global metric storage instance."""
    global _metric_storage
    if _metric_storage is None:
        _metric_storage = MetricStorage()
    return _metric_storage


def set_metric_storage(storage: MetricStorage) -> None:
    """Set the global metric storage instance (for testing/injection)."""
    global _metric_storage
    _metric_storage = storage


# ─── SQLAlchemy Migration Path (Documentation) ────────────────────────────
#
# class Metric(Base):
#     __tablename__ = "metrics"
#
#     id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
#     device_id = Column(UUID(as_uuid=True), ForeignKey("devices.id"), nullable=False, index=True)
#     capability_name = Column(String(100), nullable=False, index=True)
#     value = Column(Float, nullable=False)
#     unit = Column(String(50), nullable=True)
#     collected_at = Column(DateTime(timezone=True), nullable=False, index=True)
#     source = Column(String(50), nullable=True)
#     metadata = Column(JSON, default=dict)
#
#     __table_args__ = (
#         Index("ix_metrics_device_capability_time", "device_id", "capability_name", "collected_at"),
#     )


# ─── End of Metric Storage ────────────────────────────────────────────────
