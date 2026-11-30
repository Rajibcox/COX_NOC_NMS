"""
Discovery Approval Workflow — Phase 7

Implements the approval workflow for discovered devices:
Discovered -> Identified -> Awaiting Approval -> Approved -> Registered -> Monitoring

CRITICAL: No automatic device registration without explicit approval.
"""

from typing import Optional, Dict, Any, List
from datetime import datetime
from uuid import UUID, uuid4
from dataclasses import dataclass, field
from enum import Enum

from discovery.scanner import DiscoveredDevice, DiscoveredDeviceStatus


class ApprovalAction(str, Enum):
    """Approval actions."""
    APPROVE = "approve"
    REJECT = "reject"
    REQUEST_MORE_INFO = "request_more_info"


@dataclass
class ApprovalRecord:
    """Record of an approval action."""
    id: UUID = field(default_factory=uuid4)
    discovered_device_id: UUID = None
    action: ApprovalAction = ApprovalAction.APPROVE
    reviewer_id: UUID = None
    reviewer_notes: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "discovered_device_id": str(self.discovered_device_id),
            "action": self.action.value,
            "reviewer_id": str(self.reviewer_id) if self.reviewer_id else None,
            "reviewer_notes": self.reviewer_notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ApprovalWorkflow:
    """
    Manages the device approval workflow.
    
    Workflow:
    1. DISCOVERED - Device found by scanner
    2. IDENTIFIED - Vendor/model identified, ready for review
    3. AWAITING_APPROVAL - Queued for admin review
    4. APPROVED -> REGISTERED -> MONITORING
    5. REJECTED -> Excluded from future scans
    """

    def __init__(self):
        self._devices: Dict[UUID, DiscoveredDevice] = {}
        self._approval_history: Dict[UUID, List[ApprovalRecord]] = {}

    def add_discovered_device(self, device: DiscoveredDevice) -> None:
        """Add a newly discovered device."""
        device.status = DiscoveredDeviceStatus.DISCOVERED
        self._devices[device.id] = device
        self._approval_history[device.id] = []

    def identify_device(
        self,
        device_id: UUID,
        vendor: Optional[str] = None,
        model: Optional[str] = None,
        firmware_version: Optional[str] = None,
    ) -> bool:
        """Mark device as identified with vendor/model info."""
        device = self._devices.get(device_id)
        if not device:
            return False
        
        if vendor:
            device.vendor = vendor
        if model:
            device.model = model
        if firmware_version:
            device.firmware_version = firmware_version
        
        device.status = DiscoveredDeviceStatus.IDENTIFIED
        device.identified_at = datetime.utcnow()
        device.updated_at = datetime.utcnow()
        return True

    def submit_for_approval(self, device_id: UUID) -> bool:
        """Submit identified device for approval."""
        device = self._devices.get(device_id)
        if not device or device.status != DiscoveredDeviceStatus.IDENTIFIED:
            return False
        
        device.status = DiscoveredDeviceStatus.AWAITING_APPROVAL
        device.updated_at = datetime.utcnow()
        return True

    def approve(
        self,
        device_id: UUID,
        reviewer_id: UUID,
        notes: Optional[str] = None,
    ) -> bool:
        """Approve a device for registration."""
        device = self._devices.get(device_id)
        if not device or device.status != DiscoveredDeviceStatus.AWAITING_APPROVAL:
            return False
        
        device.status = DiscoveredDeviceStatus.APPROVED
        device.approved_at = datetime.utcnow()
        device.approved_by = reviewer_id
        device.updated_at = datetime.utcnow()
        
        record = ApprovalRecord(
            discovered_device_id=device_id,
            action=ApprovalAction.APPROVE,
            reviewer_id=reviewer_id,
            reviewer_notes=notes,
        )
        self._approval_history[device_id].append(record)
        return True

    def reject(
        self,
        device_id: UUID,
        reviewer_id: UUID,
        notes: Optional[str] = None,
    ) -> bool:
        """Reject a device (excludes from future scans)."""
        device = self._devices.get(device_id)
        if not device or device.status not in (
            DiscoveredDeviceStatus.AWAITING_APPROVAL,
            DiscoveredDeviceStatus.IDENTIFIED,
        ):
            return False
        
        device.status = DiscoveredDeviceStatus.REJECTED
        device.updated_at = datetime.utcnow()
        
        record = ApprovalRecord(
            discovered_device_id=device_id,
            action=ApprovalAction.REJECT,
            reviewer_id=reviewer_id,
            reviewer_notes=notes,
        )
        self._approval_history[device_id].append(record)
        return True

    def request_more_info(
        self,
        device_id: UUID,
        reviewer_id: UUID,
        notes: str,
    ) -> bool:
        """Request more information before approval."""
        device = self._devices.get(device_id)
        if not device or device.status != DiscoveredDeviceStatus.AWAITING_APPROVAL:
            return False
        
        device.status = DiscoveredDeviceStatus.IDENTIFIED
        device.updated_at = datetime.utcnow()
        
        record = ApprovalRecord(
            discovered_device_id=device_id,
            action=ApprovalAction.REQUEST_MORE_INFO,
            reviewer_id=reviewer_id,
            reviewer_notes=notes,
        )
        self._approval_history[device_id].append(record)
        return True

    def register_device(
        self,
        device_id: UUID,
        registered_device_id: UUID,
    ) -> bool:
        """Mark device as registered in the asset inventory."""
        device = self._devices.get(device_id)
        if not device or device.status != DiscoveredDeviceStatus.APPROVED:
            return False
        
        device.status = DiscoveredDeviceStatus.REGISTERED
        device.registered_at = datetime.utcnow()
        device.registered_device_id = registered_device_id
        device.updated_at = datetime.utcnow()
        return True

    def get_device(self, device_id: UUID) -> Optional[DiscoveredDevice]:
        return self._devices.get(device_id)

    def list_by_status(self, status: DiscoveredDeviceStatus) -> List[DiscoveredDevice]:
        return [d for d in self._devices.values() if d.status == status]

    def list_pending_approval(self) -> List[DiscoveredDevice]:
        return self.list_by_status(DiscoveredDeviceStatus.AWAITING_APPROVAL)

    def get_approval_history(self, device_id: UUID) -> List[ApprovalRecord]:
        return self._approval_history.get(device_id, [])

    def get_stats(self) -> Dict[str, int]:
        stats = {}
        for status in DiscoveredDeviceStatus:
            stats[status.value] = len(self.list_by_status(status))
        return stats


# ─── End of Approval Workflow ────────────────────────────────────────────
