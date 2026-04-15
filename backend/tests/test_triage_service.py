"""Tests for Alert Triage service — unit tests for JSON parsing."""

import pytest

from modules.triage.service import _extract_json_from_response


class TestJSONExtraction:
    def test_plain_json(self):
        text = '{"analise_tecnica": "test", "risk_score": 50}'
        result = _extract_json_from_response(text)
        assert result["risk_score"] == 50

    def test_fenced_json(self):
        text = 'Here is the analysis:\n```json\n{"analise_tecnica": "test", "risk_score": 75}\n```'
        result = _extract_json_from_response(text)
        assert result["risk_score"] == 75

    def test_json_with_preamble(self):
        text = 'Based on my analysis, the result is:\n\n{"analise_tecnica": "encoded powershell", "risk_score": 80}'
        result = _extract_json_from_response(text)
        assert result["risk_score"] == 80

    def test_invalid_json_raises(self):
        text = "This is not JSON at all"
        with pytest.raises(ValueError):
            _extract_json_from_response(text)

    def test_nested_json(self):
        text = '{"analise_tecnica": "test", "five_w2h": {"what": "powershell execution"}, "risk_score": 60}'
        result = _extract_json_from_response(text)
        assert result["five_w2h"]["what"] == "powershell execution"
