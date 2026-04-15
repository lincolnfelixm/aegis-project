"""Tests for Severity Classifier module."""

import pytest
from fastapi.testclient import TestClient


class TestSeverityScoring:
    """Test the severity classification scoring engine."""

    def _classify(self, **kwargs):
        """Helper to call the scoring logic directly."""
        from modules.severity.router import classify_severity, SeverityRequest
        import asyncio

        defaults = {
            "alert_source": "EDR",
            "alert_type": "test",
            "affected_assets": [],
            "asset_criticality": "medium",
            "data_sensitivity": "internal",
            "time_of_day": "business_hours",
        }
        defaults.update(kwargs)
        req = SeverityRequest(**defaults)
        return asyncio.get_event_loop().run_until_complete(classify_severity(req))

    def test_p1_critical_assets(self):
        result = self._classify(
            asset_criticality="critical",
            data_sensitivity="restricted",
            affected_assets=["DC01", "DC02", "FS01", "DB01", "WEB01"],
            time_of_day="weekend",
        )
        assert result.severity == "P1"
        assert result.score >= 75
        assert result.sla_hours == 1

    def test_p2_high_severity(self):
        result = self._classify(
            asset_criticality="high",
            data_sensitivity="confidential",
            affected_assets=["WS-HR-015", "WS-HR-016"],
            time_of_day="off_hours",
        )
        assert result.severity == "P2"
        assert result.sla_hours == 4

    def test_p3_medium_severity(self):
        result = self._classify(
            asset_criticality="medium",
            data_sensitivity="internal",
            affected_assets=["WS-DEV-001"],
            time_of_day="business_hours",
        )
        assert result.severity == "P3"
        assert result.sla_hours == 24

    def test_p4_low_severity(self):
        result = self._classify(
            asset_criticality="low",
            data_sensitivity="public",
            affected_assets=[],
            time_of_day="business_hours",
        )
        assert result.severity == "P4"
        assert result.sla_hours == 72

    def test_score_range(self):
        result = self._classify()
        assert 0 <= result.score <= 100

    def test_factors_present(self):
        result = self._classify(
            asset_criticality="high",
            data_sensitivity="confidential",
        )
        assert "asset_criticality" in result.factors
        assert "data_sensitivity" in result.factors
        assert "time_of_day" in result.factors
        assert "affected_assets" in result.factors

    def test_escalation_path_p1(self):
        result = self._classify(
            asset_criticality="critical",
            data_sensitivity="restricted",
            affected_assets=["A", "B", "C", "D", "E"],
            time_of_day="weekend",
        )
        assert "CISO" in result.escalation_path

    def test_affected_assets_weight(self):
        result_0 = self._classify(affected_assets=[])
        result_5 = self._classify(affected_assets=["A", "B", "C", "D", "E"])
        assert result_5.score > result_0.score
