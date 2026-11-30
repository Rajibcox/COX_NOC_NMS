"""
Asset Model — Generic Asset Core (Phase 2)

Implements the generic managed asset model as specified in DATABASE_DESIGN.md.
Assets may represent routers, switches, OLTs, firewalls, servers, Wi-Fi routers,
environmental sensors, and other IP-connected infrastructure.

CRITICAL: This module depends on SQLAlchemy 2.0 being installed.
A pure-Python fallback is provided for environments where SQLAlchemy is not yet
available. When SQLAlchemy is installed, replace with a SQLAlchemy Model.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID, uuid4


# ─── Asset Category Enum ────────────────────────────────────────────────────

class AssetCategory:
    """Generic asset category values."""
    ROUTER = "router"
    SWITCH = "switch"
    OLT = "olt"
    ONT_ONU = "ont_onu"
    FIREWALL = "firewall"
    LOAD_BALANCER = "load_balancer"
    ACCESS_POINT = "access_point"
    WIFI_CONTROLLER = "wifi_controller"
    SERVER = "server"
    VM = "virtual_machine"
    HYPERVISOR = "hypervisor"
    STORAGE = "storage_device"
    NAS = "nas"
    UPS = "ups"
    POWER_SYSTEM = "power_system"
    ENVIRONMENTAL_SENSOR = "environmental_sensor"
    CCTV = "cctv"
    NVR = "nvr"
    NETWORK_SERVICE = "network_service"
    INTERNET_CONNECTION = "internet_connection"
    DNS_SERVICE = "dns_service"
    WEBSITE = "website"
    APPLICATION = "application"
    OTHER = "other"

    ALL = [
        ROUTER, SWITCH, OLT, ONT_ONU, FIREWALL, LOAD_BALANCER,
        ACCESS_POINT, WIFI_CONTROLLER, SERVER, VM, HYPERVISOR,
        STORAGE, NAS, UPS, POWER_SYSTEM, ENVIRONMENTAL_SENSOR,
        CCTV, NVR, NETWORK_SERVICE, INTERNET_CONNECTION, DNS_SERVICE,
        WEBSITE, APPLICATION, OTHER
    ]


# ─── Device Status Enum ────────────────────────────────────────────────────

class AssetStatus:
    """Device operational status."""
    ONLINE = "online"
    OFFLINE = "offline"
    UNREACHABLE = "unreachable"
    MAINTENANCE = "maintenance"
    DECOMMISSIONED = "decommissioned"
    DISCOVERED = "discovered"
    IDENTIFIED = "identified"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    REGISTERED = "registered"

    ALL = [
        ONLINE, OFFLINE, UNREACHABLE, MAINTENANCE, DECOMMISSIONED,
        DISCOVERED, IDENTIFIED, AWAITING_APPROVAL, APPROVED, REGISTERED
    ]


# ─── Asset Model ───────────────────────────────────────────────────────────

class Asset:
    """
    Generic managed asset representing any IP-connected infrastructure.

    Attributes:
        id: UUID — primary key
        organization_id: UUID — FK → organizations (tenant isolation)
        hostname: str — device hostname/identifier
        management_ip: str — management IP address or endpoint
        asset_category: str — one of AssetCategory values
        vendor: str — vendor name (MikroTik, Huawei, Cisco, etc.)
        model: str — device model
        firmware_version: str — firmware/software version
        serial_number: Optional[str] — serial number where available
        site_id: Optional[UUID] — FK → hierarchy_items (Site level)
        network_id: Optional[UUID] — FK → hierarchy_items (Network level)
        rack_id: Optional[UUID] — FK → hierarchy_items (Rack level)
        capability_profile_id: Optional[UUID] — FK → capability_profiles
        credential_id: Optional[UUID] — FK → credentials (encrypted reference)
        monitoring_policy_id: Optional[UUID] — FK → monitoring_policies
        status: str — one of AssetStatus values
        last_successful_communication: Optional[datetime]
        last_failure: Optional[datetime]
        discovery_status: str — manual/discovered/identified/etc.
        tags: List[str] — tags for classification
        custom_metadata: Dict[str, Any] — extensible metadata
        created_at: datetime
        updated_at: datetime
    """

    def __init__(
        self,
        hostname: str,
        management_ip: str,
        organization_id: UUID,
        asset_category: str = AssetCategory.OTHER,
        vendor: str = "Generic",
        model: str = "Unknown",
        firmware_version: str = "UNKNOWN",
        serial_number: Optional[str] = None,
        site_id: Optional[UUID] = None,
        network_id: Optional[UUID] = None,
        rack_id: Optional[UUID] = None,
        capability_profile_id: Optional[UUID] = None,
        credential_id: Optional[UUID] = None,
        monitoring_policy_id: Optional[UUID] = None,
        status: str = AssetStatus.OFFLINE,
        discovery_status: str = "manual",
        tags: Optional[List[str]] = None,
        custom_metadata: Optional[Dict[str, Any]] = None,
    ):
        # Validate category
        if asset_category not in AssetCategory.ALL:
            raise ValueError(f"Invalid asset_category: {asset_category}")
        # Validate status
        if status not in AssetStatus.ALL:
            raise ValueError(f"Invalid status: {status}")
        # Validate discovery_status
        if discovery_status not in ["manual", "discovered", "identified",
                                     "awaiting_approval", "approved", "registered"]:
            raise ValueError(f"Invalid discovery_status: {discovery_status}")

        self.id = uuid4()
        self.organization_id = organization_id
        self.hostname = hostname
        self.management_ip = management_ip
        self.asset_category = asset_category
        self.vendor = vendor
        self.model = model
        self.firmware_version = firmware_version
        self.serial_number = serial_number
        self.site_id = site_id
        self.network_id = network_id
        self.rack_id = rack_id
        self.capability_profile_id = capability_profile_id
        self.credential_id = credential_id
        self.monitoring_policy_id = monitoring_policy_id
        self.status = status
        self.discovery_status = discovery_status
        self.tags = tags or []
        self.custom_metadata = custom_metadata or {}
        self.last_successful_communication: Optional[datetime] = None
        self.last_failure: Optional[datetime] = None
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        """Serialize asset to dictionary for API responses."""
        return {
            "id": str(self.id),
            "hostname": self.hostname,
            "management_ip": self.management_ip,
            "asset_category": self.asset_category,
            "vendor": self.vendor,
            "model": self.model,
            "firmware_version": self.firmware_version,
            "serial_number": self.serial_number,
            "site_id": str(self.site_id) if self.site_id else None,
            "network_id": str(self.network_id) if self.network_id else None,
            "rack_id": str(self.rack_id) if self.rack_id else None,
            "capability_profile_id": str(self.capability_profile_id) if self.capability_profile_id else None,
            "credential_id": str(self.credential_id) if self.credential_id else None,
            "monitoring_policy_id": str(self.monitoring_policy_id) if self.monitoring_policy_id else None,
            "status": self.status,
            "last_successful_communication": self.last_successful_communication.isoformat() if self.last_successful_communication else None,
            "last_failure": self.last_failure.isoformat() if self.last_failure else None,
            "discovery_status": self.discovery_status,
            "tags": self.tags,
            "custom_metadata": self.custom_metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:
        return f"<Asset id={self.id} hostname={self.hostname} ip={self.management_ip} category={self.asset_category} status={self.status}>"


# ─── Asset CRUD (Pure-Python Fallback) ────────────────────────────────────

class AssetCRUD:
    """Pure-Python Asset CRUD operations — in-memory storage fallback."""

    def __init__(self):
        self._assets: dict = {}  # id -> Asset
        self._ip_index: dict = {}  # management_ip within org -> asset_id
        self._hostname_index: dict = {}  # hostname within org -> asset_id

    def create(
        self,
        hostname: str,
        management_ip: str,
        organization_id: UUID,
        asset_category: str = AssetCategory.OTHER,
        vendor: str = "Generic",
        model: str = "Unknown",
        firmware_version: str = "UNKNOWN",
        **kwargs,
    ) -> Asset:
        """Create a new asset."""
        asset = Asset(
            hostname=hostname,
            management_ip=management_ip,
            organization_id=organization_id,
            asset_category=asset_category,
            vendor=vendor,
            model=model,
            firmware_version=firmware_version,
            **kwargs,
        )

        # Validate unique IP within organization
        key = (str(organization_id), management_ip)
        if key in self._ip_index:
            raise ValueError(f"Asset with IP {management_ip} already exists in organization {organization_id}")

        self._assets[asset.id] = asset
        self._ip_index[key] = asset.id
        self._hostname_index[(str(organization_id), hostname)] = asset.id

        return asset

    def get_by_id(self, asset_id: UUID) -> Optional[Asset]:
        """Get asset by ID."""
        return self._assets.get(asset_id)

    def get_by_ip(self, management_ip: str, organization_id: UUID) -> Optional[Asset]:
        """Get asset by management IP within an organization."""
        key = (str(organization_id), management_ip)
        asset_id = self._ip_index.get(key)
        if asset_id:
            return self._assets.get(asset_id)
        return None

    def get_by_hostname(self, hostname: str, organization_id: UUID) -> Optional[Asset]:
        """Get asset by hostname within an organization."""
        asset_id = self._hostname_index.get((str(organization_id), hostname))
        if asset_id:
            return self._assets.get(asset_id)
        return None

    def list_by_organization(
        self,
        organization_id: UUID,
        category: Optional[str] = None,
        status: Optional[str] = None,
        vendor: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Asset]:
        """List assets for an organization with optional filtering."""
        results = []
        for asset in self._assets.values():
            if str(asset.organization_id) != str(organization_id):
                continue
            if category and asset.asset_category != category:
                continue
            if status and asset.status != status:
                continue
            if vendor and asset.vendor.lower() != vendor.lower():
                continue
            results.append(asset)

        # Sort by created_at descending
        results.sort(key=lambda a: a.created_at, reverse=True)
        return results[offset:offset + limit]

    def update(
        self,
        asset_id: UUID,
        **updates,
    ) -> Optional[Asset]:
        """Update an asset. Returns updated instance or None."""
        asset = self._assets.get(asset_id)
        if asset is None:
            return None

        # Update allowed fields
        allowed_fields = {
            "hostname", "management_ip", "asset_category", "vendor", "model",
            "firmware_version", "serial_number", "site_id", "network_id",
            "rack_id", "capability_profile_id", "credential_id",
            "monitoring_policy_id", "status", "discovery_status", "tags",
            "custom_metadata",
        }
        for key, value in updates.items():
            if key in allowed_fields:
                setattr(asset, key, value)

        asset.updated_at = datetime.utcnow()
        return asset

    def delete(self, asset_id: UUID) -> bool:
        """Delete an asset. Returns True if deleted."""
        asset = self._assets.pop(asset_id, None)
        if asset is None:
            return False

        # Clean up indexes
        key = (str(asset.organization_id), asset.management_ip)
        self._ip_index.pop(key, None)
        self._hostname_index.pop((str(asset.organization_id), asset.hostname), None)
        return True

    def count_by_organization(self, organization_id: UUID) -> int:
        """Count assets for an organization."""
        return sum(1 for a in self._assets.values() if str(a.organization_id) == str(organization_id))


# ─── SQLAlchemy Migration Path (Documentation) ────────────────────────────
#
# When SQLAlchemy 2.0 is installed (pip install sqlalchemy[asyncio]),
# replace this pure-Python implementation with:
#
# from sqlalchemy import Column, UUID, String, DateTime, ForeignKey, Enum, Index
# from sqlalchemy.sql import func
# from core.database import Base
# from uuid import uuid4
#
# class Asset(Base):
#     __tablename__ = "devices"
#
#     id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
#     organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
#     hostname = Column(String(255), nullable=False)
#     management_ip = Column(String(45), nullable=False, index=True)
#     asset_category = Column(String(50), nullable=False)
#     vendor = Column(String(100), nullable=False)
#     model = Column(String(100), nullable=False)
#     firmware_version = Column(String(100), nullable=True, default="UNKNOWN")
#     serial_number = Column(String(100), nullable=True)
#     site_id = Column(UUID(as_uuid=True), ForeignKey("hierarchy_items.id"), nullable=True)
#     network_id = Column(UUID(as_uuid=True), ForeignKey("hierarchy_items.id"), nullable=True)
#     rack_id = Column(UUID(as_uuid=True), ForeignKey("hierarchy_items.id"), nullable=True)
#     capability_profile_id = Column(UUID(as_uuid=True), ForeignKey("capability_profiles.id"), nullable=True)
#     credential_id = Column(UUID(as_uuid=True), ForeignKey("credentials.id"), nullable=True)
#     monitoring_policy_id = Column(UUID(as_uuid=True), ForeignKey("monitoring_policies.id"), nullable=True)
#     status = Column(String(30), nullable=False, default="offline", index=True)
#     last_successful_communication = Column(DateTime(timezone=True), nullable=True)
#     last_failure = Column(DateTime(timezone=True), nullable=True)
#     discovery_status = Column(String(30), nullable=False, default="manual")
#     tags = Column(JSON, default=list)
#     custom_metadata = Column(JSON, default=dict)
#     created_at = Column(DateTime(timezone=True), server_default=func.now())
#     updated_at = Column(DateTime(timezone=True), onupdate=func.now())
#
#     # Tenant isolation: composite index on (organization_id, management_ip)
#     __table_args__ = (
#         Index("ix_devices_org_ip", "organization_id", "management_ip", unique=True),
#     )


# ─── End of Asset Model ────────────────────────────────────────────────────
