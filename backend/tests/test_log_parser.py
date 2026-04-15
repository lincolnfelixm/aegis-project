"""Tests for Log Parser module."""

import pytest

from modules.logs.router import (
    _detect_format, _extract_iocs, _parse_cef, _parse_json_log,
    _parse_syslog, _parse_leef, _parse_xml, _parse_csv,
)


class TestFormatDetection:
    def test_cef(self):
        assert _detect_format("CEF:0|Vendor|Product|1.0|100|Name|5|key=value") == "cef"

    def test_leef(self):
        assert _detect_format("LEEF:1.0|IBM|QRadar|7.3|100|src=1.2.3.4") == "leef"

    def test_json_object(self):
        assert _detect_format('{"event": "test"}') == "json"

    def test_json_array(self):
        assert _detect_format('[{"event": "test"}]') == "json"

    def test_syslog(self):
        assert _detect_format("<14>Jan 15 14:25:00 host message") == "syslog"

    def test_xml(self):
        assert _detect_format("<Event xmlns='http://schemas.microsoft.com'>") == "xml"

    def test_xml_declaration(self):
        assert _detect_format("<?xml version='1.0'?><Event/>") == "xml"

    def test_csv(self):
        assert _detect_format("field1,field2,field3,field4") == "csv"

    def test_unknown(self):
        assert _detect_format("just some random text") == "unknown"


class TestIoCExtraction:
    def test_extracts_ips(self):
        iocs = _extract_iocs("src=10.10.5.42 dst=185.220.101.34")
        assert "10.10.5.42" in iocs
        assert "185.220.101.34" in iocs

    def test_filters_localhost(self):
        iocs = _extract_iocs("src=127.0.0.1 dst=8.8.8.8")
        assert "127.0.0.1" not in iocs
        assert "8.8.8.8" in iocs

    def test_extracts_hashes(self):
        iocs = _extract_iocs("hash=d41d8cd98f00b204e9800998ecf8427e")
        assert "d41d8cd98f00b204e9800998ecf8427e" in iocs

    def test_extracts_domains(self):
        iocs = _extract_iocs("connected to evil.com on port 443")
        assert "evil.com" in iocs


class TestCEFParser:
    def test_basic_cef(self):
        line = "CEF:0|Microsoft|Windows|10.0|4688|Process Creation|5|src=10.10.5.42 dst=185.220.101.34 duser=jdoe"
        event = _parse_cef(line)
        assert event.source_ip == "10.10.5.42"
        assert event.dest_ip == "185.220.101.34"
        assert event.user == "jdoe"
        assert len(event.extracted_iocs) > 0


class TestLEEFParser:
    def test_basic_leef(self):
        line = "LEEF:1.0|IBM|QRadar|7.3|100|src=10.0.0.5\tdst=192.168.1.1\tusrName=admin\tcat=NetworkActivity"
        event = _parse_leef(line)
        assert event.source_ip == "10.0.0.5"
        assert event.dest_ip == "192.168.1.1"
        assert event.user == "admin"
        assert event.action == "NetworkActivity"

    def test_leef_extracts_iocs(self):
        line = "LEEF:1.0|Vendor|Product|1.0|42|src=185.220.101.34\tdst=10.0.0.1"
        event = _parse_leef(line)
        assert "185.220.101.34" in event.extracted_iocs

    def test_leef_metadata(self):
        line = "LEEF:1.0|IBM|QRadar|7.3|200|key=value"
        event = _parse_leef(line)
        assert event.raw_fields.get("vendor") == "IBM"
        assert event.raw_fields.get("product") == "QRadar"


class TestXMLParser:
    def test_basic_xml_event(self):
        xml = (
            "<Event><System>"
            "<EventID>4688</EventID>"
            "<TimeCreated SystemTime='2025-01-15T14:25:00Z'/>"
            "</System><EventData>"
            "<Data Name='TargetUserName'>jdoe</Data>"
            "<Data Name='IpAddress'>10.10.5.42</Data>"
            "</EventData></Event>"
        )
        event = _parse_xml(xml)
        assert event.timestamp == "2025-01-15T14:25:00Z"
        assert event.user == "jdoe"
        assert event.action == "4688"

    def test_invalid_xml(self):
        event = _parse_xml("not valid xml <><>")
        assert "parse_error" in event.raw_fields

    def test_xml_extracts_iocs(self):
        xml = "<Event><Data>src=185.220.101.34 dst=10.0.0.1</Data></Event>"
        event = _parse_xml(xml)
        assert "185.220.101.34" in event.extracted_iocs


class TestCSVParser:
    def test_csv_with_headers(self):
        header = "timestamp,source_ip,dest_ip,user,action"
        line = "2025-01-15T14:25:00Z,10.10.5.42,185.220.101.34,jdoe,login_failed"
        event = _parse_csv(line, header)
        assert event.timestamp == "2025-01-15T14:25:00Z"
        assert event.source_ip == "10.10.5.42"
        assert event.dest_ip == "185.220.101.34"
        assert event.user == "jdoe"
        assert event.action == "login_failed"

    def test_csv_without_headers(self):
        line = "2025-01-15,10.0.0.5,blocked,admin"
        event = _parse_csv(line, None)
        assert "field_0" in event.raw_fields
        assert event.raw_fields["field_0"] == "2025-01-15"

    def test_csv_extracts_iocs(self):
        header = "src,dst,hash"
        line = "10.10.5.42,185.220.101.34,d41d8cd98f00b204e9800998ecf8427e"
        event = _parse_csv(line, header)
        assert "185.220.101.34" in event.extracted_iocs
        assert "d41d8cd98f00b204e9800998ecf8427e" in event.extracted_iocs


class TestJSONParser:
    def test_standard_json_log(self):
        line = '{"timestamp":"2025-01-15T16:45:12Z","source_ip":"91.132.56.78","user":"admin","action":"login_failed"}'
        event = _parse_json_log(line)
        assert event.timestamp == "2025-01-15T16:45:12Z"
        assert event.source_ip == "91.132.56.78"
        assert event.user == "admin"
        assert event.action == "login_failed"

    def test_invalid_json(self):
        event = _parse_json_log("not valid json")
        assert "parse_error" in event.raw_fields


class TestSyslogParser:
    def test_basic_syslog(self):
        line = "<14>Jan 15 14:25:00 fw-01 traffic: allow src=10.10.5.42"
        event = _parse_syslog(line)
        assert "14:25:00" in (event.timestamp or "")
        assert len(event.extracted_iocs) > 0
