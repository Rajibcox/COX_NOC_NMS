"""
Hierarchy Model — Flexible Network Hierarchy (Phase 2)

Implements configurable hierarchy: Organization → Region → Site → Network → Rack → Device.
Not every organization needs to use every level. Supports custom site classifications.

CRITICAL: SQLAlchemy 2.0 dependency. Pure-Python fallback provided.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID, uuid4


class HierarchyLevel:
    """Hierarchy level type constants."""
    ORGANIZATION = "organization"
    REGION = "region"
    SITE = "site"
    NETWORK = "network"
    RACK = "rack"
    DEVICE = "device"

    ALL = [ORGANIZATION, REGION, SITE, NETWORK, RACK, DEVICE]


class HierarchyItem:
    """
    A node in the organization hierarchy (Region, Site, Network, Rack).

    Attributes:
        id: UUID — primary key
        organization_id: UUID — FK → organizations
        level: str — one of HierarchyLevel values
        parent_id: Optional[UUID] — FK → hierarchy_items (self-referential)
        name: str — display name
        description: Optional[str]
        metadata: Dict[str, Any] — custom metadata (e.g., address, coordinates)
        is_active: bool
        created_at: datetime
        updated_at: datetime
    """

    def __init__(
        self,
        name: str,
        organization_id: UUID,
        level: str,
        parent_id: Optional[UUID] = None,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        is_active: bool = True,
    ):
        if level not in HierarchyLevel.ALL:
            raise ValueError(f"Invalid hierarchy level: {level}")

        self.id = uuid4()
        self.name = name
        self.organization_id = organization_id
        self.level = level
        self.parent_id = parent_id
        self.description = description
        self.metadata = metadata or {}
        self.is_active = is_active
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "name": self.name,
            "organization_id": str(self.organization_id),
            "level": self.level,
            "parent_id": str(self.parent_id) if self.parent_id else None,
            "description": self.description,
            "metadata": self.metadata,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:
        return f"<HierarchyItem id={self.id} name={self.name} level={self.level}>"


# ─── Hierarchy CRUD (Pure-Python Fallback) ────────────────────────────────

class HierarchyCRUD:
    """Pure-Python Hierarchy CRUD operations — in-memory storage fallback."""

    def __init__(self):
        self._items: dict = {}  # id -> HierarchyItem
        self._children_index: dict = {}  # string parent_id -> list of child ids

    def create(
        self,
        name: str,
        organization_id: UUID,
        level: str,
        parent_id: Optional[UUID] = None,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        is_active: bool = True,
    ) -> HierarchyItem:
        """Create a new hierarchy item."""
        item = HierarchyItem(
            name=name,
            organization_id=organization_id,
            level=level,
            parent_id=parent_id,
            description=description,
            metadata=metadata,
            is_active=is_active,
        )

        self._items[item.id] = item

        # Register in children index (use string keys for consistency)
        parent_key = str(parent_id) if parent_id else None
        if parent_key:
            if parent_key not in self._children_index:
                self._children_index[parent_key] = []
            self._children_index[parent_key].append(item.id)
        else:
            # Root level item (organization itself)
            root_key = (str(organization_id), level)
            if root_key not in self._children_index:
                self._children_index[root_key] = []
            self._children_index[root_key].append(item.id)

        return item

    def get_by_id(self, item_id: UUID) -> Optional[HierarchyItem]:
        """Get hierarchy item by ID."""
        return self._items.get(item_id)

    def list_by_organization(
        self,
        organization_id: UUID,
        level: Optional[str] = None,
        parent_id: Optional[UUID] = None,
    ) -> List[HierarchyItem]:
        """List hierarchy items for an organization."""
        results = []
        for item in self._items.values():
            if str(item.organization_id) != str(organization_id):
                continue
            if level and item.level != level:
                continue
            if parent_id is not None and item.parent_id != parent_id:
                continue
            results.append(item)

        # Sort by name
        results.sort(key=lambda i: i.name)
        return results

    def get_children(self, parent_id: UUID) -> List[HierarchyItem]:
        """Get direct children of a hierarchy item."""
        child_ids = self._children_index.get(str(parent_id), [])
        return [self._items[cid] for cid in child_ids if cid in self._items]

    def get_descendants(self, item_id: UUID) -> List[HierarchyItem]:
        """Get all descendants (recursive children)."""
        result = []
        queue = [item_id]
        while queue:
            current = queue.pop(0)
            children = self.get_children(current)
            result.extend(children)
            queue.extend([c.id for c in children])
        return result

    def get_ancestors(self, item_id: UUID) -> List[HierarchyItem]:
        """Get all ancestors (parent chain)."""
        result = []
        item = self._items.get(item_id)
        while item and item.parent_id:
            parent = self._items.get(item.parent_id)
            if parent:
                result.append(parent)
                item = parent
            else:
                break
        return result

    def update(self, item_id: UUID, **updates) -> Optional[HierarchyItem]:
        """Update a hierarchy item."""
        item = self._items.get(item_id)
        if item is None:
            return None

        allowed_fields = {"name", "description", "metadata", "is_active", "parent_id"}
        for key, value in updates.items():
            if key in allowed_fields:
                setattr(item, key, value)

        item.updated_at = datetime.utcnow()
        return item

    def delete(self, item_id: UUID) -> bool:
        """Delete a hierarchy item (also deletes all descendants)."""
        item = self._items.pop(item_id, None)
        if item is None:
            return False

        # Delete descendants recursively
        descendants = self.get_descendants(item_id)
        for desc in descendants:
            self._items.pop(desc.id, None)

        # Clean up children index
        parent_key = str(item.parent_id) if item.parent_id else None
        if parent_key and parent_key in self._children_index:
            self._children_index[parent_key] = [
                cid for cid in self._children_index[parent_key] if cid != item_id
            ]

        self._children_index.pop(str(item_id), None)
        return True


# ─── SQLAlchemy Migration Path (Documentation) ────────────────────────────
#
# class HierarchyItem(Base):
#     __tablename__ = "hierarchy_items"
#
#     id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
#     organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
#     level = Column(String(50), nullable=False, index=True)
#     parent_id = Column(UUID(as_uuid=True), ForeignKey("hierarchy_items.id"), nullable=True, index=True)
#     name = Column(String(255), nullable=False)
#     description = Column(String(1024), nullable=True)
#     metadata = Column(JSON, default=dict)
#     is_active = Column(Boolean, default=True)
#     created_at = Column(DateTime(timezone=True), server_default=func.now())
#     updated_at = Column(DateTime(timezone=True), onupdate=func.now())
#
#     # Self-referential relationship
#     parent = relationship("HierarchyItem", remote_side=[id], backref="children")
#
#     # Tenant isolation index
#     __table_args__ = (
#         Index("ix_hierarchy_items_org_level", "organization_id", "level"),
#     )


# ─── End of Hierarchy Model ───────────────────────────────────────────────
