"""
Change Management Engine — Phase 9

Orchestrates change requests, approvals, execution, and controlled network operations.
Enforces approval workflows, risk-based controls, and audit trails.

CRITICAL: Read-only default mode. No automatic network modifications.
"""

from typing import Optional, Dict, Any, List, Dict
from datetime import datetime, timedelta, time
from uuid import UUID, uuid4
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List

from app.models.change_request import (
    ChangeRequest, ChangeApproval, NetworkOperation,
    ChangeRequestStatus, ChangeRiskLevel, ApprovalType, OperationType,
)
from app.models.engineer import (
    Engineer, Shift, Task, MaintenanceWindow,
    EngineerRole, TaskStatus, TaskPriority, MaintenanceType,
)


class ChangeManagementEngine:
    """
    Central engine for change management workflows.
    
    Coordinates:
    - Change request lifecycle
    - Approval workflows (single/two-person)
    - Scheduling and execution
    - Controlled network operations
    - Audit trails
    """

    def __init__(self, organization_id: UUID):
        self.organization_id = organization_id
        
        # Storage
        self._change_requests: Dict[UUID, ChangeRequest] = {}
        self._approvals: Dict[UUID, List[ChangeApproval]] = {}
        self._network_operations: Dict[UUID, NetworkOperation] = {}
        
        # Emergency kill switch
        self._emergency_kill_switch = False

    # ─── Change Request Management ────────────────────────────────────────

    def create_change_request(
        self,
        title: str,
        requested_by_id: UUID,
        proposed_changes: Dict[str, Any],
        risk_classification: str = "low",
        approval_type: str = "single",
        description: Optional[str] = None,
        proposed_start: Optional[datetime] = None,
        proposed_end: Optional[datetime] = None,
    ) -> ChangeRequest:
        """Create a new change request in draft state."""
        cr = ChangeRequest(
            organization_id=self.organization_id,
            title=title,
            requested_by_id=requested_by_id,
            proposed_changes=proposed_changes,
            risk_classification=risk_classification,
            approval_type=approval_type,
            description=description,
            proposed_start=proposed_start,
            proposed_end=proposed_end,
        )
        self._change_requests[cr.id] = cr
        return cr

    def submit_for_review(self, cr_id: UUID) -> bool:
        """Submit a draft change request for review."""
        cr = self._change_requests.get(cr_id)
        if not cr or cr.status != "draft":
            return False
        
        cr.submit()
        return True

    def approve_change(
        self,
        cr_id: UUID,
        approver_id: UUID,
        is_second_approver: bool = False,
        notes: Optional[str] = None,
    ) -> bool:
        """Approve a change request (supports two-person approval)."""
        cr = self._change_requests.get(cr_id)
        if not cr or cr.status not in ("submitted", "under_review"):
            return False
        
        # Determine if this is the second approver
        is_second = False
        if cr.approval_type == "two_person":
            if cr.approved_by_id is None:
                is_second = False  # first approver
            elif cr.approved_by_id is not None and cr.two_person_approver_id is None:
                is_second = True  # second approver
        
        if cr.approve(cr.requested_by_id, is_second_approver=is_second):
            # Record approval
            approval = ChangeApproval(
                change_request_id=cr.id,
                approver_id=approver_id,
                approval_step=2 if cr.approval_type == "two_person" and cr.approved_by_id is not None else 1,
                notes=notes,
            )
            if cr.id not in self._approvals:
                self._approvals[cr.id] = []
            self._approvals[cr.id].append(approval)
            return True
        
        return False

    def reject_change(self, cr_id: UUID, reason: str) -> bool:
        """Reject a change request."""
        cr = self._change_requests.get(cr_id)
        if not cr or cr.status not in ("submitted", "under_review"):
            return False
        return cr.reject(reason)

    def schedule_change(self, cr_id: UUID, scheduled_at: datetime) -> bool:
        """Schedule an approved change for execution."""
        cr = self._change_requests.get(cr_id)
        if not cr:
            return False
        return cr.schedule(scheduled_at)

    def start_execution(self, cr_id: UUID) -> bool:
        """Start executing a scheduled change."""
        cr = self._change_requests.get(cr_id)
        if not cr or cr.status != "scheduled":
            return False
        return cr.start_execution()

    def log_execution_step(
        self,
        cr_id: UUID,
        step: str,
        status: str,
        details: Optional[Dict] = None,
        executed_by: Optional[str] = None,
    ) -> bool:
        """Log an execution step."""
        cr = self._change_requests.get(cr_id)
        if not cr or cr.status != "in_progress":
            return False
        cr.log_execution_step(step, status, details, executed_by)
        return True

    def complete_change(
        self,
        cr_id: UUID,
        verification_results: Dict[str, Any],
    ) -> bool:
        """Complete a change with verification."""
        cr = self._change_requests.get(cr_id)
        if not cr or cr.status != "in_progress":
            return False
        return cr.complete_execution(verification_results)

    def rollback_change(self, cr_id: UUID, reason: str) -> bool:
        """Rollback a change."""
        cr = self._change_requests.get(cr_id)
        if not cr:
            return False
        return cr.rollback("Manual rollback: " + reason)

    # ─── Controlled Network Operations ──────────────────────────────────

    def create_network_operation(
        self,
        operation_type: str,
        target_device_id: UUID,
        target_interface: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None,
        executed_by: UUID = None,
        change_request_id: Optional[UUID] = None,
    ) -> Optional[NetworkOperation]:
        """Create a controlled network operation."""
        # Check emergency kill switch
        if self._emergency_kill_switch:
            return None  # Operations blocked - kill switch active
        
        op = NetworkOperation(
            organization_id=self.organization_id,
            operation_type=operation_type,
            target_device_id=target_device_id,
            target_interface=target_interface,
            parameters=parameters,
            executed_by=executed_by,
            change_request_id=change_request_id,
        )
        self._network_operations[op.id] = op
        return op

    def execute_network_operation(
        self,
        op_id: UUID,
        approved_by: Optional[UUID] = None,
    ) -> bool:
        """Execute a network operation (requires approval for risky ops)."""
        op = self._network_operations.get(op_id)
        if not op or op.status != "pending":
            return False
        
        # Check kill switch
        from change_management.engine import is_global_kill_switch_active
        if self._emergency_kill_switch or is_global_kill_switch_active():
            op.fail("Emergency kill switch activated")
            return False
        
        # For risky operations, require approval
        risky_ops = ["device_reboot", "config_deploy", "interface_disable", "vlan_delete"]
        if op.operation_type in risky_ops and not approved_by:
            return False  # Requires explicit approval
        
        return op.start(approved_by=approved_by)

    def complete_network_operation(
        self,
        op_id: UUID,
        result: Dict[str, Any],
        verification: Optional[Dict] = None,
    ) -> bool:
        """Complete a network operation with verification."""
        op = self._network_operations.get(op_id)
        if not op or op.status != "executing":
            return False
        return op.complete(result, verification)

    def fail_network_operation(self, op_id: UUID, error: str) -> bool:
        """Mark a network operation as failed."""
        op = self._network_operations.get(op_id)
        if not op:
            return False
        return op.fail(error)

    # ─── Emergency Kill Switch ──────────────────────────────────────────

    def activate_kill_switch(self, reason: str) -> None:
        """Activate emergency kill switch - blocks all network operations."""
        self._emergency_kill_switch = True
        # Cancel all pending operations
        for op in self._network_operations.values():
            if op.status in ("pending", "executing"):
                op.fail("Emergency kill switch activated: " + reason)

    def deactivate_kill_switch(self) -> None:
        """Deactivate emergency kill switch."""
        self._emergency_kill_switch = False

    def is_kill_switch_active(self) -> bool:
        return self._emergency_kill_switch

    # ─── Query Methods ──────────────────────────────────────────────────

    def get_change_request(self, cr_id: UUID) -> Optional[ChangeRequest]:
        return self._change_requests.get(cr_id)

    def get_change_requests(
        self,
        status: Optional[str] = None,
        risk: Optional[str] = None,
    ) -> List[ChangeRequest]:
        results = list(self._change_requests.values())
        if status:
            results = [cr for cr in results if cr.status == status]
        return results

    def get_pending_approvals(self) -> List[ChangeRequest]:
        return [cr for cr in self._change_requests.values()
                if cr.status in ("submitted", "under_review")]

    def get_approval_history(self, cr_id: UUID) -> List[ChangeApproval]:
        return self._approvals.get(cr_id, [])

    def get_network_operation(self, op_id: UUID) -> Optional[NetworkOperation]:
        return self._network_operations.get(op_id)

    def get_network_operations(
        self,
        status: Optional[str] = None,
        device_id: Optional[UUID] = None,
    ) -> List[NetworkOperation]:
        results = list(self._network_operations.values())
        if status:
            results = [op for op in results if op.status == status]
        if device_id:
            results = [op for op in results if op.target_device_id == device_id]
        return results


class EngineerManagementEngine:
    """
    Manages engineer accounts, shifts, availability, and tasks.
    """

    def __init__(self, organization_id: UUID):
        self.organization_id = organization_id
        
        self._engineers: Dict[UUID, Engineer] = {}
        self._shifts: Dict[UUID, Shift] = {}
        self._tasks: Dict[UUID, Task] = {}
        self._maintenance_windows: Dict[UUID, MaintenanceWindow] = {}
        self._availability: Dict[UUID, List] = {}  # engineer_id -> list of availability

    # ─── Engineer Management ────────────────────────────────────────────

    def create_engineer(
        self,
        user_id: UUID,
        full_name: str,
        role: str = "network_engineer",
        employee_id: Optional[str] = None,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        default_shift_id: Optional[UUID] = None,
        is_active: bool = True,
        hire_date: Optional[datetime] = None,
    ) -> Engineer:
        engineer = Engineer(
            organization_id=self.organization_id,
            user_id=user_id,
            full_name=full_name,
            role=role,
            employee_id=employee_id,
            email=email,
            phone=phone,
            default_shift_id=default_shift_id,
            is_active=is_active,
        )
        self._engineers[engineer.id] = engineer
        return engineer

    def get_engineer(self, engineer_id: UUID) -> Optional[Engineer]:
        return self._engineers.get(engineer_id)

    def get_engineer_by_user_id(self, user_id: UUID) -> Optional[Engineer]:
        for eng in self._engineers.values():
            if str(eng.user_id) == str(user_id):
                return eng
        return None

    def list_engineers(
        self,
        role: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> List[Engineer]:
        results = list(self._engineers.values())
        if role:
            results = [e for e in results if e.role == role]
        if is_active is not None:
            results = [e for e in results if e.is_active == is_active]
        return results

    # ─── Shift Management ────────────────────────────────────────────────

    def create_shift(
        self,
        name: str,
        start_time: time,
        end_time: time,
        days_of_week: List[int],
        description: Optional[str] = None,
        shift_type: str = "day",
        is_active: bool = True,
    ) -> Shift:
        shift = Shift(
            organization_id=self.organization_id,
            name=name,
            start_time=start_time,
            end_time=end_time,
            days_of_week=days_of_week,
            description=description,
            shift_type=shift_type,
            is_active=is_active,
        )
        self._shifts[shift.id] = shift
        return shift

    def get_shift(self, shift_id: UUID) -> Optional[Shift]:
        return self._shifts.get(shift_id)

    def list_shifts(self, is_active: Optional[bool] = None) -> List[Shift]:
        results = list(self._shifts.values())
        if is_active is not None:
            results = [s for s in results if s.is_active == is_active]
        return results

    def assign_default_shift(self, engineer_id: UUID, shift_id: UUID) -> bool:
        engineer = self._engineers.get(engineer_id)
        shift = self._shifts.get(shift_id)
        if not engineer or not shift:
            return False
        engineer.default_shift_id = shift_id
        engineer.updated_at = datetime.utcnow()
        return True

    # ─── Engineer Availability ──────────────────────────────────────────

    def set_availability(
        self,
        engineer_id: UUID,
        date: datetime,
        is_available: bool = True,
        shift_id: Optional[UUID] = None,
        notes: Optional[str] = None,
    ) -> bool:
        """Set engineer availability for a specific date."""
        engineer = self._engineers.get(engineer_id)
        if not engineer:
            return False
        
        avail = {
            "engineer_id": engineer_id,
            "date": date.date() if isinstance(date, datetime) else date,
            "is_available": is_available,
            "shift_id": shift_id,
            "notes": notes,
        }
        
        if engineer_id not in self._availability:
            self._availability[engineer_id] = []
        
        # Remove existing availability for this date
        self._availability[engineer_id] = [
            a for a in self._availability[engineer_id]
            if a["date"] != date.date()
        ]
        self._availability[engineer_id].append(avail)
        return True

    def get_availability(self, engineer_id: UUID, date: datetime) -> Optional[Dict]:
        """Get engineer availability for a specific date."""
        avails = self._availability.get(engineer_id, [])
        for a in avails:
            if a["date"] == date.date():
                return a
        return None

    def is_engineer_on_duty(self, engineer_id: UUID, at_time: datetime) -> bool:
        """Check if engineer is on duty at a given time."""
        avail = self.get_availability(engineer_id, at_time)
        if avail:
            return avail["is_available"]
        
        # Fall back to default shift
        engineer = self._engineers.get(engineer_id)
        if not engineer or not engineer.default_shift_id:
            return False
        
        shift = self._shifts.get(engineer.default_shift_id)
        if not shift or not shift.is_active:
            return False
        
        # Check day of week
        if at_time.weekday() not in shift.days_of_week:
            return False
        
        # Check time
        current_time = at_time.time()
        return shift.start_time <= current_time <= shift.end_time

    def get_on_duty_engineers(self, at_time: datetime, role: Optional[str] = None) -> List[Engineer]:
        """Get all engineers on duty at a given time."""
        results = []
        for eng in self._engineers.values():
            if not eng.is_active:
                continue
            if role and eng.role != role:
                continue
            if self.is_engineer_on_duty(eng.id, at_time):
                results.append(eng)
        return results

    # ─── Task Management ────────────────────────────────────────────────

    def create_task(
        self,
        title: str,
        assigned_to: UUID,
        created_by: UUID,
        description: Optional[str] = None,
        priority: str = "medium",
        related_incident_id: Optional[UUID] = None,
        related_change_id: Optional[UUID] = None,
        due_at: Optional[datetime] = None,
        estimated_hours: Optional[float] = None,
    ) -> Task:
        task = Task(
            organization_id=self.organization_id,
            title=title,
            assigned_to=assigned_to,
            created_by=created_by,
            description=description,
            priority=priority,
            related_incident_id=related_incident_id,
            due_at=due_at,
            estimated_hours=estimated_hours,
        )
        self._tasks[task.id] = task
        return task

    def get_task(self, task_id: UUID) -> Optional[Task]:
        return self._tasks.get(task_id)

    def list_tasks(
        self,
        assigned_to: Optional[UUID] = None,
        status: Optional[str] = None,
        priority: Optional[str] = None,
    ) -> List[Task]:
        results = list(self._tasks.values())
        if assigned_to:
            results = [t for t in results if str(t.assigned_to) == str(assigned_to)]
        if status:
            results = [t for t in results if t.status == status]
        return results

    # ─── Maintenance Windows ────────────────────────────────────────────

    def create_maintenance_window(
        self,
        name: str,
        start_at: datetime,
        end_at: datetime,
        maintenance_type: str = "planned",
        created_by: UUID = None,
        description: Optional[str] = None,
        recurring_cron: Optional[str] = None,
        affected_devices: Optional[List[UUID]] = None,
        affected_services: Optional[List[UUID]] = None,
        affected_sites: Optional[List[UUID]] = None,
        responsible_engineer_id: Optional[UUID] = None,
    ) -> MaintenanceWindow:
        mw = MaintenanceWindow(
            organization_id=self.organization_id,
            name=name,
            start_at=start_at,
            end_at=end_at,
            maintenance_type=maintenance_type,
            created_by=created_by,
            description=description,
            recurring_cron=recurring_cron,
            affected_devices=affected_devices,
            affected_services=affected_services,
            affected_sites=affected_sites,
            responsible_engineer_id=responsible_engineer_id,
        )
        self._maintenance_windows[mw.id] = mw
        return mw

    def get_maintenance_window(self, mw_id: UUID) -> Optional[MaintenanceWindow]:
        return self._maintenance_windows.get(mw_id)

    def list_maintenance_windows(
        self,
        status: Optional[str] = None,
        start_from: Optional[datetime] = None,
        start_to: Optional[datetime] = None,
    ) -> List[MaintenanceWindow]:
        results = list(self._maintenance_windows.values())
        if status:
            results = [m for m in results if m.status == status]
        if start_from:
            results = [m for m in results if m.start_at >= start_from]
        if start_to:
            results = [m for m in results if m.start_at <= start_to]
        results.sort(key=lambda m: m.start_at)
        return results

    def get_active_maintenance(self, at_time: Optional[datetime] = None) -> List[MaintenanceWindow]:
        if at_time is None:
            at_time = datetime.utcnow()
        return [mw for mw in self._maintenance_windows.values()
                if mw.start_at <= at_time <= mw.end_at and mw.status == "active"]


# ─── Emergency Kill Switch (Global) ────────────────────────────────────

# Global kill switch state (could be persisted to DB in production)
_global_kill_switch = False
_kill_switch_reason: Optional[str] = None
_kill_switch_activated_by: Optional[UUID] = None
_kill_switch_activated_at: Optional[datetime] = None


def activate_global_kill_switch(reason: str, activated_by: UUID) -> None:
    """Activate global emergency kill switch."""
    global _global_kill_switch, _kill_switch_reason, _kill_switch_activated_by, _kill_switch_activated_at
    _global_kill_switch = True
    _kill_switch_reason = reason
    _kill_switch_activated_by = activated_by
    _kill_switch_activated_at = datetime.utcnow()


def deactivate_global_kill_switch() -> None:
    """Deactivate global emergency kill switch."""
    global _global_kill_switch, _kill_switch_reason, _kill_switch_activated_by, _kill_switch_activated_at
    _global_kill_switch = False
    _kill_switch_reason = None
    _kill_switch_activated_by = None
    _kill_switch_activated_at = None


def is_global_kill_switch_active() -> bool:
    return _global_kill_switch


def get_kill_switch_status() -> Dict[str, Any]:
    return {
        "active": _global_kill_switch,
        "reason": _kill_switch_reason,
        "activated_by": str(_kill_switch_activated_by) if _kill_switch_activated_by else None,
        "activated_at": _kill_switch_activated_at.isoformat() if _kill_switch_activated_at else None,
    }


# ─── End of Change Management Engine ────────────────────────────────────
