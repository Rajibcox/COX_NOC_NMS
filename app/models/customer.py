"""
Customer Models — Phase 6

Defines the customer identity model and session tracking.
Supports correlation between PPPoE, DHCP, IP, MAC, ONT/ONU, OLT PON port, and office/site.

CRITICAL: SQLAlchemy 2.0 dependency. Pure-Python fallback provided.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID, uuid4
from enum import Enum


class SessionStatus(str, Enum):
    """Customer session status."""
    ONLINE = "online"
    OFFLINE = "offline"
    UNKNOWN = "unknown"
    STALE = "stale"
    UNSUPPORTED = "unsupported"


class Customer:
    """
    Customer/subscriber identity model.
    
    Attributes:
        id: UUID — primary key
        organization_id: UUID — FK → organizations (tenant isolation)
        customer_id: str — unique subscriber identifier within organization
        name: Optional[str] — customer name
        description: Optional[str] — notes
        created_at: datetime
        updated_at: datetime
    """

    def __init__(
        self,
        organization_id: UUID,
        customer_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ):
        self.id = uuid4()
        self.organization_id = organization_id
        self.customer_id = customer_id
        self.name = name
        self.description = description
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id),
            "customer_id": self.customer_id,
            "name": self.name,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:
        return f"<Customer id={self.id} customer_id={self.customer_id}>"


class CustomerSession:
    """
    Customer session tracking (PPPoE, DHCP, etc.).
    
    Attributes:
        id: UUID — primary key
        customer_id: UUID — FK → customers
        device_id: UUID — FK → devices (serving router/OLT)
        ip_address: str — assigned IP address
        mac_address: Optional[str] — MAC address
        pppoe_username: Optional[str] — PPPoE username
        session_type: str — "pppoe", "dhcp", "static", "unknown"
        status: SessionStatus — online/offline/unknown/stale/unsupported
        first_seen_at: datetime — first session detection
        last_seen_at: datetime — last session activity
        office_site_id: Optional[UUID] — FK → hierarchy_items (office/site)
        bandwidth_rx_bytes: Optional[int] — RX bytes in current session
        bandwidth_tx_bytes: Optional[int] — TX bytes in current session
        metadata: Dict[str, Any] — additional correlation data
        created_at: datetime
        updated_at: datetime
    """

    def __init__(
        self,
        customer_id: UUID,
        device_id: UUID,
        ip_address: str,
        mac_address: Optional[str] = None,
        pppoe_username: Optional[str] = None,
        session_type: str = "unknown",
        status: SessionStatus = SessionStatus.OFFLINE,
        office_site_id: Optional[UUID] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.id = uuid4()
        self.customer_id = customer_id
        self.device_id = device_id
        self.ip_address = ip_address
        self.mac_address = mac_address
        self.pppoe_username = pppoe_username
        self.session_type = session_type
        self.status = status
        self.first_seen_at = datetime.utcnow()
        self.last_seen_at = datetime.utcnow()
        self.office_site_id = office_site_id
        self.bandwidth_rx_bytes = 0
        self.bandwidth_tx_bytes = 0
        self.metadata = metadata or {}
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "customer_id": str(self.customer_id),
            "device_id": str(self.device_id),
            "ip_address": self.ip_address,
            "mac_address": self.mac_address,
            "pppoe_username": self.pppoe_username,
            "session_type": self.session_type,
            "status": self.status.value,
            "first_seen_at": self.first_seen_at.isoformat() if self.first_seen_at else None,
            "last_seen_at": self.last_seen_at.isoformat() if self.last_seen_at else None,
            "office_site_id": str(self.office_site_id) if self.office_site_id else None,
            "bandwidth_rx_bytes": self.bandwidth_rx_bytes,
            "bandwidth_tx_bytes": self.bandwidth_tx_bytes,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def update_activity(self) -> None:
        """Update last seen timestamp."""
        self.last_seen_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def add_bandwidth(self, rx: int = 0, tx: int = 0) -> None:
        """Add bandwidth to session counters."""
        self.bandwidth_rx_bytes = (self.bandwidth_rx_bytes or 0) + rx
        self.bandwidth_tx_bytes = (self.bandwidth_tx_bytes or 0) + tx

    def __repr__(self) -> str:
        return f"<CustomerSession id={self.id} customer={self.customer_id} ip={self.ip_address} status={self.status.value}>"


# ─── Pure-Python CRUD (Fallback) ────────────────────────────────────────

class CustomerCRUD:
    """Pure-Python Customer CRUD operations."""

    def __init__(self):
        self._customers: Dict[UUID, Customer] = {}
        self._cust_id_index: Dict[str, UUID] = {}  # (org_id, customer_id) -> id

    def create(
        self,
        organization_id: UUID,
        customer_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Customer:
        customer = Customer(organization_id, customer_id, name, description)
        self._customers[customer.id] = customer
        self._cust_id_index[(str(organization_id), customer_id)] = customer.id
        return customer

    def get_by_id(self, customer_id: UUID) -> Optional[Customer]:
        return self._customers.get(customer_id)

    def get_by_customer_id(self, customer_id: str, organization_id: UUID) -> Optional[Customer]:
        key = (str(organization_id), customer_id)
        cid = self._cust_id_index.get(key)
        if cid:
            return self._customers.get(cid)
        return None

    def list_by_organization(self, organization_id: UUID, limit: int = 100, offset: int = 0) -> List[Customer]:
        results = [c for c in self._customers.values() if str(c.organization_id) == str(organization_id)]
        results.sort(key=lambda c: c.customer_id)
        return results[offset:offset + limit]

    def update(self, customer_id: UUID, **updates) -> Optional[Customer]:
        customer = self._customers.get(customer_id)
        if customer is None:
            return None
        allowed = {"name", "description"}
        for k, v in updates.items():
            if k in allowed:
                setattr(customer, k, v)
        customer.updated_at = datetime.utcnow()
        return customer

    def delete(self, customer_id: UUID) -> bool:
        customer = self._customers.pop(customer_id, None)
        if customer:
            self._cust_id_index.pop((str(customer.organization_id), customer.customer_id), None)
            return True
        return False


class CustomerSessionCRUD:
    """Pure-Python CustomerSession CRUD operations."""

    def __init__(self):
        self._sessions: Dict[UUID, CustomerSession] = {}
        self._session_index: Dict[str, UUID] = {}  # (device_id, ip) -> session_id
        self._customer_sessions: Dict[UUID, List[UUID]] = {}  # customer_id -> [session_ids]

    def create(
        self,
        customer_id: UUID,
        device_id: UUID,
        ip_address: str,
        mac_address: Optional[str] = None,
        pppoe_username: Optional[str] = None,
        session_type: str = "unknown",
        status: SessionStatus = SessionStatus.OFFLINE,
        office_site_id: Optional[UUID] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> CustomerSession:
        session = CustomerSession(
            customer_id=customer_id,
            device_id=device_id,
            ip_address=ip_address,
            mac_address=mac_address,
            pppoe_username=pppoe_username,
            session_type=session_type,
            status=status,
            office_site_id=office_site_id,
        )
        self._sessions[session.id] = session
        self._session_index[(str(device_id), ip_address)] = session.id
        if customer_id not in self._customer_sessions:
            self._customer_sessions[customer_id] = []
        self._customer_sessions[customer_id].append(session.id)
        return session

    def get_by_id(self, session_id: UUID) -> Optional[CustomerSession]:
        return self._sessions.get(session_id)

    def get_by_ip_device(self, device_id: UUID, ip_address: str) -> Optional[CustomerSession]:
        sid = self._session_index.get((str(device_id), ip_address))
        if sid:
            return self._sessions.get(sid)
        return None

    def get_by_customer(self, customer_id: UUID) -> List[CustomerSession]:
        session_ids = self._customer_sessions.get(customer_id, [])
        return [self._sessions[sid] for sid in session_ids if sid in self._sessions]

    def list_by_device(self, device_id: UUID, status: Optional[SessionStatus] = None) -> List[CustomerSession]:
        results = [s for s in self._sessions.values() if str(s.device_id) == str(device_id)]
        if status:
            results = [s for s in results if s.status == status]
        results.sort(key=lambda s: s.last_seen_at, reverse=True)
        return results

    def list_by_office_site(self, office_site_id: UUID, status: Optional[SessionStatus] = None) -> List[CustomerSession]:
        results = [s for s in self._sessions.values() if str(s.office_site_id) == str(office_site_id)]
        if status:
            results = [s for s in results if s.status == status]
        results.sort(key=lambda s: s.last_seen_at, reverse=True)
        return results

    def list_online_by_office(self, office_site_id: UUID) -> List[CustomerSession]:
        return self.list_by_office_site(office_site_id, SessionStatus.ONLINE)

    def count_online_by_office(self, office_site_id: UUID) -> int:
        return len(self.list_online_by_office(office_site_id))

    def update(self, session_id: UUID, **updates) -> Optional[CustomerSession]:
        session = self._sessions.get(session_id)
        if session is None:
            return None
        allowed = {"ip_address", "mac_address", "pppoe_username", "session_type", "status", "office_site_id", "metadata"}
        for k, v in updates.items():
            if k in allowed:
                setattr(session, k, v)
        session.updated_at = datetime.utcnow()
        return session

    def delete(self, session_id: UUID) -> bool:
        session = self._sessions.pop(session_id, None)
        if session:
            self._session_index.pop((str(session.device_id), session.ip_address), None)
            if session.customer_id in self._customer_sessions:
                self._customer_sessions[session.customer_id] = [
                    sid for sid in self._customer_sessions[session.customer_id] if sid != session_id
                ]
            return True
        return False


# ─── End of Customer Models ────────────────────────────────────────────
