"""
Organization Model — Network NOC Platform

CRITICAL: This module depends on SQLAlchemy 2.0 being installed.
In the current sandboxed environment, SQLAlchemy is not available due to
network restrictions. This module is documented for deployment-time use.

When SQLAlchemy is available (pip install sqlalchemy[asyncio]), this module
provides the Organization model and CRUD operations as specified in
DATABASE_DESIGN.md.
"""

from typing import Optional, List
from uuid import UUID, uuid4

# ─── Placeholder Organization Class ───────────────────────────────────────
# 
# This will be replaced by a SQLAlchemy 2.0 Model when the dependency is available.
# The class definition here documents the interface and provides a pure-Python
# fallback for environments where SQLAlchemy is not yet installed.

class Organization:
    """
    Organization model representing a tenant in the multi-tenant NOC platform.
    
    Attributes (will be database columns when SQLAlchemy Model is used):
        id: UUID — primary key
        name: str — unique organization name (within platform)
        description: str — optional description
        platform_admin_id: UUID — reference to the user who is platform admin
        is_active: bool — whether the organization is active
        created_at: datetime — timestamp
        updated_at: datetime — timestamp
    
    Note: In production, this will be a SQLAlchemy 2.0 Model with:
        - organization_id as PK
        - organization_name with unique constraint per platform
        - organization_description (nullable)
        - platform_admin_id as FK → users table
        - is_active boolean default True
        - created_at/updated_at timestamps
        - Index on name for lookups
    """
    
    def __init__(self, name: str, description: Optional[str] = None, 
                 platform_admin_id: Optional[UUID] = None, is_active: bool = True):
        self.id = uuid4()
        self.name = name
        self.description = description
        self.platform_admin_id = platform_admin_id
        self.is_active = is_active
        self.created_at = None  # Will be set by SQLAlchemy default
        self.updated_at = None  # Will be set by SQLAlchemy default


# ─── Pure-Python Organization CRUD (fallback for non-SQLAlchemy environments) ────────

class OrganizationCRUD:
    """Pure-Python Organization CRUD operations — uses in-memory storage as fallback."""
    
    def __init__(self):
        self._organizations: dict = {}  # id -> Organization
        self._name_index: dict = {}    # name -> organization_id
    
    def create(self, name: str, description: Optional[str] = None,
               platform_admin_id: Optional[UUID] = None, is_active: bool = True) -> Organization:
        """Create a new organization. Returns the Organization instance."""
        org = Organization(name=name, description=description,
                          platform_admin_id=platform_admin_id, is_active=is_active)
        self._organizations[org.id] = org
        self._name_index[name] = org.id
        return org
    
    def get_by_id(self, org_id: UUID) -> Optional[Organization]:
        """Get organization by ID."""
        return self._organizations.get(org_id)
    
    def get_by_name(self, name: str) -> Optional[Organization]:
        """Get organization by name."""
        org_id = self._name_index.get(name)
        if org_id:
            return self._organizations.get(org_id)
        return None
    
    def get_all_active(self) -> List[Organization]:
        """Get all active organizations."""
        return [org for org in self._organizations.values() if org.is_active]
    
    def get_all(self) -> List[Organization]:
        """Get all organizations regardless of status."""
        return list(self._organizations.values())
    
    def update(self, org_id: UUID, name: Optional[str] = None,
               description: Optional[str] = None, is_active: Optional[bool] = None) -> Optional[Organization]:
        """Update an organization. Returns the updated instance or None."""
        org = self._organizations.get(org_id)
        if org is None:
            return None
        if name is not None:
            org.name = name
            # Update name index — remove old entry, add new
            if org.name in self._name_index:
                del self._name_index[org.name]
            self._name_index[org.name] = org_id
        if description is not None:
            org.description = description
        if is_active is not None:
            org.is_active = is_active
        org.updated_at = None  # placeholder
        return org
    
    def delete(self, org_id: UUID) -> bool:
        """Delete an organization. Returns True if deleted, False if not found."""
        org = self._organizations.pop(org_id, None)
        if org is not None:
            # Remove from name index
            if org.name in self._name_index:
                del self._name_index[org.name]
            return True
        return False


# ─── Migration Note ─────────────────────────────────────────────────────────
#
# When SQLAlchemy 2.0 is installed (pip install sqlalchemy[asyncio]),
# replace this pure-Python implementation with a SQLAlchemy Model:
#
# from sqlalchemy import Column, UUID, String, Boolean, DateTime, UniqueConstraint
# from sqlalchemy.sql import func
# from core.database import Base  # declarative base
#
# class Organization(Base):
#     __tablename__ = "organizations"
#     __table_args__ = (UniqueConstraint("name", name="uq_organization_name"),)
#     
#     id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
#     name = Column(String(255), nullable=False, unique=True)
#     description = Column(String(1024), nullable=True)
#     platform_admin_id = Column(UUID(as_uuid=True), nullable=True)
#     is_active = Column(Boolean, default=True)
#     created_at = Column(DateTime(timezone=True), server_default=func.now())
#     updated_at = Column(DateTime(timezone=True), onupdate=func.now())
#     
#     # Relationships (will be defined when full model is set up)
#     # admin = relationship("User", foreign_keys=[platform_admin_id])


# ─── End of Organization Model ─────────────────────────────────────────────
