"""
Change Request Models — Phase 9

Defines change requests, approvals, execution records, and controlled network operations.

CRITICAL: SQLAlchemy 2.0 dependency. Pure-Python fallback provided.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID, uuid4
from enum import Enum

# Re-export enums from engineer module for convenience
from app.models.engineer import (
    ChangeRequestStatus, ChangeRiskLevel, ApprovalType, OperationType,
    ChangeRiskLevel, ApprovalType, OperationType,
)


# ─── Change Request Model ──────────────────────────────────────────────────

class ChangeRequest:
    """
    Network change request with full lifecycle management.
    
    Attributes:
        id: UUID — primary key
        organization_id: UUID — FK → organizations
        title: str — change title
        description: Optional[str] — detailed description
        requested_by_id: UUID — FK → users/engineers
        proposed_changes: Dict[str, Any] — structured description of changes
        risk_classification: ChangeRiskLevel — low/medium/high/critical
        approval_type: ApprovalType — single/two_person/manager/etc.
        status: ChangeRequestStatus — lifecycle state
        proposed_start: Optional[datetime] — planned start time
        proposed_end: Optional[datetime] — planned end time
        approved_by_id: Optional[UUID] — FK → users/engineers (single approval)
        approved_at: Optional[datetime]
        two_person_approver_id: Optional[UUID] — second approver
        two_person_approved_at: Optional[datetime]
        scheduled_at: Optional[datetime] — when scheduled for execution
        implemented_at: Optional[datetime] — when actually executed
        completed_at: Optional[datetime] — when verified complete
        rollback_plan: Optional[str] — rollback procedure
        rollback_executed: bool
        rollback_executed_at: Optional[datetime]
        execution_log: List[Dict] — execution steps and results
        verification_results: Dict[str, Any] — post-execution verification
        created_at: datetime
        updated_at: datetime
    """

    def __init__(
        self,
        organization_id: UUID,
        title: str,
        requested_by_id: UUID,
        proposed_changes: Dict[str, Any],
        risk_classification: "ChangeRiskLevel" = "low",
        approval_type: "ApprovalType" = "single",
        description: Optional[str] = None,
        proposed_start: Optional[datetime] = None,
        proposed_end: Optional[datetime] = None,
    ):
        self.id = uuid4()
        self.organization_id = organization_id
        self.title = title
        self.description = description
        self.requested_by_id = requested_by_id
        self.proposed_changes = proposed_changes
        self.risk_classification = risk_classification
        self.approval_type = approval_type
        self.status = "draft"
        self.proposed_start = proposed_start
        self.proposed_end = proposed_end
        self.approved_by_id = None
        self.approved_at = None
        self.two_person_approver_id = None
        self.two_person_approved_at = None
        self.scheduled_at = None
        self.implemented_at = None
        self.completed_at = None
        self.rollback_plan = None
        self.rollback_executed = False
        self.rollback_executed_at = None
        self.execution_log = []
        self.verification_results = {}
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id),
            "title": self.title,
            "description": self.description,
            "requested_by_id": str(self.requested_by_id),
            "proposed_changes": self.proposed_changes,
            "risk_classification": self.risk_classification if isinstance(self.risk_classification, str) else self.risk_classification.value,
            "approval_type": self.approval_type if isinstance(self.approval_type, str) else self.approval_type.value,
            "status": self.status,
            "proposed_start": self.proposed_start.isoformat() if self.proposed_start else None,
            "proposed_end": self.proposed_end.isoformat() if self.proposed_end else None,
            "approved_by_id": str(self.approved_by_id) if self.approved_by_id else None,
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "two_person_approver_id": str(self.two_person_approver_id) if self.two_person_approver_id else None,
            "two_person_approved_at": self.two_person_approved_at.isoformat() if self.two_person_approved_at else None,
            "scheduled_at": self.scheduled_at.isoformat() if self.scheduled_at else None,
            "implemented_at": self.implemented_at.isoformat() if self.implemented_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "rollback_plan": self.rollback_plan,
            "rollback_executed": self.rollback_executed,
            "rollback_executed_at": self.rollback_executed_at.isoformat() if self.rollback_executed_at else None,
            "execution_log": self.execution_log,
            "verification_results": self.verification_results,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def submit(self) -> bool:
        """Submit change request for review."""
        if self.status != "draft":
            return False
        self.status = "submitted"
        self.updated_at = datetime.utcnow()
        return True

    def approve(self, approver_id: UUID, is_second_approver: bool = False) -> bool:
        """Approve the change request."""
        if self.status != "submitted" and self.status != "under_review":
            return False
        
        if self.approval_type == "two_person":
            if not is_second_approver and self.approved_by_id is None:
                self.approved_by_id = "approved"  # first approval
                self.updated_at = datetime.utcnow()
                return True
            elif is_second_approver and self.approved_by_id == "approved":
                self.two_person_approver_id = "approved"  # placeholder
                self.two_person_approved_at = datetime.utcnow()
                self.status = "approved"
                self.approved_at = datetime.utcnow()
                self.updated_at = datetime.utcnow()
                return True
        else:
            # Single approval
            self.approved_by_id = "approved"
            self.approved_at = datetime.utcnow()
            self.status = "approved"
            self.updated_at = datetime.utcnow()
            return True
        return False

    def reject(self, reason: str) -> bool:
        """Reject the change request."""
        if self.status not in ("submitted", "under_review"):
            return False
        self.status = "rejected"
        self.updated_at = datetime.utcnow()
        return True

    def schedule(self, scheduled_at: datetime) -> bool:
        """Schedule the change for execution."""
        if self.status != "approved":
            return False
        self.scheduled_at = scheduled_at
        self.status = "scheduled"
        self.updated_at = datetime.utcnow()
        return True

    def start_execution(self) -> bool:
        """Mark change as in progress."""
        if self.status != "scheduled":
            return False
        self.status = "in_progress"
        self.implemented_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        return True

    def log_execution_step(
        self,
        step: str,
        status: str,
        details: Optional[Dict] = None,
        executed_by: Optional[str] = None,
    ) -> None:
        """Log an execution step."""
        self.execution_log.append({
            "timestamp": datetime.utcnow().isoformat(),
            "step": step,
            "status": status,
            "details": details,
            "executed_by": executed_by,
        })
        self.updated_at = datetime.utcnow()

    def complete_execution(self, verification_results: Dict[str, Any]) -> bool:
        """Mark change as completed with verification."""
        if self.status != "in_progress":
            return False
        self.status = "completed"
        self.completed_at = datetime.utcnow()
        self.verification_results = verification_results
        self.updated_at = datetime.utcnow()
        return True

    def rollback(self, reason: str) -> bool:
        """Execute rollback."""
        if self.status not in ("completed", "in_progress"):
            return False
        self.status = "rolled_back"
        self.rollback_executed = True
        self.rollback_executed_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        return True


# ─── Approval Record ──────────────────────────────────────────────────────

class ChangeApproval:
    """
    Approval record for two-person approval workflow.
    
    Attributes:
        id: UUID — primary key
        change_request_id: UUID — FK → change_requests
        approver_id: UUID — FK → users/engineers
        approved_at: datetime
        approval_step: int — 1 or 2 for two-person
        notes: Optional[str]
    """

    def __init__(
        self,
        change_request_id: UUID,
        approver_id: UUID,
        approval_step: int,
        notes: Optional[str] = None,
    ):
        self.id = uuid4()
        self.change_request_id = change_request_id
        self.approver_id = approver_id
        self.approved_at = datetime.utcnow()
        self.approval_step = approval_step
        self.notes = notes

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "change_request_id": str(self.change_request_id),
            "approver_id": str(self.approver_id),
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "approval_step": self.approval_step,
            "notes": self.notes,
        }


# ─── Network Operation ────────────────────────────────────────────────────

class NetworkOperation:
    """
    Controlled network operation record.
    
    Every management operation (interface enable/disable, PPPoE disconnect, etc.)
    is recorded here with full audit trail.
    
    Attributes:
        id: UUID — primary key
        organization_id: UUID — FK → organizations
        change_request_id: Optional[UUID] — FK → change_requests
        operation_type: OperationType — type of operation
        target_device_id: UUID — FK → devices
        target_interface: Optional[str] — interface name
        parameters: Dict[str, Any] — operation parameters
        executed_by: UUID — FK → engineers
        status: str — pending/executing/completed/failed/rolled_back
        started_at: Optional[datetime]
        completed_at: Optional[datetime]
        result: Optional[Dict] — operation result
        error: Optional[str]
        verification_results: Dict[str, Any]
        approved_by: Optional[UUID] — approver for risky operations
        created_at: datetime
        updated_at: datetime
    """

    def __init__(
        self,
        organization_id: UUID,
        operation_type: "OperationType",
        target_device_id: UUID,
        target_interface: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None,
        executed_by: UUID = None,
        change_request_id: Optional[UUID] = None,
    ):
        self.id = uuid4()
        self.organization_id = organization_id
        self.change_request_id = change_request_id
        self.operation_type = operation_type
        self.target_device_id = target_device_id
        self.target_interface = target_interface
        self.parameters = parameters or {}
        self.executed_by = executed_by
        self.status = "pending"
        self.started_at = None
        self.completed_at = None
        self.result = None
        self.error = None
        self.verification_results = {}
        self.approved_by = None
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id),
            "change_request_id": str(self.change_request_id) if self.change_request_id else None,
            "operation_type": self.operation_type if isinstance(self.operation_type, str) else self.operation_type.value,
            "target_device_id": str(self.target_device_id),
            "target_interface": self.target_interface,
            "parameters": self.parameters,
            "executed_by": str(self.executed_by) if self.executed_by else None,
            "status": self.status,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "result": self.result,
            "error": self.error,
            "verification_results": self.verification_results,
            "approved_by": str(self.approved_by) if self.approved_by else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def start(self, approved_by: Optional[UUID] = None) -> bool:
        """Start the operation."""
        if self.status != "pending":
            return False
        self.status = "executing"
        self.started_at = datetime.utcnow()
        self.approved_by = approved_by
        self.updated_at = datetime.utcnow()
        return True

    def complete(self, result: Dict[str, Any], verification: Optional[Dict] = None) -> bool:
        """Mark operation as completed."""
        if self.status != "executing":
            return False
        self.status = "completed"
        self.completed_at = datetime.utcnow()
        self.result = result
        if verification:
            self.verification_results = verification
        self.updated_at = datetime.utcnow()
        return True

    def fail(self, error: str) -> bool:
        """Mark operation as failed."""
        if self.status not in ("pending", "executing"):
            return False
        self.status = "failed"
        self.error = error
        self.completed_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        return True


# ─── Pure-Python CRUD (Fallback) ──────────────────────────────────────────

class ChangeRequestCRUD:
    """Pure-Python ChangeRequest CRUD operations."""

    def __init__(self):
        self._changes: Dict[UUID, ChangeRequest] = {}

    def create(
        self,
        organization_id: UUID,
        title: str,
        requested_by_id: UUID,
        proposed_changes: Dict[str, Any],
        risk_classification: str = "low",
        approval_type: str = "single",
        description: Optional[str] = None,
        proposed_start: Optional[datetime] = None,
        proposed_end: Optional[datetime] = None,
    ) -> ChangeRequest:
        cr = ChangeRequest(
            organization_id=organization_id,
            title=title,
            requested_by_id=requested_by_id,
            proposed_changes=proposed_changes,
            risk_classification=risk_classification,
            approval_type=approval_type,
            description=description,
            proposed_start=proposed_start,
            proposed_end=proposed_end,
        )
        self._changes[cr.id] = cr
        return cr

    def get_by_id(self, cr_id: UUID) -> Optional[ChangeRequest]:
        return self._changes.get(cr_id)

    def list_by_organization(
        self,
        organization_id: UUID,
        status: Optional[str] = None,
        risk: Optional[str] = None,
    ) -> List[ChangeRequest]:
        results = []
        for cr in self._changes.values():
            if str(cr.organization_id) != str(organization_id):
                continue
            if status and cr.status != status:
                continue
            results.append(cr)
        results.sort(key=lambda c: c.created_at, reverse=True)
        return results

    def list_pending_approval(self, organization_id: UUID) -> List[ChangeRequest]:
        return [cr for cr in self._changes.values()
                if str(cr.organization_id) == str(organization_id)
                and cr.status in ("submitted", "under_review")]


# ─── End of Change Request Models ────────────────────────────────────────
