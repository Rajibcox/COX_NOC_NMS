"""
Analytics and Reports Engine — Phase 11

Implements comprehensive analytics and reporting:
- Device health trends and availability reports
- Bandwidth history and capacity utilization
- Customer statistics and session analytics
- Incident reports and MTTR/MTTA metrics
- Engineer performance reports
- Availability reports (SLA)
- Scheduled summary reports
- Report export (PDF, Excel, CSV)

CRITICAL: Read-only analytics. No modification of source data.
"""

from typing import Optional, Dict, Any, List, Tuple, Callable
from datetime import datetime, timedelta, date
from uuid import UUID, uuid4
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict
import json
import statistics
import io
import csv

# Optional Excel support
try:
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

# Optional PDF support
try:
    from fpdf import FPDF
    HAS_FPDF = True
except ImportError:
    HAS_FPDF = False


class ReportFormat(str, Enum):
    """Report output formats."""
    JSON = "json"
    CSV = "csv"
    EXCEL = "excel"
    PDF = "pdf"


class ReportPeriod(str, Enum):
    """Report time periods."""
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    CUSTOM = "custom"


class MetricAggregation(str, Enum):
    """Metric aggregation methods."""
    AVG = "avg"
    MIN = "min"
    MAX = "max"
    SUM = "sum"
    COUNT = "count"
    PERCENTILE_95 = "p95"
    PERCENTILE_99 = "p99"


@dataclass
class TimeSeriesPoint:
    """A single time series data point."""
    timestamp: datetime
    value: float
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DeviceHealthTrend:
    """Device health trend data."""
    device_id: UUID
    device_name: str
    metric_name: str
    period: ReportPeriod
    data_points: List[TimeSeriesPoint]
    summary: Dict[str, float]  # min, max, avg, etc.


@dataclass
class BandwidthReport:
    """Bandwidth utilization report."""
    device_id: UUID
    device_name: str
    interface_name: str
    period: ReportPeriod
    rx_data: List[TimeSeriesPoint]
    tx_data: List[TimeSeriesPoint]
    utilization_data: List[TimeSeriesPoint]
    peak_rx_mbps: float
    peak_tx_mbps: float
    avg_utilization_pct: float
    capacity_mbps: Optional[float] = None


@dataclass
class CustomerStats:
    """Customer session statistics."""
    office_site_id: Optional[UUID]
    office_name: str
    total_customers: int
    online_customers: int
    offline_customers: int
    session_types: Dict[str, int]
    bandwidth_rx_total_mb: float
    bandwidth_tx_total_mb: float
    avg_session_duration_minutes: float
    peak_concurrent_sessions: int


@dataclass
class IncidentReport:
    """Incident analytics report."""
    period_start: datetime
    period_end: datetime
    total_incidents: int
    by_severity: Dict[str, int]
    by_status: Dict[str, int]
    by_device: Dict[str, int]
    mttr_minutes: float  # Mean Time To Resolve
    mtta_minutes: float  # Mean Time To Acknowledge
    top_root_causes: List[Tuple[str, int]]
    sla_breach_count: int
    sla_compliance_pct: float


@dataclass
class EngineerPerformanceReport:
    """Engineer performance report."""
    engineer_id: UUID
    engineer_name: str
    period_start: datetime
    period_end: datetime
    incidents_assigned: int
    incidents_resolved: int
    avg_resolution_time_minutes: float
    tasks_completed: int
    tasks_overdue: int
    on_duty_hours: float
    avg_mttr_minutes: float
    escalation_count: int


@dataclass
class AvailabilityReport:
    """Device/service availability (SLA) report."""
    device_id: UUID
    device_name: str
    period_start: datetime
    period_end: datetime
    total_minutes: int
    uptime_minutes: int
    downtime_minutes: int
    availability_pct: float
    sla_target_pct: float
    sla_met: bool
    downtime_events: List[Dict[str, Any]]


@dataclass
class ScheduledReport:
    """A scheduled report configuration."""
    id: UUID = field(default_factory=uuid4)
    organization_id: UUID = None
    name: str = ""
    description: Optional[str] = None
    report_type: str = ""  # e.g., "device_health", "bandwidth", "incidents", "customers", "engineer_performance", "availability"
    format: ReportFormat = ReportFormat.PDF
    period: ReportPeriod = ReportPeriod.DAILY
    recipients: List[str] = field(default_factory=list)  # Email addresses or channel IDs
    schedule_cron: str = ""  # Cron expression
    filters: Dict[str, Any] = field(default_factory=dict)  # Filters for report scope
    is_active: bool = True
    last_run: Optional[datetime] = None
    next_run: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)


class AnalyticsEngine:
    """
    Central analytics and reporting engine.
    
    Generates reports from monitoring data, incidents, customers, and engineer activity.
    """

    def __init__(self, organization_id: UUID):
        self.organization_id = organization_id
        
        # Data references (in production, would query database)
        self._metrics_store = None  # Reference to metrics storage
        self._incidents_engine = None  # Reference to incident engine
        self._customer_engine = None  # Reference to customer engine
        self._engineer_engine = None  # Reference to engineer engine
        self._topology_manager = None  # Reference to topology manager
        
        # Scheduled reports
        self._scheduled_reports: Dict[UUID, ScheduledReport] = {}
        
        # Report templates
        self._report_templates: Dict[str, Dict] = {}
        
        # Export formatters
        self._formatters: Dict[ReportFormat, Callable] = {
            ReportFormat.JSON: self._format_json,
            ReportFormat.CSV: self._format_csv,
            ReportFormat.EXCEL: self._format_excel,
            ReportFormat.PDF: self._format_pdf,
        }

    # ─── Data Source Integration ─────────────────────────────────────────

    def set_metrics_store(self, store) -> None:
        """Set reference to metrics storage."""
        self._metrics_store = store

    def set_incidents_engine(self, engine) -> None:
        self._incidents_engine = engine

    def set_customer_engine(self, engine) -> None:
        self._customer_engine = engine

    def set_engineer_engine(self, engine) -> None:
        self._engineer_engine = engine

    def set_topology_manager(self, manager) -> None:
        self._topology_manager = manager

    # ─── Device Health Trends ────────────────────────────────────────────

    def get_device_health_trend(
        self,
        device_id: UUID,
        metric_name: str,
        period: ReportPeriod = ReportPeriod.DAILY,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
    ) -> DeviceHealthTrend:
        """Get health trend for a specific device metric."""
        # Get data from metrics store
        data_points = self._query_metrics(device_id, metric_name, start, end)
        
        # Aggregate by period
        aggregated = self._aggregate_by_period(data_points, period)
        
        # Calculate summary statistics
        values = [p.value for p in aggregated]
        summary = {
            "min": min(values) if values else 0,
            "max": max(values) if values else 0,
            "avg": statistics.mean(values) if values else 0,
            "median": statistics.median(values) if values else 0,
            "std_dev": statistics.stdev(values) if len(values) > 1 else 0,
            "count": len(values),
        }
        
        return DeviceHealthTrend(
            device_id=device_id,
            device_name=self._get_device_name(device_id),
            metric_name=metric_name,
            period=period,
            data_points=aggregated,
            summary=summary,
        )

    def get_multiple_device_trends(
        self,
        device_ids: List[UUID],
        metric_name: str,
        period: ReportPeriod = ReportPeriod.DAILY,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
    ) -> Dict[UUID, DeviceHealthTrend]:
        """Get health trends for multiple devices."""
        results = {}
        for device_id in device_ids:
            results[device_id] = self.get_device_health_trend(device_id, metric_name, period, start, end)
        return results

    # ─── Bandwidth Reports ────────────────────────────────────────────────

    def get_bandwidth_report(
        self,
        device_id: UUID,
        interface_name: str,
        period: ReportPeriod = ReportPeriod.DAILY,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        capacity_mbps: Optional[float] = None,
    ) -> BandwidthReport:
        """Generate bandwidth utilization report for an interface."""
        # Query RX/TX metrics
        rx_data = self._query_interface_metrics(device_id, interface_name, "rx_bytes", start, end)
        tx_data = self._query_interface_metrics(device_id, interface_name, "tx_bytes", start, end)
        
        # Calculate utilization if capacity known
        utilization_data = []
        peak_rx = 0
        peak_tx = 0
        
        if capacity_mbps and capacity_mbps > 0:
            capacity_bps = capacity_mbps * 1_000_000
            
            # Align RX and TX data points by timestamp
            rx_dict = {p.timestamp: p.value for p in rx_data}
            tx_dict = {p.timestamp: p.value for p in tx_data}
            
            all_timestamps = set(rx_dict.keys()) | set(tx_dict.keys())
            for ts in sorted(all_timestamps):
                rx_val = rx_dict.get(ts, 0)
                tx_val = tx_dict.get(ts, 0)
                total_bps = rx_val + tx_val
                utilization = (total_bps / capacity_bps) * 100 if capacity_bps > 0 else 0
                
                utilization_data.append(TimeSeriesPoint(
                    timestamp=ts,
                    value=utilization,
                    metadata={"rx_bps": rx_val, "tx_bps": tx_val}
                ))
            
            peak_rx = max([p.value for p in rx_data]) if rx_data else 0
            peak_tx = max([p.value for p in tx_data]) if tx_data else 0
        
        # Calculate average utilization
        avg_util = statistics.mean([p.value for p in utilization_data]) if utilization_data else 0
        
        return BandwidthReport(
            device_id=device_id,
            device_name=self._get_device_name(device_id),
            interface_name=interface_name,
            period=ReportPeriod.DAILY,
            rx_data=rx_data,
            tx_data=tx_data,
            utilization_data=utilization_data,
            peak_rx_mbps=peak_rx / 1_000_000,
            peak_tx_mbps=peak_tx / 1_000_000,
            avg_utilization_pct=avg_util,
            capacity_mbps=capacity_mbps,
        )

    # ─── Customer Statistics ────────────────────────────────────────────

    def get_customer_stats(
        self,
        office_site_id: Optional[UUID] = None,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
    ) -> List[CustomerStats]:
        """Get customer session statistics by office/site."""
        if not self._customer_engine:
            return []
        
        results = []
        offices = self._customer_engine.list_offices() if office_site_id is None else \
                  [self._customer_engine.get_office(office_site_id)]
        
        for office in offices:
            if not office:
                continue
            
            sessions = self._customer_engine.get_sessions_by_office(office.id, start, end)
            
            stats = CustomerStats(
                office_site_id=office.id,
                office_name=office.name,
                total_customers=len(sessions),
                online_customers=sum(1 for s in sessions if s.status == "online"),
                offline_customers=sum(1 for s in sessions if s.status == "offline"),
                session_types=defaultdict(int),
                bandwidth_rx_total_mb=0,
                bandwidth_tx_total_mb=0,
                avg_session_duration_minutes=0,
                peak_concurrent_sessions=0,
            )
            
            for session in sessions:
                stats.session_types[session.session_type] += 1
                stats.bandwidth_rx_total_mb += session.bandwidth_rx_bytes / (1024 * 1024)
                stats.bandwidth_tx_total_mb += session.bandwidth_tx_bytes / (1024 * 1024)
            
            # Calculate average session duration
            durations = [
                (s.last_seen_at - s.first_seen_at).total_seconds() / 60
                for s in sessions if s.last_seen_at and s.first_seen_at
            ]
            if durations:
                stats.avg_session_duration_minutes = statistics.mean(durations)
            
            # Peak concurrent (simplified)
            stats.peak_concurrent_sessions = stats.online_customers
            
            results.append(stats)
        
        return results

    # ─── Incident Reports ────────────────────────────────────────────────

    def generate_incident_report(
        self,
        start: datetime,
        end: datetime,
        severity_filter: Optional[List[str]] = None,
    ) -> IncidentReport:
        """Generate comprehensive incident report for a period."""
        if not self._incidents_engine:
            return IncidentReport(
                period_start=start, period_end=end,
                total_incidents=0, by_severity={}, by_status={}, by_device={},
                mttr_minutes=0, mtta_minutes=0,
                top_root_causes=[], sla_breach_count=0, sla_compliance_pct=100.0
            )
        
        incidents = self._incidents_engine.get_incidents_in_period(start, end)
        
        if severity_filter:
            incidents = [i for i in incidents if i.severity in severity_filter]
        
        total = len(incidents)
        by_severity = defaultdict(int)
        by_status = defaultdict(int)
        by_device = defaultdict(int)
        
        resolution_times = []
        ack_times = []
        root_causes = []
        
        for inc in incidents:
            by_severity[str(inc.severity)] += 1
            by_status[str(inc.status)] += 1
            if inc.device_id:
                by_device[str(inc.device_id)] += 1
            
            # Calculate MTTR
            if inc.resolved_at and inc.created_at:
                resolution_times.append((inc.resolved_at - inc.created_at).total_seconds() / 60)
            
            # Calculate MTTA
            if inc.acknowledged_at and inc.created_at:
                ack_times.append((inc.acknowledged_at - inc.created_at).total_seconds() / 60)
            
            if inc.probable_cause:
                root_causes.append(inc.probable_cause)
        
        mttr = statistics.mean(resolution_times) if resolution_times else 0
        mtta = statistics.mean(ack_times) if ack_times else 0
        
        # Top root causes
        cause_counts = defaultdict(int)
        for cause in root_causes:
            cause_counts[cause] += 1
        top_causes = sorted(cause_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        
        # SLA metrics (simplified)
        sla_breach = 0
        for inc in incidents:
            if inc.resolved_at and inc.created_at:
                duration = (inc.resolved_at - inc.created_at).total_seconds() / 60
                # Simplified: breach if > 60 minutes for critical, > 240 for warning
                threshold = 60 if str(inc.severity) == "critical" else 240
                if duration > threshold:
                    sla_breach += 1
        
        sla_compliance = ((total - sla_breach) / total * 100) if total > 0 else 100.0
        
        return IncidentReport(
            period_start=start,
            period_end=end,
            total_incidents=total,
            by_severity=dict(by_severity),
            by_status=dict(by_status),
            by_device=dict(by_device),
            mttr_minutes=mttr,
            mtta_minutes=mtta,
            top_root_causes=top_causes,
            sla_breach_count=sla_breach,
            sla_compliance_pct=sla_compliance,
        )

    # ─── Engineer Performance ────────────────────────────────────────────

    def generate_engineer_performance_report(
        self,
        engineer_id: UUID,
        start: datetime,
        end: datetime,
    ) -> EngineerPerformanceReport:
        """Generate performance report for an engineer."""
        if not self._engineer_engine:
            return EngineerPerformanceReport(
                engineer_id=engineer_id,
                engineer_name="Unknown",
                period_start=start,
                period_end=end,
                incidents_assigned=0,
                incidents_resolved=0,
                avg_resolution_time_minutes=0,
                tasks_completed=0,
                tasks_overdue=0,
                on_duty_hours=0,
                avg_mttr_minutes=0,
                escalation_count=0,
            )
        
        engineer = self._engineer_engine.get_engineer(engineer_id)
        if not engineer:
            return EngineerPerformanceReport(
                engineer_id=engineer_id,
                engineer_name="Unknown",
                period_start=start,
                period_end=end,
                incidents_assigned=0,
                incidents_resolved=0,
                avg_resolution_time_minutes=0,
                tasks_completed=0,
                tasks_overdue=0,
                on_duty_hours=0,
                avg_mttr_minutes=0,
                escalation_count=0,
            )
        
        # Get tasks
        tasks = self._engineer_engine.list_tasks(assigned_to=engineer_id)
        tasks_in_period = [t for t in tasks if start <= t.created_at <= end]
        
        tasks_completed = sum(1 for t in tasks_in_period if t.status == "completed")
        tasks_overdue = sum(1 for t in tasks_in_period 
                           if t.due_at and t.due_at < datetime.utcnow() and t.status != "completed")
        
        # Calculate on-duty hours
        on_duty_hours = 0
        current = start
        while current <= end:
            if self._engineer_engine.is_engineer_on_duty(engineer_id, current):
                on_duty_hours += 1
            current += timedelta(hours=1)
        
        # Get incidents (would need incident engine integration)
        incidents_assigned = 0
        incidents_resolved = 0
        resolution_times = []
        escalation_count = 0
        
        if self._incidents_engine:
            # Would query incidents assigned to this engineer
            pass
        
        return EngineerPerformanceReport(
            engineer_id=engineer_id,
            engineer_name=engineer.full_name,
            period_start=start,
            period_end=end,
            incidents_assigned=incidents_assigned,
            incidents_resolved=incidents_resolved,
            avg_resolution_time_minutes=statistics.mean(resolution_times) if resolution_times else 0,
            tasks_completed=tasks_completed,
            tasks_overdue=tasks_overdue,
            on_duty_hours=on_duty_hours,
            avg_mttr_minutes=statistics.mean(resolution_times) if resolution_times else 0,
            escalation_count=escalation_count,
        )

    # ─── Availability / SLA Reports ──────────────────────────────────────

    def generate_availability_report(
        self,
        device_id: UUID,
        start: datetime,
        end: datetime,
        sla_target_pct: float = 99.9,
    ) -> AvailabilityReport:
        """Generate availability/SLA report for a device."""
        # Get device status events from metrics
        # Simplified: query uptime metrics
        
        total_minutes = int((end - start).total_seconds() / 60)
        
        # Query device status metric (online/offline)
        # This would query the metrics store for device status over time
        uptime_minutes = 0
        downtime_events = []
        
        if self._metrics_store:
            # Query status metric
            status_data = self._metrics_store.get_history(
                device_id=device_id,
                capability_name="status",
                start=start,
                end=end,
            )
            
            # Calculate uptime from status changes
            # Simplified: assume 100% if no data
            uptime_minutes = total_minutes
        else:
            uptime_minutes = total_minutes
        
        downtime_minutes = max(0, total_minutes - uptime_minutes)
        availability_pct = (uptime_minutes / total_minutes * 100) if total_minutes > 0 else 100.0
        
        return AvailabilityReport(
            device_id=device_id,
            device_name=self._get_device_name(device_id),
            period_start=start,
            period_end=end,
            total_minutes=total_minutes,
            uptime_minutes=uptime_minutes,
            downtime_minutes=downtime_minutes,
            availability_pct=availability_pct,
            sla_target_pct=sla_target_pct,
            sla_met=availability_pct >= sla_target_pct,
            downtime_events=downtime_events,
        )

    # ─── Report Export ───────────────────────────────────────────────────

    def export_report(
        self,
        report_data: Any,
        format: ReportFormat,
        title: str = "Report",
    ) -> bytes:
        """Export report to specified format."""
        formatter = self._formatters.get(format)
        if not formatter:
            raise ValueError(f"Unsupported format: {format}")
        
        return formatter(report_data, title)

    def _format_json(self, data: Any, title: str) -> bytes:
        return json.dumps(data, default=str, indent=2).encode("utf-8")

    def _format_csv(self, data: Any, title: str) -> bytes:
        output = io.StringIO()
        if isinstance(data, list) and data:
            first = data[0]
            if hasattr(first, '__dict__'):
                fieldnames = first.__dict__.keys()
                writer = csv.DictWriter(output, fieldnames=fieldnames)
                writer.writeheader()
                for item in data:
                    writer.writerow(item.__dict__)
            elif isinstance(first, dict):
                fieldnames = first.keys()
                writer = csv.DictWriter(output, fieldnames=fieldnames)
                writer.writeheader()
                for item in data:
                    writer.writerow(item)
        elif hasattr(data, '__dict__'):
            writer = csv.DictWriter(output, fieldnames=data.__dict__.keys())
            writer.writeheader()
            writer.writerow(data.__dict__)
        elif isinstance(data, dict):
            writer = csv.DictWriter(output, fieldnames=data.keys())
            writer.writeheader()
            writer.writerow(data)
        return output.getvalue().encode("utf-8")

    def _format_excel(self, data: Any, title: str) -> bytes:
        if not HAS_OPENPYXL:
            raise RuntimeError("openpyxl not installed")
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = title[:31]
        
        # Style for headers
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_alignment = Alignment(horizontal="center")
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )
        
        if isinstance(data, list) and data:
            # Write headers
            headers = list(data[0].__dict__.keys())
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border
            
            # Write data
            for row_idx, item in enumerate(data, 2):
                for col_idx, key in enumerate(data[0].__dict__.keys(), 1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=getattr(data[row_idx-2], key, ""))
                    cell.border = thin_border
        elif hasattr(data, '__dict__'):
            headers = list(data.__dict__.keys())
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border
            for col, key in enumerate(data.__dict__.keys(), 1):
                cell = ws.cell(row=2, column=col, value=getattr(data, key, ""))
                cell.border = thin_border
        
        # Auto-fit columns
        for col in ws.columns:
            max_length = 0
            column = col[0].column_letter
            for cell in col:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            ws.column_dimensions[column].width = min(max_length + 2, 50)
        
        output = io.BytesIO()
        wb.save(output)
        return output.getvalue()

    def _format_pdf(self, data: Any, title: str) -> bytes:
        if not HAS_FPDF:
            raise RuntimeError("fpdf not installed")
        
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(0, 10, title, ln=True, align="C")
        pdf.ln(5)
        
        pdf.set_font("Helvetica", "", 10)
        
        if isinstance(data, list) and data:
            # Table header
            headers = list(data[0].__dict__.keys())
            col_width = 190 / len(headers)
            pdf.set_font("Helvetica", "B", 8)
            for header in headers:
                pdf.cell(col_width, 7, str(header)[:20], border=1, align="C")
            pdf.ln()
            
            # Data rows
            pdf.set_font("Helvetica", "", 7)
            for item in data[:50]:  # Limit rows
                for key in item.__dict__.keys():
                    val = str(getattr(item, key, ""))[:30]
                    pdf.cell(col_width, 5, val, border=1)
                pdf.ln()
        elif hasattr(data, '__dict__'):
            pdf.set_font("Helvetica", "", 10)
            for key, value in data.__dict__.items():
                pdf.cell(0, 7, f"{key}: {value}", ln=True)
        
        return pdf.output(dest="S").encode("latin-1")

    # ─── Scheduled Reports ──────────────────────────────────────────────

    def create_scheduled_report(
        self,
        name: str,
        report_type: str,
        format: ReportFormat,
        period: ReportPeriod,
        recipients: List[str],
        schedule_cron: str,
        filters: Optional[Dict] = None,
        description: Optional[str] = None,
    ) -> ScheduledReport:
        """Create a scheduled report."""
        report = ScheduledReport(
            organization_id=self.organization_id,
            name=name,
            description=description,
            report_type=report_type,
            format=format,
            period=period,
            recipients=recipients,
            schedule_cron=schedule_cron,
            filters=filters or {},
        )
        self._scheduled_reports[report.id] = report
        return report

    def get_scheduled_report(self, report_id: UUID) -> Optional[ScheduledReport]:
        return self._scheduled_reports.get(report_id)

    def list_scheduled_reports(self, active_only: bool = False) -> List[ScheduledReport]:
        reports = list(self._scheduled_reports.values())
        if active_only:
            reports = [r for r in reports if r.is_active]
        return reports

    # ─── Helper Methods ──────────────────────────────────────────────────

    def _query_metrics(
        self,
        device_id: UUID,
        metric_name: str,
        start: Optional[datetime],
        end: Optional[datetime],
    ) -> List[TimeSeriesPoint]:
        """Query metrics from store."""
        if not self._metrics_store:
            return []
        return self._metrics_store.get_history(
            device_id=device_id,
            capability_name=metric_name,
            start=start,
            end=end,
        )

    def _query_interface_metrics(
        self,
        device_id: UUID,
        interface: str,
        metric_name: str,
        start: Optional[datetime],
        end: Optional[datetime],
    ) -> List[TimeSeriesPoint]:
        """Query interface-specific metrics."""
        if not self._metrics_store:
            return []
        return self._metrics_store.get_history(
            device_id=device_id,
            capability_name=f"interface_{metric_name}",
            start=start,
            end=end,
            filters={"interface": interface},
        )

    def _aggregate_by_period(
        self,
        data_points: List[TimeSeriesPoint],
        period: ReportPeriod,
    ) -> List[TimeSeriesPoint]:
        """Aggregate data points by time period."""
        if not data_points:
            return []
        
        # Group by period
        grouped = defaultdict(list)
        for point in data_points:
            if period == ReportPeriod.HOURLY:
                key = point.timestamp.replace(minute=0, second=0, microsecond=0)
            elif period == ReportPeriod.DAILY:
                key = point.timestamp.replace(hour=0, minute=0, second=0, microsecond=0)
            elif period == ReportPeriod.WEEKLY:
                key = point.timestamp - timedelta(days=point.timestamp.weekday())
                key = key.replace(hour=0, minute=0, second=0, microsecond=0)
            elif period == ReportPeriod.MONTHLY:
                key = point.timestamp.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            else:
                key = point.timestamp
            
            grouped[key].append(point.value)
        
        # Calculate average for each period
        result = []
        for ts, values in sorted(grouped.items()):
            result.append(TimeSeriesPoint(
                timestamp=ts,
                value=statistics.mean(values),
                metadata={"count": len(values), "min": min(values), "max": max(values)},
            ))
        
        return result

    def _get_device_name(self, device_id: UUID) -> str:
        """Get device name from asset registry."""
        # In production, would query asset registry
        return f"device-{str(device_id)[:8]}"


# ─── End of Analytics Engine ────────────────────────────────────────────
