"""
Topology Manager — Phase 7

Manages network topology with device relationships, physical/logical links,
and dependency mapping.

CRITICAL: Read-only topology viewing. Manual editing allowed for admin.
"""

from typing import Optional, Dict, Any, List, Set, Tuple
from datetime import datetime
from uuid import UUID, uuid4
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict


class LinkType(str, Enum):
    """Topology link types."""
    PHYSICAL = "physical"       # Physical cable/fiber
    LOGICAL = "logical"         # Logical connection (VLAN, tunnel)
    UPLINK = "uplink"           # Upstream connection
    DOWNLINK = "downlink"       # Downstream connection
    CUSTOMER = "customer"       # Customer connection
    PEER = "peer"               # BGP/OSPF peer
    CROSS_CONNECT = "cross_connect"  # Cross-connect in data center


class DependencyType(str, Enum):
    """Network dependency types."""
    UPSTREAM = "upstream"       # Device depends on this upstream
    DOWNSTREAM = "downstream"   # This device feeds downstream devices
    SERVICE = "service"         # Service dependency (DNS, DHCP, etc.)
    SITE = "site"               # Site-level dependency
    INTERNET = "internet"       # Internet upstream dependency


@dataclass
class TopologyLink:
    """A link between two devices in the topology."""
    id: UUID = field(default_factory=uuid4)
    organization_id: UUID = None
    source_device_id: UUID = None
    target_device_id: UUID = None
    link_type: LinkType = LinkType.PHYSICAL
    source_interface: Optional[str] = None
    target_interface: Optional[str] = None
    description: Optional[str] = None
    cost: int = 1  # For pathfinding
    is_bidirectional: bool = True
    bandwidth: Optional[int] = None  # Mbps
    latency_ms: Optional[float] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    created_by: UUID = None
    is_verified: bool = False  # Manually verified
    verification_notes: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id) if self.organization_id else None,
            "source_device_id": str(self.source_device_id),
            "target_device_id": str(self.target_device_id),
            "link_type": self.link_type.value,
            "source_interface": self.source_interface,
            "target_interface": self.target_interface,
            "description": self.description,
            "cost": self.cost,
            "is_bidirectional": self.is_bidirectional,
            "bandwidth": self.bandwidth,
            "latency_ms": self.latency_ms,
            "is_verified": self.is_verified,
            "verification_notes": self.verification_notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "created_by": str(self.created_by) if self.created_by else None,
        }


@dataclass
class NetworkDependency:
    """Network service/device dependency."""
    id: UUID = field(default_factory=uuid4)
    organization_id: UUID = None
    name: str = ""
    dependency_type: DependencyType = DependencyType.UPSTREAM
    source_device_id: UUID = None  # The dependent device
    target_device_id: UUID = None  # The device being depended on
    target_service: Optional[str] = None  # e.g., "DNS", "DHCP", "Internet"
    description: Optional[str] = None
    is_critical: bool = True
    failover_device_id: Optional[UUID] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id) if self.organization_id else None,
            "name": self.name,
            "dependency_type": self.dependency_type.value,
            "source_device_id": str(self.source_device_id) if self.source_device_id else None,
            "target_device_id": str(self.target_device_id) if self.target_device_id else None,
            "target_service": self.target_service,
            "description": self.description,
            "is_critical": self.is_critical,
            "failover_device_id": str(self.failover_device_id) if self.failover_device_id else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


@dataclass
class TopologyNode:
    """Topology graph node with position and metadata."""
    device_id: UUID
    x: float = 0.0
    y: float = 0.0
    label: Optional[str] = None
    color: Optional[str] = None
    size: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)


class TopologyManager:
    """
    Manages network topology including links, dependencies, and layout.
    
    Features:
    - Device links (physical, logical, uplink, downlink)
    - Network dependencies (upstream, downstream, service)
    - Graph operations (paths, cycles, connected components)
    - Manual topology editing
    - Auto-discovery integration (future)
    """

    def __init__(self, organization_id: UUID):
        self.organization_id = organization_id
        self._links: Dict[UUID, TopologyLink] = {}
        self._dependencies: Dict[UUID, NetworkDependency] = {}
        self._nodes: Dict[UUID, TopologyNode] = {}
        self._adjacency: Dict[UUID, Set[UUID]] = defaultdict(set)

    # ─── Link Management ────────────────────────────────────────────────

    def add_link(
        self,
        source_device_id: UUID,
        target_device_id: UUID,
        link_type: LinkType = LinkType.PHYSICAL,
        source_interface: Optional[str] = None,
        target_interface: Optional[str] = None,
        description: Optional[str] = None,
        cost: int = 1,
        is_bidirectional: bool = True,
        bandwidth: Optional[int] = None,
        latency_ms: Optional[float] = None,
        created_by: Optional[UUID] = None,
    ) -> TopologyLink:
        """Add a topology link between two devices."""
        link = TopologyLink(
            organization_id=self.organization_id,
            source_device_id=source_device_id,
            target_device_id=target_device_id,
            link_type=link_type,
            source_interface=source_interface,
            target_interface=target_interface,
            description=description,
            cost=cost,
            is_bidirectional=is_bidirectional,
            created_by=created_by,
        )
        
        self._links[link.id] = link
        
        # Update adjacency
        self._adjacency[source_device_id].add(target_device_id)
        if is_bidirectional:
            self._adjacency[target_device_id].add(source_device_id)
        
        # Ensure nodes exist
        if source_device_id not in self._nodes:
            self._nodes[source_device_id] = TopologyNode(device_id=source_device_id)
        if target_device_id not in self._nodes:
            self._nodes[target_device_id] = TopologyNode(device_id=target_device_id)
        
        return link

    def remove_link(self, link_id: UUID) -> bool:
        """Remove a topology link."""
        link = self._links.pop(link_id, None)
        if link:
            self._adjacency[link.source_device_id].discard(link.target_device_id)
            if link.is_bidirectional:
                self._adjacency[link.target_device_id].discard(link.source_device_id)
            return True
        return False

    def get_link(self, link_id: UUID) -> Optional[TopologyLink]:
        return self._links.get(link_id)

    def get_links_for_device(self, device_id: UUID) -> List[TopologyLink]:
        """Get all links connected to a device."""
        results = []
        for link in self._links.values():
            if link.source_device_id == device_id or link.target_device_id == device_id:
                results.append(link)
        return results

    def get_all_links(self) -> List[TopologyLink]:
        return list(self._links.values())

    # ─── Dependency Management ──────────────────────────────────────────

    def add_dependency(
        self,
        name: str,
        dependency_type: DependencyType,
        source_device_id: UUID,
        target_device_id: UUID,
        target_service: Optional[str] = None,
        description: Optional[str] = None,
        is_critical: bool = True,
        failover_device_id: Optional[UUID] = None,
    ) -> NetworkDependency:
        """Add a network dependency."""
        dep = NetworkDependency(
            organization_id=self.organization_id,
            name=name,
            dependency_type=dependency_type,
            source_device_id=source_device_id,
            target_device_id=target_device_id,
            target_service=target_service,
            description=description,
            is_critical=is_critical,
            failover_device_id=failover_device_id,
        )
        self._dependencies[dep.id] = dep
        return dep

    def remove_dependency(self, dep_id: UUID) -> bool:
        return self._dependencies.pop(dep_id, None) is not None

    def get_dependency(self, dep_id: UUID) -> Optional[NetworkDependency]:
        return self._dependencies.get(dep_id)

    def get_dependencies_for_device(self, device_id: UUID) -> List[NetworkDependency]:
        """Get all dependencies where device is source (depends on others)."""
        return [
            d for d in self._dependencies.values()
            if d.source_device_id == device_id
        ]

    def get_dependents_for_device(self, device_id: UUID) -> List[NetworkDependency]:
        """Get all devices that depend on this device."""
        return [
            d for d in self._dependencies.values()
            if d.target_device_id == device_id
        ]

    def get_all_dependencies(self) -> List[NetworkDependency]:
        return list(self._dependencies.values())

    # ─── Graph Operations ───────────────────────────────────────────────

    def get_neighbors(self, device_id: UUID) -> Set[UUID]:
        """Get directly connected neighbors."""
        return self._adjacency.get(device_id, set())

    def find_path(
        self,
        source: UUID,
        target: UUID,
        max_hops: int = 10,
    ) -> Optional[List[UUID]]:
        """Find shortest path between two devices (BFS)."""
        if source == target:
            return [source]
        
        visited = {source}
        queue = [(source, [source])]
        
        while queue:
            current, path = queue.pop(0)
            
            if len(path) > max_hops:
                continue
            
            for neighbor in self._adjacency.get(current, set()):
                if neighbor == target:
                    return path + [neighbor]
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))
        
        return None

    def get_connected_components(self) -> List[Set[UUID]]:
        """Find all connected components in the topology."""
        visited = set()
        components = []
        
        for device_id in self._nodes:
            if device_id not in visited:
                component = set()
                stack = [device_id]
                
                while stack:
                    current = stack.pop()
                    if current in visited:
                        continue
                    visited.add(current)
                    component.add(current)
                    
                    for neighbor in self._adjacency.get(current, set()):
                        if neighbor not in visited:
                            stack.append(neighbor)
                
                components.append(component)
        
        return components

    def detect_cycles(self) -> List[List[UUID]]:
        """Detect cycles in the topology (DFS)."""
        visited = set()
        rec_stack = set()
        cycles = []
        
        def dfs(node, path):
            visited.add(node)
            rec_stack.add(node)
            path.append(node)
            
            for neighbor in self._adjacency.get(node, set()):
                if neighbor not in visited:
                    if dfs(neighbor, path[:]):
                        return True
                elif neighbor in rec_stack:
                    # Found cycle
                    cycle_start = path.index(neighbor)
                    cycles.append(path[cycle_start:] + [neighbor])
                    return True
            
            rec_stack.remove(node)
            return False
        
        for node in self._nodes:
            if node not in visited:
                dfs(node, [])
        
        return cycles

    def get_upstream_devices(self, device_id: UUID, max_hops: int = 5) -> List[UUID]:
        """Get upstream devices (following uplink links)."""
        upstreams = []
        visited = set()
        
        def dfs_upstream(current, hops):
            if hops >= max_hops or current in visited:
                return
            visited.add(current)
            
            for link in self._links.values():
                if link.target_device_id == current and link.link_type in (LinkType.UPLINK, LinkType.PHYSICAL):
                    upstream = link.source_device_id
                    if upstream not in upstreams:
                        upstreams.append(upstream)
                    dfs_upstream(upstream, hops + 1)
        
        dfs_upstream(device_id, 0)
        return upstreams

    def get_downstream_devices(self, device_id: UUID, max_hops: int = 5) -> List[UUID]:
        """Get downstream devices (following downlink links)."""
        downstreams = []
        visited = set()
        
        def dfs_downstream(current, hops):
            if hops >= max_hops or current in visited:
                return
            visited.add(current)
            
            for link in self._links.values():
                if link.source_device_id == current and link.link_type in (LinkType.DOWNLINK, LinkType.PHYSICAL):
                    downstream = link.target_device_id
                    if downstream not in downstreams:
                        downstreams.append(downstream)
                    dfs_downstream(downstream, hops + 1)
        
        dfs_downstream(device_id, 0)
        return downstreams

    # ─── Node Position Management ──────────────────────────────────────

    def set_node_position(self, device_id: UUID, x: float, y: float) -> bool:
        """Set manual position for topology visualization."""
        if device_id not in self._nodes:
            self._nodes[device_id] = TopologyNode(device_id=device_id)
        self._nodes[device_id].x = x
        self._nodes[device_id].y = y
        return True

    def get_node_position(self, device_id: UUID) -> Optional[Tuple[float, float]]:
        node = self._nodes.get(device_id)
        if node:
            return (node.x, node.y)
        return None

    def get_all_nodes(self) -> Dict[UUID, TopologyNode]:
        return self._nodes

    # ─── Export/Import ──────────────────────────────────────────────────

    def export_topology(self) -> Dict[str, Any]:
        """Export topology to JSON-serializable format."""
        return {
            "links": [link.to_dict() for link in self._links.values()],
            "dependencies": [dep.to_dict() for dep in self._dependencies.values()],
            "nodes": {
                str(k): {"x": v.x, "y": v.y, "label": v.label, "color": v.color, "size": v.size}
                for k, v in self._nodes.items()
            },
        }

    def import_topology(self, data: Dict[str, Any]) -> bool:
        """Import topology from exported format."""
        # Clear existing
        self._links.clear()
        self._dependencies.clear()
        self._nodes.clear()
        self._adjacency.clear()
        
        # Import links
        for link_data in data.get("links", []):
            link = TopologyLink(
                id=UUID(link_data["id"]),
                organization_id=UUID(link_data["organization_id"]) if link_data.get("organization_id") else self.organization_id,
                source_device_id=UUID(link_data["source_device_id"]),
                target_device_id=UUID(link_data["target_device_id"]),
                link_type=LinkType(link_data["link_type"]),
                source_interface=link_data.get("source_interface"),
                target_interface=link_data.get("target_interface"),
                description=link_data.get("description"),
                cost=link_data.get("cost", 1),
                is_bidirectional=link_data.get("is_bidirectional", True),
                bandwidth=link_data.get("bandwidth"),
                latency_ms=link_data.get("latency_ms"),
                is_verified=link_data.get("is_verified", False),
                verification_notes=link_data.get("verification_notes"),
                created_at=datetime.fromisoformat(link_data["created_at"]) if link_data.get("created_at") else datetime.utcnow(),
                updated_at=datetime.fromisoformat(link_data["updated_at"]) if link_data.get("updated_at") else datetime.utcnow(),
                created_by=UUID(link_data["created_by"]) if link_data.get("created_by") else None,
            )
            self._links[link.id] = link
            self._adjacency[link.source_device_id].add(link.target_device_id)
            if link.is_bidirectional:
                self._adjacency[link.target_device_id].add(link.source_device_id)
        
        # Import dependencies
        for dep_data in data.get("dependencies", []):
            dep = NetworkDependency(
                id=UUID(dep_data["id"]),
                organization_id=UUID(dep_data["organization_id"]) if dep_data.get("organization_id") else self.organization_id,
                name=dep_data["name"],
                dependency_type=DependencyType(dep_data["dependency_type"]),
                source_device_id=UUID(dep_data["source_device_id"]),
                target_device_id=UUID(dep_data["target_device_id"]),
                target_service=dep_data.get("target_service"),
                description=dep_data.get("description"),
                is_critical=dep_data.get("is_critical", True),
                failover_device_id=UUID(dep_data["failover_device_id"]) if dep_data.get("failover_device_id") else None,
                created_at=datetime.fromisoformat(dep_data["created_at"]) if dep_data.get("created_at") else datetime.utcnow(),
                updated_at=datetime.fromisoformat(dep_data["updated_at"]) if dep_data.get("updated_at") else datetime.utcnow(),
            )
            self._dependencies[dep.id] = dep
        
        # Import nodes
        for device_id_str, node_data in data.get("nodes", {}).items():
            self._nodes[UUID(device_id_str)] = TopologyNode(
                device_id=UUID(device_id_str),
                x=node_data.get("x", 0.0),
                y=node_data.get("y", 0.0),
                label=node_data.get("label"),
                color=node_data.get("color"),
                size=node_data.get("size", 1.0),
            )
        
        return True


# ─── End of Topology Manager ────────────────────────────────────────────
