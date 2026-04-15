"""API routes for Log Parser & Normalizer module."""

import re
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/logs", tags=["Log Parser"])


class LogParseRequest(BaseModel):
    raw_log: str = Field(..., description="Raw log text (CEF, LEEF, JSON, Syslog, CSV, EVTX XML)")
    format_hint: Optional[str] = Field(None, description="Format hint: cef, leef, json, syslog, xml, csv")


class NormalizedEvent(BaseModel):
    timestamp: Optional[str] = None
    source_ip: Optional[str] = None
    dest_ip: Optional[str] = None
    user: Optional[str] = None
    action: Optional[str] = None
    outcome: Optional[str] = None
    raw_fields: Dict[str, Any] = {}
    extracted_iocs: List[str] = []


class LogParseResponse(BaseModel):
    detected_format: str
    events: List[NormalizedEvent]
    event_count: int
    parse_errors: List[str] = []


# --- Format detection heuristics ---

IP_PATTERN = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
HASH_PATTERN = re.compile(r"\b[a-fA-F0-9]{32,64}\b")
DOMAIN_PATTERN = re.compile(r"\b(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}\b")


def _detect_format(raw: str) -> str:
    """Detect log format from content heuristics."""
    stripped = raw.strip()
    if stripped.startswith("CEF:"):
        return "cef"
    if stripped.startswith("LEEF:"):
        return "leef"
    if stripped.startswith("{") or stripped.startswith("["):
        return "json"
    if stripped.startswith("<Event") or stripped.startswith("<?xml"):
        return "xml"
    if re.match(r"^<\d+>", stripped):
        return "syslog"
    if "," in stripped and stripped.count(",") > 2:
        return "csv"
    return "unknown"


def _extract_iocs(text: str) -> List[str]:
    """Extract potential IoCs from raw text."""
    iocs = set()
    iocs.update(IP_PATTERN.findall(text))
    iocs.update(HASH_PATTERN.findall(text))
    for domain in DOMAIN_PATTERN.findall(text):
        if "." in domain and not domain.replace(".", "").isdigit():
            iocs.add(domain)
    # Filter out common false positives
    iocs.discard("0.0.0.0")
    iocs.discard("127.0.0.1")
    return sorted(iocs)


def _parse_cef(raw: str) -> NormalizedEvent:
    """Parse a CEF (Common Event Format) log line."""
    fields: Dict[str, Any] = {}
    parts = raw.split("|", 7)
    if len(parts) >= 7:
        fields["cef_version"] = parts[0]
        fields["device_vendor"] = parts[1]
        fields["device_product"] = parts[2]
        fields["device_version"] = parts[3]
        fields["signature_id"] = parts[4]
        fields["name"] = parts[5]
        fields["severity"] = parts[6]

    # Parse extension key=value pairs
    extension = parts[7] if len(parts) > 7 else ""
    for match in re.finditer(r"(\w+)=([^\s]+(?:\s+(?!\w+=)[^\s]+)*)", extension):
        fields[match.group(1)] = match.group(2)

    return NormalizedEvent(
        timestamp=fields.get("rt") or fields.get("end"),
        source_ip=fields.get("src"),
        dest_ip=fields.get("dst"),
        user=fields.get("duser") or fields.get("suser"),
        action=fields.get("name", fields.get("act")),
        outcome=fields.get("outcome"),
        raw_fields=fields,
        extracted_iocs=_extract_iocs(raw),
    )


def _parse_json_log(raw: str) -> NormalizedEvent:
    """Parse a JSON-formatted log entry."""
    import json
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return NormalizedEvent(raw_fields={"parse_error": "Invalid JSON"}, extracted_iocs=_extract_iocs(raw))

    # Map common field names to normalized schema
    field_map = {
        "timestamp": ["timestamp", "@timestamp", "time", "date", "created_at", "eventTime"],
        "source_ip": ["source_ip", "src_ip", "srcip", "sourceAddress", "IpAddress", "src"],
        "dest_ip": ["dest_ip", "dst_ip", "dstip", "destinationAddress", "dst"],
        "user": ["user", "username", "userName", "TargetUserName", "actor"],
        "action": ["action", "event_type", "eventType", "EventType", "activity"],
        "outcome": ["outcome", "result", "status", "disposition"],
    }

    normalized: Dict[str, Optional[str]] = {}
    for norm_key, candidates in field_map.items():
        for candidate in candidates:
            if candidate in data:
                normalized[norm_key] = str(data[candidate])
                break

    return NormalizedEvent(
        timestamp=normalized.get("timestamp"),
        source_ip=normalized.get("source_ip"),
        dest_ip=normalized.get("dest_ip"),
        user=normalized.get("user"),
        action=normalized.get("action"),
        outcome=normalized.get("outcome"),
        raw_fields=data if isinstance(data, dict) else {"data": data},
        extracted_iocs=_extract_iocs(raw),
    )


def _parse_syslog(raw: str) -> NormalizedEvent:
    """Parse a syslog-formatted log entry."""
    fields: Dict[str, Any] = {}
    match = re.match(r"<(\d+)>(\w+ \d+ [\d:]+) (\S+) (.+)", raw)
    if match:
        fields["priority"] = match.group(1)
        fields["timestamp_raw"] = match.group(2)
        fields["hostname"] = match.group(3)
        fields["message"] = match.group(4)

    return NormalizedEvent(
        timestamp=fields.get("timestamp_raw"),
        action=fields.get("message", "")[:200],
        raw_fields=fields,
        extracted_iocs=_extract_iocs(raw),
    )


def _parse_leef(raw: str) -> NormalizedEvent:
    """Parse a LEEF (Log Event Extended Format) log line."""
    fields: Dict[str, Any] = {}
    parts = raw.split("|", 5)
    if len(parts) >= 5:
        fields["leef_version"] = parts[0]
        fields["vendor"] = parts[1]
        fields["product"] = parts[2]
        fields["version"] = parts[3]
        fields["event_id"] = parts[4]

    # LEEF 2.0 uses a custom delimiter (6th field), LEEF 1.0 uses tab
    extension = parts[5] if len(parts) > 5 else ""
    delimiter = "\t"
    if fields.get("leef_version", "").startswith("LEEF:2"):
        # LEEF 2.0: first char of extension is the delimiter
        if extension:
            delimiter = extension[0]
            extension = extension[1:]

    for pair in extension.split(delimiter):
        if "=" in pair:
            key, _, value = pair.partition("=")
            fields[key.strip()] = value.strip()

    return NormalizedEvent(
        timestamp=fields.get("devTime") or fields.get("devTimeFormat"),
        source_ip=fields.get("src"),
        dest_ip=fields.get("dst"),
        user=fields.get("usrName") or fields.get("identSrc"),
        action=fields.get("cat") or fields.get("event_id"),
        outcome=fields.get("action"),
        raw_fields=fields,
        extracted_iocs=_extract_iocs(raw),
    )


def _parse_xml(raw: str) -> NormalizedEvent:
    """Parse an XML-formatted log entry (e.g., Windows EVTX)."""
    import xml.etree.ElementTree as ET
    fields: Dict[str, Any] = {}

    try:
        # Strip namespace for easier parsing
        clean = re.sub(r'\s+xmlns[^"]*"[^"]*"', "", raw)
        root = ET.fromstring(clean)

        # Walk all elements and flatten into fields
        for elem in root.iter():
            tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
            # Handle Windows EventLog <Data Name="key">value</Data> pattern
            if tag == "Data" and "Name" in elem.attrib:
                data_name = elem.attrib["Name"]
                fields[data_name] = (elem.text or "").strip()
                continue
            if elem.text and elem.text.strip():
                fields[tag] = elem.text.strip()
            for attr_key, attr_val in elem.attrib.items():
                fields[f"{tag}_{attr_key}"] = attr_val
    except ET.ParseError:
        fields["parse_error"] = "Invalid XML"

    # Map common Windows Event Log fields
    return NormalizedEvent(
        timestamp=fields.get("TimeCreated_SystemTime") or fields.get("TimeCreated"),
        source_ip=fields.get("IpAddress") or fields.get("SourceAddress"),
        dest_ip=fields.get("DestAddress") or fields.get("DestinationAddress"),
        user=fields.get("TargetUserName") or fields.get("SubjectUserName"),
        action=fields.get("EventID") or fields.get("TaskDisplayName"),
        outcome=fields.get("Keywords") or fields.get("Status"),
        raw_fields=fields,
        extracted_iocs=_extract_iocs(raw),
    )


def _parse_csv(raw: str, header_line: Optional[str] = None) -> NormalizedEvent:
    """Parse a CSV-formatted log line using optional headers."""
    import csv
    import io

    fields: Dict[str, Any] = {}
    reader = csv.reader(io.StringIO(raw))
    values = next(reader, [])

    if header_line:
        header_reader = csv.reader(io.StringIO(header_line))
        headers = next(header_reader, [])
        for i, header in enumerate(headers):
            if i < len(values):
                fields[header.strip()] = values[i].strip()
    else:
        for i, val in enumerate(values):
            fields[f"field_{i}"] = val.strip()

    # Map common CSV column names to normalized schema
    field_map = {
        "timestamp": ["timestamp", "time", "date", "datetime", "event_time"],
        "source_ip": ["source_ip", "src_ip", "srcip", "src", "source"],
        "dest_ip": ["dest_ip", "dst_ip", "dstip", "dst", "destination"],
        "user": ["user", "username", "user_name", "account"],
        "action": ["action", "event", "event_type", "activity", "message"],
        "outcome": ["outcome", "result", "status", "disposition"],
    }
    normalized: Dict[str, Optional[str]] = {}
    lower_fields = {k.lower(): v for k, v in fields.items()}
    for norm_key, candidates in field_map.items():
        for c in candidates:
            if c in lower_fields:
                normalized[norm_key] = str(lower_fields[c])
                break

    return NormalizedEvent(
        timestamp=normalized.get("timestamp"),
        source_ip=normalized.get("source_ip"),
        dest_ip=normalized.get("dest_ip"),
        user=normalized.get("user"),
        action=normalized.get("action"),
        outcome=normalized.get("outcome"),
        raw_fields=fields,
        extracted_iocs=_extract_iocs(raw),
    )


@router.post("/parse", response_model=LogParseResponse)
async def parse_log(data: LogParseRequest) -> LogParseResponse:
    """Parse and normalize a raw log entry with auto-format detection."""
    fmt = data.format_hint or _detect_format(data.raw_log)
    events: List[NormalizedEvent] = []
    errors: List[str] = []

    lines = [line.strip() for line in data.raw_log.strip().split("\n") if line.strip()]

    # For CSV, use first line as header if multiple lines
    csv_header: Optional[str] = None
    if fmt == "csv" and len(lines) > 1:
        csv_header = lines[0]
        lines = lines[1:]

    for i, line in enumerate(lines):
        try:
            if fmt == "cef":
                events.append(_parse_cef(line))
            elif fmt == "leef":
                events.append(_parse_leef(line))
            elif fmt == "json":
                events.append(_parse_json_log(line))
            elif fmt == "syslog":
                events.append(_parse_syslog(line))
            elif fmt == "xml":
                events.append(_parse_xml(line))
            elif fmt == "csv":
                events.append(_parse_csv(line, csv_header))
            else:
                # Fallback: extract what we can
                events.append(NormalizedEvent(
                    raw_fields={"raw_line": line, "line_number": i + 1},
                    extracted_iocs=_extract_iocs(line),
                ))
        except Exception as e:
            errors.append(f"Line {i + 1}: {str(e)}")
            logger.warning("Failed to parse line %d: %s", i + 1, e)

    return LogParseResponse(
        detected_format=fmt,
        events=events,
        event_count=len(events),
        parse_errors=errors,
    )
