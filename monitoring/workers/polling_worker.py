"""
Async Polling Worker — Phase 3

Orchestrates device monitoring using asyncio. Each device is polled on its
configured interval using the appropriate adapter. Provides:

- Per-device polling intervals
- Configurable concurrency limits
- Failure isolation (one device failure doesn't affect others)
- Duplicate-worker prevention
- Metric storage integration
- Worker health monitoring

CRITICAL: Read-only monitoring only. No device modification.
"""

import asyncio
import time
from typing import Optional, Dict, Any, List, Set
from datetime import datetime, timezone
from uuid import UUID
import threading

from monitoring.adapters.base import DeviceAdapter, AdapterConnection, MetricResult
from monitoring.adapters.icmp import ICMPAdapter
from monitoring.adapters.snmp import SNMPAdapter
from monitoring.metrics.storage import MetricStorage, get_metric_storage, set_metric_storage, MetricRecord as StorageMetricRecord


class PollingWorker:
    """
    Asyncio-based polling worker for device monitoring.

    Manages a pool of device adapters and polls each device at its
    configured interval. Provides failure isolation and duplicate prevention.
    """

    def __init__(
        self,
        max_concurrent: int = 10,
        metric_storage: Optional[MetricStorage] = None,
    ):
        """
        Initialize the polling worker.

        Args:
            max_concurrent: Maximum number of concurrent device polls.
            metric_storage: Metric storage instance (uses global if None).
        """
        self.max_concurrent = max_concurrent
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._storage = metric_storage or get_metric_storage()

        # Device registry: device_id -> adapter config
        self._device_configs: Dict[str, AdapterConnection] = {}
        self._device_intervals: Dict[str, int] = {}  # seconds
        self._device_last_polled: Dict[str, float] = {}

        # Worker state
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._lock = threading.Lock()
        self._worker_id: Optional[str] = None

        # Statistics
        self._stats = {
            "total_polls": 0,
            "successful_polls": 0,
            "failed_polls": 0,
            "metrics_collected": 0,
            "started_at": None,
        }

    def register_device(
        self,
        device_id: str,
        connection: AdapterConnection,
        interval_seconds: int = 60,
    ) -> None:
        """
        Register a device for polling.

        Args:
            device_id: Unique device identifier.
            connection: Adapter connection configuration.
            interval_seconds: Polling interval in seconds.
        """
        with self._lock:
            self._device_configs[device_id] = connection
            self._device_intervals[device_id] = interval_seconds
            self._device_last_polled[device_id] = 0.0

    def unregister_device(self, device_id: str) -> None:
        """Remove a device from polling."""
        with self._lock:
            self._device_configs.pop(device_id, None)
            self._device_intervals.pop(device_id, None)
            self._device_last_polled.pop(device_id, None)

    def get_registered_devices(self) -> List[str]:
        """Return list of registered device IDs."""
        with self._lock:
            return list(self._device_configs.keys())

    def get_device_interval(self, device_id: str) -> Optional[int]:
        """Return the polling interval for a device."""
        with self._lock:
            return self._device_intervals.get(device_id)

    def is_due_for_poll(self, device_id: str) -> bool:
        """Check if a device is due for polling based on its interval."""
        with self._lock:
            interval = self._device_intervals.get(device_id, 60)
            last_polled = self._device_last_polled.get(device_id, 0)
            return (time.time() - last_polled) >= interval

    async def start(self, worker_id: str = "default") -> None:
        """
        Start the polling worker loop.

        Args:
            worker_id: Unique worker identifier for duplicate prevention.
        """
        if self._running:
            raise RuntimeError(f"Polling worker already running (worker_id={self._worker_id})")

        self._worker_id = worker_id
        self._running = True
        self._stats["started_at"] = datetime.now(timezone.utc)

        # Start the polling loop as an asyncio task
        self._task = asyncio.create_task(self._polling_loop())
        print(f"[polling_worker] Worker '{worker_id}' started with {len(self._device_configs)} devices")

    async def stop(self) -> None:
        """Stop the polling worker gracefully."""
        if not self._running:
            return

        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

        print(f"[polling_worker] Worker '{self._worker_id}' stopped")

    def is_running(self) -> bool:
        """Return whether the worker is currently running."""
        return self._running

    def get_stats(self) -> Dict[str, Any]:
        """Return worker statistics."""
        return dict(self._stats)

    async def _polling_loop(self) -> None:
        """Main polling loop — runs as asyncio task."""
        while self._running:
            try:
                await self._poll_due_devices()
            except Exception as e:
                print(f"[polling_worker] Error in polling loop: {e}")

            # Short sleep before next check cycle
            await asyncio.sleep(5)

    async def _poll_due_devices(self) -> None:
        """Poll all devices that are due for polling."""
        # Get list of due devices
        due_devices: List[str] = []
        with self._lock:
            for device_id in self._device_configs:
                if self.is_due_for_poll(device_id):
                    due_devices.append(device_id)

        if not due_devices:
            return

        # Poll devices concurrently (limited by semaphore)
        tasks = [
            self._poll_single_device(device_id)
            for device_id in due_devices
        ]

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _poll_single_device(self, device_id: str) -> None:
        """Poll a single device and store its metrics."""
        async with self._semaphore:
            try:
                # Mark as polled
                with self._lock:
                    self._device_last_polled[device_id] = time.time()

                # Get connection config
                with self._lock:
                    connection = self._device_configs.get(device_id)

                if connection is None:
                    return

                # Create adapter based on protocol
                adapter = self._create_adapter(connection)
                if adapter is None:
                    self._stats["failed_polls"] += 1
                    return

                # Connect and collect metrics
                connected = await adapter.connect()
                if not connected:
                    self._stats["failed_polls"] += 1
                    print(f"[polling_worker] Failed to connect to device {device_id}: {adapter.last_error}")
                    await adapter.disconnect()
                    return

                # Collect metrics
                results = await adapter.collect_metrics()

                # Store metrics
                await self._store_metrics(device_id, results)

                # Update stats
                self._stats["total_polls"] += 1
                self._stats["successful_polls"] += 1
                self._stats["metrics_collected"] += len(results)

                await adapter.disconnect()

            except Exception as e:
                self._stats["total_polls"] += 1
                self._stats["failed_polls"] += 1
                print(f"[polling_worker] Error polling device {device_id}: {e}")

    def _create_adapter(self, connection: AdapterConnection) -> Optional[DeviceAdapter]:
        """Factory method to create the appropriate adapter."""
        protocol = connection.protocol.lower()

        if protocol == "icmp":
            return ICMPAdapter(connection)
        elif protocol in ("snmp_v1", "snmp_v2c", "snmp_v3"):
            return SNMPAdapter(connection)
        else:
            print(f"[polling_worker] Unsupported protocol: {protocol}")
            return None

    async def _store_metrics(self, device_id: str, results: List[MetricResult]) -> None:
        """Store metric results in the storage backend."""
        if not results:
            return

        storage_records = []
        for result in results:
            record = StorageMetricRecord(
                device_id=UUID(device_id) if self._is_valid_uuid(device_id) else UUID(int=0),
                capability_name=result.capability,
                value=result.value,
                unit=result.unit,
                collected_at=result.timestamp,
                source=result.source,
                metadata=result.metadata or {},
            )
            storage_records.append(record)

        self._storage.store_batch(storage_records)

    @staticmethod
    def _is_valid_uuid(value: str) -> bool:
        """Check if a string is a valid UUID."""
        try:
            UUID(value)
            return True
        except (ValueError, AttributeError):
            return False

    def get_worker_health(self) -> Dict[str, Any]:
        """Return worker health status."""
        return {
            "worker_id": self._worker_id,
            "running": self._running,
            "registered_devices": len(self._device_configs),
            "max_concurrent": self.max_concurrent,
            "stats": self.get_stats(),
        }


# Module-level singleton
_polling_worker: Optional[PollingWorker] = None


def get_polling_worker() -> PollingWorker:
    """Get the global polling worker instance."""
    global _polling_worker
    if _polling_worker is None:
        _polling_worker = PollingWorker()
    return _polling_worker


def set_polling_worker(worker: PollingWorker) -> None:
    """Set the global polling worker instance (for testing/injection)."""
    global _polling_worker
    _polling_worker = worker


# ─── End of Polling Worker ────────────────────────────────────────────────
