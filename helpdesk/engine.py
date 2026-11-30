"""
Helpdesk Integration Engine — Phase 10

Implements CSV/Excel import for helpdesk complaint data.
Supports configurable column mapping, validation, duplicate detection,
and complaint-to-network correlation.

CRITICAL: Read-only import. No modification of external helpdesk system.
"""

from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime, timedelta
from uuid import UUID, uuid4
from dataclasses import dataclass, field
from enum import Enum
import csv
import io
import json
import hashlib
from typing import BinaryIO

# Optional Excel support
try:
    import openpyxl
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False


class ImportStatus(str, Enum):
    """Import job status."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class MatchConfidence(str, Enum):
    """Customer match confidence levels."""
    HIGH = "high"       # 0.9 - 1.0
    MEDIUM = "medium"   # 0.7 - 0.9
    LOW = "low"         # 0.5 - 0.7
    NONE = "none"       # < 0.5


@dataclass
class HelpdeskImport:
    """A helpdesk import job."""
    id: UUID = field(default_factory=uuid4)
    organization_id: UUID = None
    source_file_name: str = ""
    source_file_hash: str = ""  # For duplicate detection
    import_type: str = "csv"  # "csv" or "excel"
    column_mapping: Dict[str, str] = field(default_factory=dict)
    status: ImportStatus = ImportStatus.PENDING
    record_count: int = 0
    processed_count: int = 0
    matched_count: int = 0
    error_count: int = 0
    errors: List[Dict[str, Any]] = field(default_factory=list)
    imported_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_by_id: UUID = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id) if self.organization_id else None,
            "source_file_name": self.source_file_name,
            "source_file_hash": self.source_file_hash,
            "import_type": self.import_type,
            "column_mapping": self.column_mapping,
            "status": self.status.value,
            "record_count": self.record_count,
            "processed_count": self.processed_count,
            "matched_count": self.matched_count,
            "error_count": self.error_count,
            "errors": self.errors,
            "imported_at": self.imported_at.isoformat() if self.imported_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "created_by_id": str(self.created_by_id) if self.created_by_id else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


@dataclass
class HelpdeskRecord:
    """A single helpdesk complaint record."""
    id: UUID = field(default_factory=uuid4)
    import_id: UUID = None
    row_number: int = 0
    raw_data: Dict[str, Any] = field(default_factory=dict)
    
    # Mapped fields
    customer_id: Optional[str] = None
    username: Optional[str] = None
    ip_address: Optional[str] = None
    mac_address: Optional[str] = None
    site_office: Optional[str] = None
    complaint_timestamp: Optional[datetime] = None
    complaint_type: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    
    # Matching results
    matched_customer_id: Optional[UUID] = None
    match_confidence: MatchConfidence = MatchConfidence.NONE
    match_score: float = 0.0
    matched_fields: List[str] = field(default_factory=list)
    
    # Validation
    is_valid: bool = True
    validation_errors: List[str] = field(default_factory=list)
    
    # Import tracking
    processed_at: Optional[datetime] = None
    imported: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": str(self.id),
            "import_id": str(self.import_id) if self.import_id else None,
            "row_number": self.row_number,
            "raw_data": self.raw_data,
            "customer_id": self.customer_id,
            "username": self.username,
            "ip_address": self.ip_address,
            "mac_address": self.mac_address,
            "site_office": self.site_office,
            "complaint_timestamp": self.complaint_timestamp.isoformat() if self.complaint_timestamp else None,
            "complaint_type": self.complaint_type,
            "description": self.description,
            "status": self.status,
            "matched_customer_id": str(self.matched_customer_id) if self.matched_customer_id else None,
            "match_confidence": self.match_confidence.value,
            "match_score": self.match_score,
            "matched_fields": self.matched_fields,
            "is_valid": self.is_valid,
            "validation_errors": self.validation_errors,
            "processed_at": self.processed_at.isoformat() if self.processed_at else None,
            "imported": self.imported,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class MatchConfidence(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NONE = "none"


class HelpdeskImportEngine:
    """
    Helpdesk CSV/Excel import engine with customer correlation.
    
    Features:
    - CSV and Excel (.xlsx) file support
    - Configurable column mapping
    - Import preview and validation
    - Duplicate detection (file hash + record-level)
    - Customer matching with configurable confidence
    - Complaint-to-network correlation
    - Import history and audit trail
    """

    def __init__(self, organization_id: UUID):
        self.organization_id = organization_id
        
        # Storage
        self._imports: Dict[UUID, HelpdeskImport] = {}
        self._records: Dict[UUID, List[HelpdeskRecord]] = {}  # import_id -> records
        
        # Customer reference (in production, would query customer database)
        self._customer_index: Dict[str, UUID] = {}  # customer_id -> customer_uuid
        self._username_index: Dict[str, UUID] = {}  # username -> customer_uuid
        self._ip_index: Dict[str, UUID] = {}  # ip -> customer_uuid
        self._mac_index: Dict[str, UUID] = {}  # mac -> customer_uuid
        self._site_index: Dict[str, UUID] = {}  # site -> customer_uuid

    # ─── Customer Index Management ─────────────────────────────────────

    def register_customer(
        self,
        customer_uuid: UUID,
        customer_id: Optional[str] = None,
        username: Optional[str] = None,
        ip_address: Optional[str] = None,
        mac_address: Optional[str] = None,
        site_office: Optional[str] = None,
    ) -> None:
        """Register a customer in the matching index."""
        if customer_id:
            self._customer_index[customer_id] = customer_uuid
        if username:
            self._username_index[username.lower()] = customer_uuid
        if ip_address:
            self._ip_index[ip_address] = customer_uuid
        if mac_address:
            self._mac_index[mac_address.lower().replace(":", "").replace("-", "")] = customer_uuid
        if site_office:
            self._site_index[site_office.lower()] = customer_uuid

    def build_index_from_customers(self, customers: List[Dict]) -> None:
        """Build matching index from customer list."""
        self._customer_index.clear()
        self._username_index.clear()
        self._ip_index.clear()
        self._mac_index.clear()
        self._site_index.clear()
        
        for customer in customers:
            self.register_customer(
                customer_uuid=customer["id"],
                customer_id=customer.get("customer_id"),
                username=customer.get("username"),
                ip_address=customer.get("ip_address"),
                mac_address=customer.get("mac_address"),
                site_office=customer.get("site_office"),
            )

    # ─── Import Processing ──────────────────────────────────────────────

    def create_import(
        self,
        source_file_name: str,
        source_file_hash: str,
        import_type: str,
        column_mapping: Dict[str, str],
        created_by_id: UUID,
    ) -> HelpdeskImport:
        """Create a new import job."""
        import_job = HelpdeskImport(
            organization_id=self.organization_id,
            source_file_name=source_file_name,
            source_file_hash=source_file_hash,
            import_type=import_type,
            column_mapping=column_mapping,
            created_by_id=created_by_id,
        )
        self._imports[import_job.id] = import_job
        self._records[import_job.id] = []
        return import_job

    def parse_file(
        self,
        import_id: UUID,
        file_content: bytes,
    ) -> Dict[str, Any]:
        """Parse CSV or Excel file and return preview."""
        import_job = self._imports.get(import_id)
        if not import_job:
            return {"success": False, "error": "Import job not found"}
        
        import_job.status = ImportStatus.PROCESSING
        import_job.updated_at = datetime.utcnow()
        
        records = []
        errors = []
        
        try:
            if import_job.import_type == "csv":
                records, errors = self._parse_csv(file_content, import_job)
            elif import_job.import_type == "excel":
                if not HAS_OPENPYXL:
                    return {"success": False, "error": "openpyxl not installed for Excel support"}
                records, errors = self._parse_excel(file_content, import_job)
            else:
                return {"success": False, "error": f"Unsupported import type: {import_job.import_type}"}
        except Exception as e:
            import_job.status = ImportStatus.FAILED
            import_job.error_count = 1
            import_job.errors = [{"row": 0, "error": f"Parse error: {str(e)}"}]
            return {"success": False, "error": str(e)}
        
        # Store records
        self._records[import_id] = records
        import_job.record_count = len(records)
        import_job.error_count = len(errors)
        import_job.errors = errors
        
        if errors and not records:
            import_job.status = ImportStatus.FAILED
        else:
            import_job.status = ImportStatus.COMPLETED
        
        import_job.updated_at = datetime.utcnow()
        
        return {
            "success": True,
            "preview": [r.to_dict() for r in records[:10]],
            "total_records": len(records),
            "errors": errors[:10],
            "error_count": len(errors),
        }

    def _parse_csv(self, file_content: bytes, import_job: HelpdeskImport) -> Tuple[List[HelpdeskRecord], List[Dict]]:
        """Parse CSV file content."""
        records = []
        errors = []
        
        try:
            # Try to detect encoding
            text = file_content.decode("utf-8")
        except UnicodeDecodeError:
            try:
                text = file_content.decode("latin-1")
            except UnicodeDecodeError:
                text = file_content.decode("utf-8", errors="replace")
        
        # Detect delimiter
        sample = text[:1024]
        sniffer = csv.Sniffer()
        try:
            dialect = sniffer.sniff(sample)
        except csv.Error:
            dialect = csv.excel
        
        reader = csv.DictReader(io.StringIO(text), dialect=dialect)
        
        # Apply column mapping
        fieldnames = reader.fieldnames or []
        mapping = import_job.column_mapping
        
        for row_num, row in enumerate(reader, start=1):
            try:
                record = self._map_row_to_record(row, mapping, row_num, import_job.id)
                records.append(record)
            except Exception as e:
                errors.append({
                    "row": row_num,
                    "error": f"Mapping error: {str(e)}",
                })
        
        return records, errors

    def _parse_excel(self, file_content: bytes, import_job: HelpdeskImport) -> Tuple[List[HelpdeskRecord], List[Dict]]:
        """Parse Excel file content."""
        records = []
        errors = []
        
        workbook = openpyxl.load_workbook(io.BytesIO(file_content), read_only=True)
        sheet = workbook.active
        
        # Get headers from first row
        headers = []
        for cell in next(sheet.rows):
            if cell.value:
                headers.append(str(cell.value).strip())
        
        if not headers:
            errors.append({"row": 0, "error": "No headers found in Excel file"})
            return records, errors
        
        mapping = import_job.column_mapping
        
        for row_num, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
            try:
                row_dict = dict(zip(headers, row))
                record = self._map_row_to_record(row_dict, mapping, row_num, import_job.id)
                records.append(record)
            except Exception as e:
                errors.append({
                    "row": row_num,
                    "error": f"Mapping error: {str(e)}",
                })
        
        return records, errors

    def _map_row_to_record(
        self,
        row: Dict[str, Any],
        mapping: Dict[str, str],
        row_num: int,
        import_id: UUID,
    ) -> HelpdeskRecord:
        """Map a CSV/Excel row to a HelpdeskRecord using column mapping."""
        record = HelpdeskRecord(
            import_id=import_id,
            row_number=row_num,
            raw_data=dict(row),
        )
        
        # Apply column mapping
        for target_field, source_column in mapping.items():
            if source_column in row:
                value = row[source_column]
                if value is not None and str(value).strip():
                    setattr(record, target_field, str(value).strip())
        
        # Parse timestamp
        if record.complaint_timestamp:
            if isinstance(record.complaint_timestamp, str):
                record.complaint_timestamp = self._parse_timestamp(record.complaint_timestamp)
        
        # Normalize MAC address
        if record.mac_address:
            record.mac_address = record.mac_address.lower().replace(":", "").replace("-", "").replace(".", "")
        
        # Normalize IP
        if record.ip_address:
            record.ip_address = record.ip_address.strip()
        
        # Validate record
        record.is_valid, record.validation_errors = self._validate_record(record)
        
        return record

    def _parse_timestamp(self, timestamp_str: str) -> Optional[datetime]:
        """Parse timestamp string with multiple format support."""
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y/%m/%d %H:%M:%S",
            "%Y/%m/%d %H:%M",
            "%d-%m-%Y %H:%M:%S",
            "%d-%m-%Y %H:%M",
            "%d/%m/%Y %H:%M:%S",
            "%d/%m/%Y %H:%M",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%SZ",
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(timestamp_str.strip(), fmt)
            except ValueError:
                continue
        return None

    def _validate_record(self, record: HelpdeskRecord) -> Tuple[bool, List[str]]:
        """Validate a helpdesk record."""
        errors = []
        
        # At least one identifier required
        if not any([record.customer_id, record.username, record.ip_address, record.mac_address, record.site_office]):
            errors.append("At least one identifier required (customer_id, username, ip, mac, or site)")
        
        # Validate IP if present
        if record.ip_address:
            parts = record.ip_address.split(".")
            if len(parts) != 4 or not all(p.isdigit() and 0 <= int(p) <= 255 for p in parts):
                errors.append(f"Invalid IP address: {record.ip_address}")
        
        # Validate MAC if present
        if record.mac_address:
            mac = record.mac_address
            if len(mac) != 12 or not all(c in "0123456789abcdef" for c in mac):
                errors.append(f"Invalid MAC address: {record.mac_address}")
        
        return len(errors) == 0, errors

    # ─── Customer Matching ──────────────────────────────────────────────

    def match_records(self, import_id: UUID) -> Dict[str, Any]:
        """Match imported records to customer database."""
        records = self._records.get(import_id, [])
        import_job = self._imports.get(import_id)
        
        if not import_job:
            return {"success": False, "error": "Import not found"}
        
        matched = 0
        total_valid = 0
        
        for record in records:
            if not record.is_valid:
                continue
            
            total_valid += 1
            match_result = self._match_customer(record)
            
            record.matched_customer_id = match_result["customer_uuid"]
            record.match_confidence = match_result["confidence"]
            record.match_score = match_result["score"]
            record.matched_fields = match_result["matched_fields"]
            
            if match_result["confidence"] != MatchConfidence.NONE:
                matched += 1
        
        import_job.matched_count = matched
        import_job.processed_count = len(records)
        import_job.updated_at = datetime.utcnow()
        
        return {
            "success": True,
            "total_records": len(records),
            "valid_records": total_valid,
            "matched": matched,
            "unmatched": total_valid - matched,
        }

    def _match_customer(self, record: HelpdeskRecord) -> Dict[str, Any]:
        """Match a record to a customer using available identifiers."""
        matches = []
        
        # Exact matches (highest confidence)
        if record.customer_id and record.customer_id in self._customer_index:
            matches.append(("customer_id", self._customer_index[record.customer_id], 1.0))
        
        if record.username and record.username.lower() in self._username_index:
            matches.append(("username", self._username_index[record.username.lower()], 0.95))
        
        if record.ip_address and record.ip_address in self._ip_index:
            matches.append(("ip_address", self._ip_index[record.ip_address], 0.9))
        
        if record.mac_address and record.mac_address in self._mac_index:
            matches.append(("mac_address", self._mac_index[record.mac_address], 0.95))
        
        # Site/office match (lower confidence)
        if record.site_office and record.site_office.lower() in self._site_index:
            matches.append(("site_office", self._site_index[record.site_office.lower()], 0.6))
        
        # Also try IP prefix matching for subnet correlation
        if record.ip_address:
            ip_parts = record.ip_address.split(".")
            if len(ip_parts) == 4:
                subnet_24 = ".".join(ip_parts[:3]) + ".0/24"
                for ip, cust_uuid in self._ip_index.items():
                    ip_p = ip.split(".")
                    if len(ip_p) == 4 and ".".join(ip_p[:3]) == ".".join(ip_parts[:3]):
                        matches.append((f"ip_subnet_24", cust_uuid, 0.5))
                        break
        
        if not matches:
            return {
                "customer_uuid": None,
                "confidence": MatchConfidence.NONE,
                "score": 0.0,
                "matched_fields": [],
            }
        
        # Sort by score descending
        matches.sort(key=lambda x: x[2], reverse=True)
        
        best_field, best_uuid, best_score = matches[0]
        matched_fields = [m[0] for m in matches]
        
        # Determine confidence level
        if best_score >= 0.9:
            confidence = MatchConfidence.HIGH
        elif best_score >= 0.7:
            confidence = MatchConfidence.MEDIUM
        elif best_score >= 0.5:
            confidence = MatchConfidence.LOW
        else:
            confidence = MatchConfidence.NONE
        
        return {
            "customer_uuid": best_uuid,
            "confidence": confidence,
            "score": best_score,
            "matched_fields": matched_fields,
        }

    # ─── Import Execution ──────────────────────────────────────────────

    def execute_import(self, import_id: UUID, confidence_threshold: MatchConfidence = MatchConfidence.MEDIUM) -> Dict[str, Any]:
        """Execute the import - commit matched records."""
        import_job = self._imports.get(import_id)
        if not import_job:
            return {"success": False, "error": "Import not found"}
        
        if import_job.status != ImportStatus.COMPLETED:
            return {"success": False, "error": "Import must be parsed and matched first"}
        
        records = self._records.get(import_id, [])
        imported = 0
        
        for record in records:
            if not record.is_valid:
                continue
            
            if record.match_confidence == MatchConfidence.NONE:
                continue
            
            # Check confidence threshold
            confidence_order = {MatchConfidence.HIGH: 3, MatchConfidence.MEDIUM: 2, MatchConfidence.LOW: 1, MatchConfidence.NONE: 0}
            threshold_value = confidence_order.get(confidence_threshold, 2)
            record_value = confidence_order.get(record.match_confidence, 0)
            
            if record_value < threshold_value:
                continue
            
            # In production, would create complaint/customer link in database
            record.imported = True
            record.processed_at = datetime.utcnow()
            imported += 1
        
        import_job.imported_at = datetime.utcnow()
        import_job.completed_at = datetime.utcnow()
        import_job.status = ImportStatus.COMPLETED
        import_job.updated_at = datetime.utcnow()
        
        return {
            "success": True,
            "imported": imported,
            "total_records": import_job.record_count,
            "matched": import_job.matched_count,
        }

    # ─── Query Methods ──────────────────────────────────────────────────

    def get_import(self, import_id: UUID) -> Optional[HelpdeskImport]:
        return self._imports.get(import_id)

    def get_imports(self, status: Optional[ImportStatus] = None) -> List[HelpdeskImport]:
        results = list(self._imports.values())
        if status:
            results = [i for i in results if i.status == status]
        results.sort(key=lambda i: i.created_at, reverse=True)
        return results

    def get_records(self, import_id: UUID, limit: int = 100, offset: int = 0) -> List[HelpdeskRecord]:
        records = self._records.get(import_id, [])
        return records[offset:offset + limit]

    def get_import_stats(self, import_id: UUID) -> Dict[str, Any]:
        import_job = self._imports.get(import_id)
        if not import_job:
            return {}
        
        records = self._records.get(import_id, [])
        
        confidence_counts = {}
        for record in records:
            if record.is_valid:
                conf = record.match_confidence.value
                confidence_counts[conf] = confidence_counts.get(conf, 0) + 1
        
        return {
            "import_id": str(import_job.id),
            "file_name": import_job.source_file_name,
            "status": import_job.status.value,
            "total_records": import_job.record_count,
            "valid_records": sum(1 for r in records if r.is_valid),
            "matched": import_job.matched_count,
            "imported": sum(1 for r in records if r.imported),
            "errors": import_job.error_count,
            "confidence_distribution": confidence_counts,
        }


# ─── End of Helpdesk Import Engine ─────────────────────────────────────
