"""Tests for Alert Triage module."""

import json
import pytest
from pathlib import Path

from modules.triage.schemas import AlertCreate, TriageOutput, FiveW2H, ActionPlan


# --- Schema validation tests ---

class TestTriageSchemas:
    def test_alert_create_valid(self):
        alert = AlertCreate(
            raw_data={"EventID": 4688, "CommandLine": "powershell.exe -enc ..."},
            source="sentinel",
            title="Suspicious PowerShell",
        )
        assert alert.source == "sentinel"
        assert "EventID" in alert.raw_data

    def test_alert_create_minimal(self):
        alert = AlertCreate(raw_data={"test": True})
        assert alert.source is None
        assert alert.title is None

    def test_triage_output_valid(self):
        output = TriageOutput(
            analise_tecnica="Encoded PowerShell execution detected",
            five_w2h=FiveW2H(what="PowerShell execution", when="2025-01-15T14:23:45Z"),
            iocs=["185.220.101.34", "10.10.5.42"],
            mitre_mapping=[{"technique": "T1059.001", "name": "PowerShell", "confidence": 0.9}],
            risk_score=75,
            severity="P2",
            decisao="Verdadeiro Positivo",
            plano_acao=ActionPlan(n1="Isolate host", n2="Analyze payload", n3="Update detection"),
        )
        assert output.risk_score == 75
        assert output.severity == "P2"
        assert len(output.iocs) == 2

    def test_triage_output_invalid_severity(self):
        with pytest.raises(Exception):
            TriageOutput(
                analise_tecnica="test",
                five_w2h=FiveW2H(),
                risk_score=50,
                severity="INVALID",
                decisao="test",
                plano_acao=ActionPlan(),
            )

    def test_triage_output_risk_score_bounds(self):
        with pytest.raises(Exception):
            TriageOutput(
                analise_tecnica="test",
                five_w2h=FiveW2H(),
                risk_score=150,  # Out of bounds
                severity="P1",
                decisao="test",
                plano_acao=ActionPlan(),
            )


class TestSampleFixtures:
    def test_sample_alerts_valid_json(self):
        fixtures_path = Path(__file__).parent / "fixtures" / "sample_alerts.json"
        with open(fixtures_path) as f:
            alerts = json.load(f)

        assert len(alerts) == 3
        for alert in alerts:
            assert "id" in alert
            assert "raw_data" in alert
            assert "source" in alert

    def test_sample_alerts_can_create_schemas(self):
        fixtures_path = Path(__file__).parent / "fixtures" / "sample_alerts.json"
        with open(fixtures_path) as f:
            alerts = json.load(f)

        for alert_data in alerts:
            alert = AlertCreate(
                raw_data=alert_data["raw_data"],
                source=alert_data["source"],
                title=alert_data["title"],
            )
            assert alert.raw_data is not None
