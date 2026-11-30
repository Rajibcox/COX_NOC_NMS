"""
Engineer and Change Management Models — Phase 9

Defines engineer accounts, roles, shifts, tasks, maintenance schedules,
change requests, approvals, and controlled network operations.

CRITICAL: SQLAlchemy 2.0 dependency. Pure-Python fallback provided.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, time
from uuid import UUID, uuid4
from enum import Enum


class EngineerRole(str, Enum):
    """Engineer role definitions."""
    PLATFORM_SUPER_ADMIN = "platform_super_admin"
    ORGANIZATION_ADMIN = "organization_admin"
    NOC_MANAGER = "noc_manager"
    SENIOR_NETWORK_ENGINEER = "senior_network_engineer"
    NETWORK_ENGINEER = "network_engineer"
    MONITORING_OPERATOR = "monitoring_operator"
    READ_ONLY_VIEWER = "read_only_viewer"


class ShiftType(str, Enum):
    """Shift types."""
    DAY = "day"
    NIGHT = "night"
    ROTATING = "rotating"
    ON_CALL = "on_call"


class TaskStatus(str, Enum):
    """Task status."""
    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ESCALATED = "escalated"


class TaskPriority(str, Enum):
    """Task priority."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class MaintenanceType(str, Enum):
    """Maintenance window type."""
    PLANNED = "planned"
    EMERGENCY = "emergency"
    RECURRING = "recurring"


class ChangeRequestStatus(str, Enum):
    """Change request lifecycle states."""
    DRAFT = "draft"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    CANCELLED = "cancelled"


class ChangeRiskLevel(str, Enum):
    """Change risk classification."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ApprovalType(str, Enum):
    """Approval workflow type."""
    SINGLE = "single"
    TWO_PERSON = "two_person"
    MANAGER = "manager"
    NOC_MANAGER = "noc_manager"
    EMERGENCY = "emergency"


class OperationType(str, Enum):
    """Network operation types."""
    INTERFACE_ENABLE = "interface_enable"
    INTERFACE_DISABLE = "interface_disable"
    PPPOE_DISCONNECT = "pppoe_disconnect"
    VLAN_CREATE = "vlan_create"
    VLAN_DELETE = "vlan_delete"
    VLAN_MODIFY = "vlan_modify"
    CONFIG_BACKUP = "config_backup"
    CONFIG_DEPLOY = "config_deploy"
    DEVICE_REBOOT = "device_reboot"
    CUSTOM_COMMAND = "custom_command"


# ─── Engineer Model ───────────────────────────────────────────────────────

class Engineer:
    """
    Engineer account linked to a user with NOC-specific attributes.
    
    Attributes:
        id: UUID — primary key
        organization_id: UUID — FK → organizations
        user_id: UUID — FK → users (unique)
        employee_id: Optional[str] — external HR system ID
        full_name: str — engineer's full name
        email: Optional[str] — contact email
        phone: Optional[str] — contact phone
        role: EngineerRole — NOC role
        default_shift_id: Optional[UUID] — FK → shifts
        is_active: bool
        hire_date: Optional[datetime]
        created_at: datetime
        updated_at: datetime
    """

    def __init__(
        self,
        organization_id: UUID,
        user_id: UUID,
        full_name: str,
        role: EngineerRole = EngineerRole.NETWORK_ENGINEER,
        employee_id: Optional[str] = None,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        default_shift_id: Optional[UUID] = None,
        is_active: bool = True,
        hire_date: Optional[datetime] = None,
    ):
        self.id = uuid4()
        self.organization_id = organization_id
        self.user_id = user_id
        self.employee_id = employee_id
        self.full_name = full_name
        self.email = email
        self.phone = phone
        self.role = role
        self.default_shift_id = default_shift_id
        self.is_active = is_active
        self.hire_date = hire_date
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id),
            "user_id": str(self.user_id),
            "employee_id": self.employee_id,
            "full_name": self.full_name,
            "email": self.email,
            "phone": self.phone,
            "role": self.role.value if isinstance(self.role, EngineerRole) else self.role,
            "default_shift_id": str(self.default_shift_id) if self.default_shift_id else None,
            "is_active": self.is_active,
            "hire_date": self.hire_date.isoformat() if self.hire_date else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:
        return f"<Engineer id={self.id} name={self.full_name} role={self.role}>"


# ─── Shift Model ──────────────────────────────────────────────────────────

class Shift:
    """
    Shift definition for duty roster.
    
    Attributes:
        id: UUID — primary key
        organization_id: UUID — FK → organizations
        name: str — shift name (e.g., "Day Shift", "Night Shift")
        description: Optional[str]
        start_time: time — shift start time
        end_time: time — shift end time
        days_of_week: List[int] — day indices [0=Mon, 6=Sun]
        shift_type: ShiftType — type of shift
        is_active: bool
        created_at: datetime
        updated_at: datetime
    """

    def __init__(
        self,
        organization_id: UUID,
        name: str,
        start_time: time,
        end_time: time,
        days_of_week: List[int],
        description: Optional[str] = None,
        shift_type: ShiftType = ShiftType.DAY,
        is_active: bool = True,
    ):
        self.id = uuid4()
        self.organization_id = organization_id
        self.name = name
        self.description = description
        self.start_time = start_time
        self.end_time = end_time
        self.days_of_week = days_of_week
        self.shift_type = shift_type
        self.is_active = is_active
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id),
            "name": self.name,
            "description": self.description,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "days_of_week": self.days_of_week,
            "shift_type": self.shift_type.value if isinstance(self.shift_type, ShiftType) else self.shift_type,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:
        return f"<Shift id={self.id} name={self.name} type={self.shift_type}>"


# ─── Engineer Availability ─────────────────────────────────────────────────

class EngineerAvailability:
    """
    Engineer availability for specific dates (overrides default shift).
    
    Attributes:
        id: UUID — primary key
        engineer_id: UUID — FK → engineers
        date: date — specific date
        is_available: bool
        shift_id: Optional[UUID] — override shift
        notes: Optional[str]
        created_at: datetime
        updated_at: datetime
    """

    def __init__(
        self,
        engineer_id: UUID,
        date: datetime,
        is_available: bool = True,
        shift_id: Optional[UUID] = None,
        notes: Optional[str] = None,
    ):
        self.id = uuid4()
        self.engineer_id = engineer_id
        self.date = date.date() if isinstance(date, datetime) else date
        self.is_available = is_available
        self.shift_id = shift_id
        self.notes = notes
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "engineer_id": str(self.engineer_id),
            "date": self.date.isoformat() if self.date else None,
            "is_available": self.is_available,
            "shift_id": str(self.shift_id) if self.shift_id else None,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ─── Task Model ───────────────────────────────────────────────────────────

class Task:
    """
    Task assignment for engineers.
    
    Attributes:
        id: UUID — primary key
        organization_id: UUID — FK → organizations
        title: str — task title
        description: Optional[str]
        assigned_to: UUID — FK → engineers
        created_by: UUID — FK → users/engineers
        status: TaskStatus — current status
        priority: TaskPriority — priority level
        related_incident_id: Optional[UUID] — FK → incidents
        related_change_id: Optional[UUID] — FK → change_requests
        due_at: Optional[datetime]
        started_at: Optional[datetime]
        completed_at: Optional[datetime]
        estimated_hours: Optional[float]
        actual_hours: Optional[float]
        notes: Optional[str]
        created_at: datetime
        updated_at: datetime
    """

    def __init__(
        self,
        organization_id: UUID,
        title: str,
        assigned_to: UUID,
        created_by: UUID,
        description: Optional[str] = None,
        priority: TaskPriority = TaskPriority.MEDIUM,
        related_incident_id: Optional[UUID] = None,
        related_change_id: Optional[UUID] = None,
        due_at: Optional[datetime] = None,
        estimated_hours: Optional[float] = None,
    ):
        self.id = uuid4()
        self.organization_id = organization_id
        self.title = title
        self.description = description
        self.assigned_to = assigned_to
        self.created_by = created_by
        self.status = TaskStatus.PENDING
        self.priority = priority
        self.related_incident_id = related_incident_id
        self.related_change_id = None
        self.due_at = due_at
        self.started_at = None
        self.completed_at = None
        self.estimated_hours = estimated_hours
        self.actual_hours = None
        self.notes = None
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id),
            "title": self.title,
            "description": self.description,
            "assigned_to": str(self.assigned_to),
            "created_by": str(self.created_by),
            "status": self.status.value if isinstance(self.status, TaskStatus) else self.status,
            "priority": self.priority.value if isinstance(self.priority, TaskPriority) else self.priority,
            "related_incident_id": str(self.related_incident_id) if self.related_incident_id else None,
            "related_change_id": str(self.related_change_id) if self.related_change_id else None,
            "due_at": self.due_at.isoformat() if self.due_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "estimated_hours": self.estimated_hours,
            "actual_hours": self.actual_hours,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def start(self) -> None:
        self.status = TaskStatus.IN_PROGRESS
        self.started_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def complete(self) -> None:
        self.status = TaskStatus.COMPLETED
        self.completed_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()


# ─── Maintenance Window Model ─────────────────────────────────────────────

class MaintenanceWindow:
    """
    Scheduled maintenance window.
    
    Attributes:
        id: UUID — primary key
        organization_id: UUID — FK → organizations
        name: str — maintenance name
        description: Optional[str]
        maintenance_type: MaintenanceType — type of maintenance
        start_at: datetime — start time
        end_at: datetime — end time
        recurring_cron: Optional[str] — cron expression for recurring
        affected_devices: List[UUID] — devices affected
        affected_services: List[UUID] — services affected
        affected_sites: List[UUID] — sites affected
        responsible_engineer_id: Optional[UUID] — FK → engineers
        status: str — pending/active/completed/cancelled
        created_by: UUID — FK → users/engineers
        created_at: datetime
        updated_at: datetime
    """

    def __init__(
        self,
        organization_id: UUID,
        name: str,
        start_at: datetime,
        end_at: datetime,
        maintenance_type: MaintenanceType = MaintenanceType.PLANNED,
        created_by: UUID = None,
        description: Optional[str] = None,
        recurring_cron: Optional[str] = None,
        affected_devices: Optional[List[UUID]] = None,
        affected_services: Optional[List[UUID]] = None,
        affected_sites: Optional[List[UUID]] = None,
        responsible_engineer_id: Optional[UUID] = None,
    ):
        self.id = uuid4()
        self.organization_id = organization_id
        self.name = name
        self.description = description
        self.maintenance_type = maintenance_type
        self.start_at = start_at
        self.end_at = end_at
        self.recurring_cron = recurring_cron
        self.affected_devices = affected_devices or []
        self.affected_services = affected_services or []
        self.affected_sites = affected_sites or []
        self.responsible_engineer_id = responsible_engineer_id
        self.status = "pending"
        self.created_by = created_by
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id),
            "name": self.name,
            "description": self.description,
            "maintenance_type": self.maintenance_type.value if isinstance(self.maintenance_type, MaintenanceType) else self.maintenance_type,
            "start_at": self.start_at.isoformat() if self.start_at else None,
            "end_at": self.end_at.isoformat() if self.end_at else None,
            "recurring_cron": self.recurring_cron,
            "affected_devices": [str(d) for d in self.affected_devices],
            "affected_services": [str(s) for s in self.affected_services],
            "affected_sites": [str(s) for s in self.affected_sites],
            "responsible_engineer_id": str(self.responsible_engineer_id) if self.responsible_engineer_id else None,
            "status": self.status,
            "created_by": str(self.created_by) if self.created_by else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def is_active(self, at_time: Optional[datetime] = None) -> bool:
        """Check if maintenance window is active at given time."""
        if at_time is None:
            at_time = datetime.utcnow()
        return self.status == "active" and self.start_at <= at_time <= self.end_at


# ─── Pure-Python CRUD (Fallback) ──────────────────────────────────────────

class EngineerCRUD:
    """Pure-Python Engineer CRUD operations."""

    def __init__(self):
        self._engineers: Dict[UUID, Engineer] = {}
        self._user_index: Dict[UUID, UUID] = {}  # user_id -> engineer_id

    def create(
        self,
        organization_id: UUID,
        user_id: UUID,
        full_name: str,
        role: EngineerRole = EngineerRole.NETWORK_ENGINEER,
        employee_id: Optional[str] = None,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        default_shift_id: Optional[UUID] = None,
        is_active: bool = True,
        hire_date: Optional[datetime] = None,
    ) -> Engineer:
        engineer = Engineer(
            organization_id=organization_id,
            user_id=user_id,
            full_name=full_name,
            role=role,
            employee_id=employee_id,
            email=email,
            phone=phone,
            default_shift_id=default_shift_id,
            is_active=is_active,
            hire_date=hire_date,
        )
        self._engineers[engineer.id] = engineer
        self._user_index[user_id] = engineer.id
        return engineer

    def get_by_id(self, engineer_id: UUID) -> Optional[Engineer]:
        return self._engineers.get(engineer_id)

    def get_by_user_id(self, user_id: UUID) -> Optional[Engineer]:
        eid = self._user_index.get(user_id)
        if eid:
            return self._engineers.get(eid)
        return None

    def list_by_organization(
        self,
        organization_id: UUID,
        is_active: Optional[bool] = None,
        role: Optional[EngineerRole] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Engineer]:
        results = []
        for eng in self._engineers.values():
            if str(eng.organization_id) != str(organization_id):
                continue
            if is_active is not None and eng.is_active != is_active:
                continue
            if role and eng.role != role:
                continue
            results.append(eng)
        results.sort(key=lambda e: e.full_name)
        return results[offset:offset + limit]


class ShiftCRUD:
    """Pure-Python Shift CRUD operations."""

    def __init__(self):
        self._shifts: Dict[UUID, Shift] = {}

    def create(
        self,
        organization_id: UUID,
        name: str,
        start_time: time,
        end_time: time,
        days_of_week: List[int],
        description: Optional[str] = None,
        shift_type: ShiftType = ShiftType.DAY,
        is_active: bool = True,
    ) -> Shift:
        shift = Shift(
            organization_id=organization_id,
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

    def get_by_id(self, shift_id: UUID) -> Optional[Shift]:
        return self._shifts.get(shift_id)

    def list_by_organization(
        self,
        organization_id: UUID,
        is_active: Optional[bool] = None,
        shift_type: Optional[ShiftType] = None,
    ) -> List[Shift]:
        results = []
        for shift in self._shifts.values():
            if str(shift.organization_id) != str(organization_id):
                continue
            if is_active is not None and shift.is_active != is_active:
                continue
            if shift_type and shift.shift_type != shift_type:
                continue
            results.append(shift)
        results.sort(key=lambda s: (s.days_of_week[0] if s.days_of_week else 7, s.start_time))
        return results


class TaskCRUD:
    """Pure-Python Task CRUD operations."""

    def __init__(self):
        self._tasks: Dict[UUID, Task] = {}

    def create(
        self,
        organization_id: UUID,
        title: str,
        assigned_to: UUID,
        created_by: UUID,
        description: Optional[str] = None,
        priority: TaskPriority = TaskPriority.MEDIUM,
        related_incident_id: Optional[UUID] = None,
        related_change_id: Optional[UUID] = None,
        due_at: Optional[datetime] = None,
        estimated_hours: Optional[float] = None,
    ) -> Task:
        task = Task(
            organization_id=organization_id,
            title=title,
            assigned_to=assigned_to,
            created_by=created_by,
            description=description,
            priority=priority,
            related_incident_id=related_incident_id,
            related_change_id=related_change_id,
            due_at=due_at,
            estimated_hours=estimated_hours,
        )
        self._tasks[task.id] = task
        return task

    def get_by_id(self, task_id: UUID) -> Optional[Task]:
        return self._tasks.get(task_id)

    def list_by_assignee(
        self,
        assigned_to: UUID,
        status: Optional[TaskStatus] = None,
        priority: Optional[TaskPriority] = None,
    ) -> List[Task]:
        results = []
        for task in self._tasks.values():
            if str(task.assigned_to) != str(assigned_to):
                continue
            if status and task.status != status:
                continue
            if priority and task.priority != priority:
                continue
            results.append(task)
        results.sort(key=lambda t: (t.priority.value if isinstance(t.priority, TaskPriority) else t.priority, t.due_at or datetime.max))
        return results

    def list_by_organization(
        self,
        organization_id: UUID,
        status: Optional[TaskStatus] = None,
        priority: Optional[TaskPriority] = None,
    ) -> List[Task]:
        results = []
        for task in self._tasks.values():
            if str(task.organization_id) != str(organization_id):
                continue
            if status and task.status != status:
                continue
            if priority and task.priority != priority:
                continue
            results.append(task)
        results.sort(key=lambda t: (t.created_at or datetime.min), reverse=True)
        return results


class MaintenanceCRUD:
    """Pure-Python Maintenance Window CRUD operations."""

    def __init__(self):
        self._maintenance: Dict[UUID, MaintenanceWindow] = {}

    def create(
        self,
        organization_id: UUID,
        name: str,
        start_at: datetime,
        end_at: datetime,
        maintenance_type: MaintenanceType = MaintenanceType.PLANNED,
        created_by: UUID = None,
        description: Optional[str] = None,
        recurring_cron: Optional[str] = None,
        affected_devices: Optional[List[UUID]] = None,
        affected_services: Optional[List[UUID]] = None,
        affected_sites: Optional[List[UUID]] = None,
        responsible_engineer_id: Optional[UUID] = None,
    ) -> MaintenanceWindow:
        mw = MaintenanceWindow(
            organization_id=organization_id,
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
        )
        self._maintenance[mw.id] = mw
        return mw

    def get_by_id(self, mw_id: UUID) -> Optional[MaintenanceWindow]:
        return self._maintenance.get(mw_id)

    def list_by_organization(
        self,
        organization_id: UUID,
        status: Optional[str] = None,
        start_from: Optional[datetime] = None,
        start_to: Optional[datetime] = None,
    ) -> List[MaintenanceWindow]:
        results = []
        for mw in self._maintenance.values():
            if str(mw.organization_id) != str(organization_id):
                continue
            if status and mw.status != status:
                continue
            if start_from and mw.start_at < start_from:
                continue
            if start_to and mw.start_at > start_to:
                continue
            results.append(mw)
        results.sort(key=lambda m: m.start_at)
        return results

    def get_active_now(self, organization_id: UUID) -> List[MaintenanceWindow]:
        now = datetime.utcnow()
        return [mw for mw in self._maintenance.values()
                if str(mw.organization_id) == str(organization_id)
                and mw.start_at <= now <= mw.end_at
                and mw.status == "active"]


# ─── SQLAlchemy Migration Path (Documentation) ────────────────────────────

# class Engineer(Base):
#     __tablename__ = "engineers"
#     id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
#     organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
#     user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, unique=True)
#     employee_id = Column(String(100), nullable=True)
#     full_name = Column(String(255), nullable=False)
#     email = Column(String(255), nullable=True)
#     phone = Column(String(50), nullable=True)
#     role = Column(Enum(EngineerRole), nullable=False)
#     default_shift_id = Column(UUID(as_uuid=True), ForeignKey("shifts.id"), nullable=True)
#     is_active = Column(Boolean, default=True)
#     hire_date = Column(Date, nullable=True)
#     created_at = Column(DateTime(timezone=True), server_default=func.now())
#     updated_at = Column(DateTime(timezone=True), onupdate=func.now())

# class Shift(Base):
#     __tablename__ = "shifts"
#     id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
#     organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
#     name = Column(String(255), nullable=False)
#     description = Column(String(1024), nullable=True)
#     start_time = Column(Time, nullable=False)
#     end_time = Column(Time, nullable=False)
#     days_of_week = Column(ARRAY(Integer), nullable=False)
#     shift_type = Column(Enum(ShiftType), nullable=False)
#     is_active = Column(Boolean, default=True)
#     created_at = Column(DateTime(timezone=True), server_default=func.now())
#     updated_at = Column(DateTime(timezone=True), onupdate=func.now())

# class Task(Base):
#     __tablename__ = "tasks"
#     id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
#     organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
#     title = Column(String(255), nullable=False)
#     description = Column(String(2048), nullable=True)
#     assigned_to = Column(UUID(as_uuid=True), ForeignKey("engineers.id"), nullable=False, index=True)
#     created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
#     status = Column(Enum(TaskStatus), nullable=False, default=TaskStatus.PENDING)
#     priority = Column(Enum(TaskPriority), nullable=False, default=TaskPriority.MEDIUM)
#     related_incident_id = Column(UUID(as_uuid=True), ForeignKey("incidents.id"), nullable=True)
#     related_change_id = Column(UUID(as_uuid=True), ForeignKey("change_requests.id"), nullable=True)
#     due_at = Column(DateTime(timezone=True), nullable=True)
#     started_at = Column(DateTime(timezone=True), nullable=True)
#     completed_at = Column(DateTime(timezone=True), nullable=True)
#     estimated_hours = Column(Float, nullable=True)
#     actual_hours = Column(Float, nullable=True)
#     notes = Column(String(2048), nullable=True)
#     created_at = Column(DateTime(timezone=True), server_default=func.now())
#     updated_at = Column(DateTime(timezone=True), onupdate=func.now())

# class MaintenanceWindow(Base):
#     __tablename__ = "maintenance_windows"
#     id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
#     organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
#     name = Column(String(255), nullable=False)
#     description = Column(String(1024), nullable=True)
#     maintenance_type = Column(Enum(MaintenanceType), nullable=False)
#     start_at = Column(DateTime(timezone=True), nullable=False, index=True)
#     end_at = Column(DateTime(timezone=True), nullable=False, index=True)
#     recurring_cron = Column(String(100), nullable=True)
#     affected_devices = Column(ARRAY(UUID(as_uuid=True)), default=[])
#     affected_services = Column(ARRAY(UUID(as_uuid=True)), default=[])
#     affected_sites = Column(ARRAY(UUID(as_uuid=True)), default=[])
#     responsible_engineer_id = Column(UUID(as_uuid=True), ForeignKey("engineers.id"), nullable=True)
#     status = Column(String(50), nullable=False, default="pending")
#     created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
#     created_at = Column(DateTime(timezone=True), server_default=func.now())
#     updated_at = Column(DateTime(timezone=True), onupdate=func.now())


# ─── End of Engineer Models ──────────────────────────────────────────────
