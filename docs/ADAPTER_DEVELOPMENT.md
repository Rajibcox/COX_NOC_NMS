# Network NOC Platform - Adapter Development Guide

## Overview

Adapters are the bridge between the NOC platform and network devices. They implement a standardized interface for device communication, metric collection, and control operations.

## Adapter Interface

All adapters must implement the `DeviceAdapter` protocol:

```python
class DeviceAdapter(Protocol):
    adapter_name: str
    capability_profile_id: int
    
    async def connect(self, credential_id: int) -> bool:
        """Connect to device using provided credential."""
    
    async def disconnect(self) -> None:
        """Graceful disconnect."""
    
    async def discover_capabilities(self) -> Dict[str, bool]:
        """Probe device and return supported capabilities."""
    
    async def collect_metrics(self) -> Dict[str, Any]:
        """Collect all supported metrics."""
    
    # Optional metric methods (override as needed)
    async def get_cpu(self) -> Optional[float]: ...
    async def get_memory(self) -> Optional[float]: ...
    async def get_interface_status(self) -> Dict[str, Dict]: ...
    async def get_interface_traffic(self) -> Dict[str, Dict]: ...
    async def get_uptime(self) -> Optional[str]: ...
    async def get_version(self) -> Optional[str]: ...
    async def get_config(self) -> Optional[str]: ...
    
    # Operational commands (require explicit authorization)
    async def execute_command(self, command: str, **kwargs) -> Optional[str]: ...
    async def backup_config(self) -> Optional[str]: ...
```

## Creating a New Adapter

### 1. Create Adapter File
```python
# monitoring/adapters/vendor_name.py
from monitoring.adapters.base import DeviceAdapter, AdapterConnection, MetricResult
from typing import Optional, Dict, Any, List

class VendorAdapter(DeviceAdapter):
    def __init__(self, connection: AdapterConnection):
        super().__init__(connection)
        self._client = None
    
    async def connect(self) -> bool:
        # Implement connection logic
        pass
    
    async def disconnect(self) -> None:
        # Implement cleanup
        pass
    
    async def discover_capabilities(self) -> Dict[str, bool]:
        # Probe device for supported features
        return {"ping": True, "snmp": True, ...}
    
    async def collect_metrics(self) -> List[MetricResult]:
        # Collect all metrics
        results = []
        # Add metric results
        return results
```

### 2. Register Adapter
```python
# monitoring/adapters/__init__.py
from .vendor_name import VendorAdapter

__all__ = [..., "VendorAdapter"]
```

### 3. Create Capability Profile
```python
# In database or config
capability_profile = {
    "name": "vendor_model_series",
    "vendor": "VendorName",
    "model_pattern": "MODEL-.*",
    "supported_capabilities": ["ping", "snmp", "cpu", "memory", ...],
    "monitoring_interval": 60,
    "snmp_udp_port": 161,
}
```

### 4. Add SNMP OIDs (if applicable)
```python
VENDOR_OIDS = {
    "vendorCpuUsage": "1.3.6.1.4.1.XXXXX...",
    "vendorMemoryUsage": "1.3.6.1.4.1.XXXXX...",
    # ...
}
```

## Adapter Requirements

### Mandatory
- Implement `DeviceAdapter` protocol
- Handle connection failures gracefully
- Return `MetricResult` with proper metadata
- Support read-only mode by default

### Recommended
- Implement capability discovery
- Support configurable timeouts/retries
- Provide detailed error messages
- Log connection events

### Security
- Never store plaintext credentials
- Use encrypted credential references
- Validate all inputs
- Implement rate limiting

## Testing Adapters

### Unit Tests
```python
async def test_vendor_adapter():
    connection = AdapterConnection(
        device_id="test-001",
        protocol="snmp_v2c",
        host="192.168.1.1",
        credentials={"community": "public"}
    )
    adapter = VendorAdapter(connection)
    
    # Test connection
    assert await adapter.connect() == True
    
    # Test capabilities
    caps = await adapter.discover_capabilities()
    assert "snmp" in caps
    
    # Test metrics
    metrics = await adapter.collect_metrics()
    assert len(metrics) > 0
```

### Integration Tests
```python
async def test_vendor_integration():
    # Test against real device or simulator
    pass
```

## Capability Registry

Each adapter should declare its capabilities:

```python
SUPPORTED_CAPABILITIES = {
    "ping": True,
    "snmp": True,
    "cpu_monitoring": True,
    "memory_monitoring": True,
    "interface_monitoring": True,
    "interface_traffic": True,
    "interface_errors": True,
    "routing_monitoring": False,
    "pppoe_monitoring": False,
    "dhcp_monitoring": False,
    "optical_monitoring": False,
    "pon_monitoring": False,
    "ont_registration": False,
    "temperature": True,
    "power_status": False,
    "syslog": False,
    "config_backup": True,
    "remote_command": False,
}
```

## SNMP Adapter Guidelines

### Standard OIDs (Always Available)
```python
STANDARD_OIDS = {
    "sysDescr": "1.3.6.1.2.1.1.1.0",
    "sysObjectID": "1.3.6.1.2.1.1.2.0",
    "sysUpTime": "1.3.6.1.2.1.1.3.0",
    "sysName": "1.3.6.1.2.1.1.5.0",
    "ifNumber": "1.3.6.1.2.1.2.1.0",
    "ifDescr": "1.3.6.1.2.1.2.2.1.2",
    "ifType": "1.3.6.1.2.1.2.2.1.3",
    "ifSpeed": "1.3.6.1.2.1.2.2.1.5",
    "ifAdminStatus": "1.3.6.1.2.1.2.2.1.7",
    "ifOperStatus": "1.3.6.1.2.1.2.2.1.8",
    "ifInOctets": "1.3.6.1.2.1.2.2.1.10",
    "ifOutOctets": "1.3.6.1.2.1.2.2.1.16",
    "ifInErrors": "1.3.6.1.2.1.2.2.1.14",
    "ifOutErrors": "1.3.6.1.2.1.2.2.1.20",
}
```

### Vendor-Specific OIDs
Document in adapter:
```python
VENDOR_SPECIFIC_OIDS = {
    "vendorCpuUsage": "1.3.6.1.4.1.XXXXX...",
    "vendorMemoryUsage": "1.3.6.1.4.1.XXXXX...",
    # Document source: vendor MIB file, version, validation status
}
```

## RouterOS API Adapter Patterns

### Connection
```python
async def connect(self) -> bool:
    self._reader, self._writer = await asyncio.open_connection(
        host, port, ssl=ssl_context
    )
    # Authenticate
    await self._send_sentence(["/login", f"=name={user}", f"=password={pass}"])
    response = await self._read_sentence()
    return response[0] == "!done"
```

### Command Execution
```python
async def _execute_command(self, command: str) -> Optional[str]:
    words = command.replace(" ", "/").replace("=", "/")
    await self._send_sentence([words])
    return await self._read_all_sentences()
```

## Best Practices

1. **Always return MetricResult** with proper metadata
2. **Handle timeouts** with configurable values
3. **Log connection events** for debugging
4. **Implement retry logic** with exponential backoff
5. **Validate credentials** before connecting
6. **Document all OIDs** with source and validation status
7. **Test with real devices** before release
8. **Version your adapters** for compatibility tracking

## Adapter Lifecycle

```
Register → Initialize → Connect → Discover Capabilities → 
Collect Metrics (loop) → Disconnect → Cleanup
```

## Common Pitfalls

| Pitfall | Solution |
|---------|----------|
| Hardcoded credentials | Use credential references |
| Blocking I/O | Use async/await throughout |
| No timeout handling | Set configurable timeouts |
| Silent failures | Log all errors with context |
| Unvalidated OIDs | Document source and validation status |
| No capability detection | Implement `discover_capabilities()` |
| Sensitive data in logs | Mask sensitive fields |

## Versioning

Adapters should declare version:
```python
class VendorAdapter(DeviceAdapter):
    ADAPTER_VERSION = "1.0.0"
    SUPPORTED_FIRMWARE = ["7.0+", "6.48+"]
    TESTED_MODELS = ["RB4011", "CCR2004", "CRS3xx"]
```
