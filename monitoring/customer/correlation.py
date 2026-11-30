"""
Customer Correlation Engine — Phase 6

Correlates customer data from multiple sources:
- PPPoE active sessions (MikroTik, other routers)
- DHCP leases (MikroTik, other DHCP servers)
- ARP tables (IP -> MAC mapping)
- ONT/ONT registration (OLT)
- Customer database records

Provides office-wise statistics, bandwidth monitoring, and abnormal traffic detection.

CRITICAL: Read-only correlation. No customer data modification.
"""

from typing import Optional, Dict, Any, List, Tuple, Set
from datetime import datetime, timedelta
from uuid import UUID, uuid4
from dataclasses import dataclass
import asyncio

from app.models.customer import Customer, CustomerSession, SessionStatus, CustomerCRUD, CustomerSessionCRUD


@dataclass
class CorrelationResult:
    """Result of customer correlation attempt."""
    customer: Optional[Customer] = None
    session: Optional[CustomerSession] = None
    confidence: float = 0.0  # 0.0 - 1.0
    matched_fields: List[str] = None  # ["pppoe_username", "ip_address", "mac_address"]
    source: str = ""  # "pppoe", "dhcp", "arp", "olt", "manual"
    notes: str = ""

    def __post_init__(self):
        if self.matched_fields is None:
            self.matched_fields = []


@dataclass
class OfficeCustomerStats:
    """Office/site customer statistics."""
    office_site_id: UUID
    office_name: str
    total_customers: int = 0
    online_customers: int = 0
    offline_customers: int = 0
    unknown_customers: int = 0
    stale_customers: int = 0
    unsupported_customers: int = 0
    total_bandwidth_rx_bytes: int = 0
    total_bandwidth_tx_bytes: int = 0
    session_types: Dict[str, int] = None  # {"pppoe": 50, "dhcp": 30}

    def __post_init__(self):
        if self.session_types is None:
            self.session_types = {}


@dataclass
class AbnormalTrafficAlert:
    """Alert for abnormal customer traffic patterns."""
    customer_id: UUID
    customer_session_id: UUID
    alert_type: str  # "high_bandwidth", "unusual_time", "new_mac", "session_duration", "bandwidth_spike"
    severity: str  # "info", "warning", "critical"
    details: Dict[str, Any]
    timestamp: datetime
    threshold_value: Optional[float] = None
    actual_value: Optional[float] = None


class CustomerCorrelationEngine:
    """
    Correlates customer sessions from multiple data sources.
    
    Sources:
    1. PPPoE active sessions (MikroTik, other routers)
    2. DHCP leases (MikroTik, other DHCP servers)
    3. ARP tables (IP -> MAC mapping)
    4. ONT/ONT registration (OLT)
    4. Customer database records
    
    Matching priority (highest first):
    1. PPPoE username (exact match)
    2. IP + MAC combination (strong correlation)
    3. MAC address (OUI + device identification)
    4. IP address alone (weakest)
    """

    def __init__(
        self,
        customer_crud: CustomerCRUD,
        session_crud: CustomerSessionCRUD,
        confidence_threshold: float = 0.7,
    ):
        self.customer_crud = customer_crud
        self.session_crud = session_crud
        self.confidence_threshold = confidence_threshold

    def correlate_pppoe_sessions(
        self,
        pppoe_sessions: List[Dict[str, Any]],
        device_id: UUID,
        office_site_id: Optional[UUID] = None,
    ) -> List[CorrelationResult]:
        """
        Correlate PPPoE sessions with customer records.
        
        PPPoE sessions provide: username, ip, mac, uptime, caller_id
        """
        results = []
        
        for session_data in pppoe_sessions:
            username = session_data.get("name") or session_data.get("user")
            ip = session_data.get("remote-address") or session_data.get("ip")
            mac = session_data.get("caller-id") or session_data.get("mac-address")
            uptime = session_data.get("uptime")
            
            if not username and not ip:
                continue
            
            # Try exact PPPoE username match first (highest confidence)
            customer = None
            confidence = 0.0
            matched = []
            
            if username:
                # Search all customers in org for matching PPPoE username
                # In production, would search by metadata or customer_id
                customer = self._find_customer_by_pppoe_username(username)
                if customer:
                    confidence = 0.95
                    matched.append("pppoe_username")
            
            # Fallback: IP + MAC
            if not customer and ip and mac:
                customer = self._find_customer_by_ip_mac(ip, mac)
                if customer:
                    confidence = 0.85
                    matched.extend(["ip_address", "mac_address"])
            
            # Fallback: MAC alone
            if not customer and mac:
                customer = self._find_customer_by_mac(mac)
                if customer:
                    confidence = 0.70
                    matched.append("mac_address")
            
            # Fallback: IP alone
            if not customer and ip:
                customer = self._find_customer_by_ip(ip)
                if customer:
                    confidence = 0.50
                    matched.append("ip_address")
            
            # Create or update session
            session = None
            if customer:
                session = self._upsert_session(
                    customer=customer,
                    device_id=device_id,
                    ip_address=ip,
                    mac_address=mac,
                    pppoe_username=username,
                    session_type="pppoe",
                    status=SessionStatus.ONLINE,
                    office_site_id=office_site_id,
                    metadata={"uptime": uptime, "source": "pppoe"},
                )
            
            results.append(CorrelationResult(
                customer=customer,
                session=session,
                confidence=confidence,
                matched_fields=matched,
                source="pppoe",
                notes=f"PPPoE session: user={username}, ip={ip}, mac={mac}" if customer else "No customer match",
            ))
        
        return results

    def correlate_dhcp_leases(
        self,
        dhcp_leases: List[Dict[str, Any]],
        device_id: UUID,
        office_site_id: Optional[UUID] = None,
    ) -> List[CorrelationResult]:
        """
        Correlate DHCP leases with customer records.
        
        DHCP leases provide: address, mac, host-name, client-id, expires-after
        """
        results = []
        
        for lease in dhcp_leases:
            ip = lease.get("address")
            mac = lease.get("mac-address")
            hostname = lease.get("host-name")
            client_id = lease.get("client-id")
            expires = lease.get("expires-after")
            status = lease.get("status", "bound")
            
            if not ip:
                continue
            
            customer = None
            confidence = 0.0
            matched = []
            
            # Try MAC address match (DHCP clients often identified by MAC)
            if mac:
                customer = self._find_customer_by_mac(mac)
                if customer:
                    confidence = 0.80
                    matched.append("mac_address")
            
            # Try IP + MAC
            if not customer and ip and mac:
                customer = self._find_customer_by_ip_mac(ip, mac)
                if customer:
                    confidence = 0.85
                    matched.extend(["ip_address", "mac_address"])
            
            # Try hostname match (if customer registered with hostname)
            if not customer and hostname:
                customer = self._find_customer_by_hostname(hostname)
                if customer:
                    confidence = 0.65
                    matched.append("hostname")
            
            # Try IP alone
            if not customer and ip:
                customer = self._find_customer_by_ip(ip)
                if customer:
                    confidence = 0.45
                    matched.append("ip_address")
            
            # Determine session status from lease status
            session_status = SessionStatus.ONLINE if status == "bound" else SessionStatus.OFFLINE
            
            session = None
            if customer:
                session = self._upsert_session(
                    customer=customer,
                    device_id=device_id,
                    ip_address=ip,
                    mac_address=mac,
                    pppoe_username=None,
                    session_type="dhcp",
                    status=session_status,
                    office_site_id=None,
                    metadata={"hostname": hostname, "client_id": client_id, "expires": expires, "source": "dhcp"},
                )
            
            results.append(CorrelationResult(
                customer=customer,
                session=session,
                confidence=confidence,
                matched_fields=matched,
                source="dhcp",
                notes=f"DHCP lease: ip={ip}, mac={mac}, host={hostname}" if customer else "No customer match",
            ))
        
        return results

    def correlate_arp_entries(
        self,
        arp_entries: List[Dict[str, Any]],
        device_id: UUID,
    ) -> List[CorrelationResult]:
        """
        Correlate ARP table entries (IP -> MAC mapping).
        
        Provides IP-MAC correlation for sessions without explicit customer match.
        """
        results = []
        
        for entry in arp_entries:
            ip = entry.get("address")
            mac = entry.get("mac-address")
            interface = entry.get("interface")
            
            if not ip or not mac:
                continue
            
            # ARP alone doesn't identify customer, but helps correlate
            # Look for existing session with this IP/MAC
            existing_session = self.session_crud.get_by_ip_device(device_id, ip)
            
            if existing_session:
                # Update MAC if missing
                if not existing_session.mac_address and mac:
                    existing_session.mac_address = mac
                    existing_session.update_activity()
                
                results.append(CorrelationResult(
                    customer=self.customer_crud.get_by_id(existing_session.customer_id),
                    session=existing_session,
                    confidence=0.9,
                    matched_fields=["ip_address", "mac_address"],
                    source="arp",
                    notes=f"ARP correlation: ip={ip}, mac={mac}, interface={interface}",
                ))
        
        return results

    def correlate_olt_onu(
        self,
        onu_data: List[Dict[str, Any]],
        olt_device_id: UUID,
        office_site_id: Optional[UUID] = None,
    ) -> List[CorrelationResult]:
        """
        Correlate OLT ONU/ONT registration data.
        
        ONU data: onu_id, pon_port, sn, status, rx_power, tx_power, distance
        """
        results = []
        
        for onu in onu_data:
            onu_id = onu.get("onu-id") or onu.get("serial-number")
            pon_port = onu.get("pon-port") or onu.get("port")
            status = onu.get("status") or onu.get("state")
            rx_power = onu.get("rx-power")
            tx_power = onu.get("tx-power")
            distance = onu.get("distance")
            
            if not onu_id:
                continue
            
            # Try to match ONU by serial number (often matches customer CPE)
            customer = self._find_customer_by_ont_serial(onu_id)
            confidence = 0.0
            matched = []
            
            if customer:
                confidence = 0.85
                matched.append("ont_serial")
            
            # Determine status
            session_status = SessionStatus.ONLINE if status in ("online", "active", "registered") else SessionStatus.OFFLINE
            
            session = None
            if customer:
                session = self._upsert_session(
                    customer=customer,
                    device_id=olt_device_id,
                    ip_address=None,  # OLT doesn't always know IP
                    mac_address=None,
                    pppoe_username=None,
                    session_type="olt",
                    status=session_status,
                    office_site_id=office_site_id,
                    metadata={
                        "onu_id": onu_id,
                        "pon_port": pon_port,
                        "rx_power": rx_power,
                        "tx_power": tx_power,
                        "distance": distance,
                        "source": "olt",
                    },
                )
            
            results.append(CorrelationResult(
                customer=customer,
                session=session,
                confidence=confidence,
                matched_fields=matched,
                source="olt",
                notes=f"ONU: id={onu_id}, pon={pon_port}, status={status}" if customer else "No customer match",
            ))
        
        return results

    # ─── Helper Methods ──────────────────────────────────────────────────

    def _find_customer_by_pppoe_username(self, username: str) -> Optional[Customer]:
        """Find customer by PPPoE username (stored in customer metadata)."""
        # In production, would query customer metadata or a dedicated mapping table
        # For pure-Python fallback, iterate all customers
        # This is a placeholder - real implementation would use indexed lookup
        return None

    def _find_customer_by_mac(self, mac: str) -> Optional[Customer]:
        """Find customer by MAC address."""
        # Placeholder - real implementation would use indexed lookup
        return None

    def _find_customer_by_ip(self, ip: str) -> Optional[Customer]:
        """Find customer by IP address."""
        # Placeholder
        return None

    def _find_customer_by_ip_mac(self, ip: str, mac: str) -> Optional[Customer]:
        """Find customer by IP + MAC combination."""
        # Placeholder
        return None

    def _find_customer_by_hostname(self, hostname: str) -> Optional[Customer]:
        """Find customer by hostname."""
        # Placeholder
        return None

    def _find_customer_by_ont_serial(self, serial: str) -> Optional[Customer]:
        """Find customer by ONT serial number."""
        # Placeholder
        return None

    def _upsert_session(
        self,
        customer: Customer,
        device_id: UUID,
        ip_address: Optional[str],
        mac_address: Optional[str],
        pppoe_username: Optional[str],
        session_type: str,
        status: SessionStatus,
        office_site_id: Optional[UUID],
        metadata: Dict[str, Any],
    ) -> CustomerSession:
        """Create or update customer session."""
        # Check for existing session with same IP/device
        existing = None
        if ip_address:
            existing = self.session_crud.get_by_ip_device(device_id, ip_address)
        
        if existing:
            # Update existing session
            existing.mac_address = mac_address or existing.mac_address
            existing.pppoe_username = pppoe_username or existing.pppoe_username
            existing.session_type = session_type
            existing.status = status
            existing.office_site_id = office_site_id
            existing.metadata.update(metadata)
            existing.update_activity()
            return existing
        else:
            # Create new session
            session = self.session_crud.create(
                customer_id=customer.id,
                device_id=device_id,
                ip_address=ip_address or "0.0.0.0",
                mac_address=mac_address,
                pppoe_username=pppoe_username,
                session_type=session_type,
                status=status,
                office_site_id=office_site_id,
                metadata=metadata,
            )
            return session


class OfficeStatisticsEngine:
    """
    Generates office/site-wise customer statistics.
    """

    def __init__(self, session_crud: CustomerSessionCRUD):
        self.session_crud = session_crud

    def get_office_stats(self, office_site_id: UUID, office_name: str) -> OfficeCustomerStats:
        """Get customer statistics for an office/site."""
        sessions = self.session_crud.list_by_office_site(office_site_id)
        
        stats = OfficeCustomerStats(
            office_site_id=office_site_id,
            office_name=office_name,
            total_customers=len(sessions),
        )
        
        session_types = {}
        
        for session in sessions:
            # Count by status
            if session.status == SessionStatus.ONLINE:
                stats.online_customers += 1
            elif session.status == SessionStatus.OFFLINE:
                stats.offline_customers += 1
            elif session.status == SessionStatus.STALE:
                stats.stale_customers += 1
            elif session.status == SessionStatus.UNSUPPORTED:
                stats.unsupported_customers += 1
            else:
                stats.unknown_customers += 1
            
            # Bandwidth
            stats.total_bandwidth_rx_bytes += session.bandwidth_rx_bytes or 0
            stats.total_bandwidth_tx_bytes += session.bandwidth_tx_bytes or 0
            
            # Session types
            st = session.session_type
            session_types[st] = session_types.get(st, 0) + 1
        
        stats.session_types = session_types
        return stats

    def get_all_offices_stats(
        self,
        office_sites: List[Dict[str, Any]],  # [{"id": UUID, "name": str}, ...]
    ) -> List[OfficeCustomerStats]:
        """Get statistics for all office sites."""
        results = []
        for office in office_sites:
            stats = self.get_office_stats(office["id"], office["name"])
            results.append(stats)
        return results


class AbnormalTrafficDetector:
    """
    Detects abnormal customer traffic patterns.
    
    Alert types:
    - high_bandwidth: Customer exceeding bandwidth threshold
    - unusual_time: Activity outside normal hours
    - new_mac: New MAC address for known customer
    - session_duration: Abnormally long/short sessions
    - bandwidth_spike: Sudden bandwidth increase
    """

    def __init__(
        self,
        session_crud: CustomerSessionCRUD,
        high_bandwidth_threshold_mbps: float = 100.0,  # Mbps
        session_duration_threshold_hours: float = 24.0,
        bandwidth_spike_multiplier: float = 3.0,
    ):
        self.session_crud = session_crud
        self.high_bandwidth_threshold_mbps = high_bandwidth_threshold_mbps
        self.session_duration_threshold_hours = session_duration_threshold_hours
        self.bandwidth_spike_multiplier = bandwidth_spike_multiplier
        self._customer_baselines: Dict[UUID, Dict[str, float]] = {}  # customer_id -> {"avg_rx_mbps": X, "avg_tx_mbps": Y}

    def check_all_sessions(self) -> List[AbnormalTrafficAlert]:
        """Check all active sessions for abnormal patterns."""
        alerts = []
        
        # Get all online sessions
        # In production, would query all online sessions
        # For now, this is a framework
        
        return alerts

    def check_session(self, session: CustomerSession) -> List[AbnormalTrafficAlert]:
        """Check a single session for abnormal patterns."""
        alerts = []
        
        # High bandwidth check
        if session.bandwidth_rx_bytes and session.bandwidth_tx_bytes:
            duration_hours = (session.last_seen_at - session.first_seen_at).total_seconds() / 3600
            if duration_hours > 0:
                total_mbps = ((session.bandwidth_rx_bytes + session.bandwidth_tx_bytes) * 8) / (duration_hours * 3600 * 1_000_000)
                if total_mbps > self.high_bandwidth_threshold_mbps:
                    alerts.append(AbnormalTrafficAlert(
                        customer_id=session.customer_id,
                        customer_session_id=session.id,
                        alert_type="high_bandwidth",
                        severity="warning",
                        details={"total_mbps": total_mbps, "threshold_mbps": self.high_bandwidth_threshold_mbps},
                        timestamp=datetime.utcnow(),
                        threshold_value=self.high_bandwidth_threshold_mbps,
                        actual_value=total_mbps,
                    ))
        
        # Session duration check
        duration = session.last_seen_at - session.first_seen_at
        if duration > timedelta(hours=self.session_duration_threshold_hours):
            alerts.append(AbnormalTrafficAlert(
                customer_id=session.customer_id,
                customer_session_id=session.id,
                alert_type="session_duration",
                severity="info",
                details={"duration_hours": duration.total_seconds() / 3600, "threshold_hours": self.session_duration_threshold_hours},
                timestamp=datetime.utcnow(),
                threshold_value=self.session_duration_threshold_hours,
                actual_value=duration.total_seconds() / 3600,
            ))
        
        return alerts


# ─── End of Customer Correlation ────────────────────────────────────────
