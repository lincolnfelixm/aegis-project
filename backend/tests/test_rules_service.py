"""Tests for Detection Rule Generator service — unit tests."""

import pytest

from modules.rules.service import (
    _extract_yaml_from_response,
    _extract_code_from_response,
    _basic_sigma_validation,
)


class TestYAMLExtraction:
    def test_plain_yaml(self):
        text = "title: My Rule\nlogsource:\n  category: test"
        assert "title: My Rule" in _extract_yaml_from_response(text)

    def test_fenced_yaml(self):
        text = "Here's the rule:\n```yaml\ntitle: My Rule\nlogsource:\n  category: test\n```\nDone."
        result = _extract_yaml_from_response(text)
        assert "title: My Rule" in result
        assert "```" not in result

    def test_fenced_no_lang(self):
        text = "```\ntitle: My Rule\n```"
        result = _extract_yaml_from_response(text)
        assert "title: My Rule" in result


class TestCodeExtraction:
    def test_fenced_code(self):
        text = "```kql\nSecurityEvent | where EventID == 4688\n```"
        result = _extract_code_from_response(text)
        assert "SecurityEvent" in result
        assert "```" not in result

    def test_plain_code(self):
        text = "SecurityEvent | where EventID == 4688"
        result = _extract_code_from_response(text)
        assert "SecurityEvent" in result


class TestSigmaValidation:
    def test_valid_sigma(self):
        yaml_text = """
title: Test Rule
logsource:
  category: process_creation
  product: windows
detection:
  selection:
    CommandLine|contains: 'powershell'
  condition: selection
level: medium
"""
        errors = _basic_sigma_validation(yaml_text)
        assert len(errors) == 0

    def test_missing_title(self):
        yaml_text = """
logsource:
  category: test
detection:
  selection:
    field: value
  condition: selection
"""
        errors = _basic_sigma_validation(yaml_text)
        assert any("title" in e for e in errors)

    def test_missing_detection(self):
        yaml_text = """
title: Test
logsource:
  category: test
"""
        errors = _basic_sigma_validation(yaml_text)
        assert any("detection" in e for e in errors)

    def test_missing_condition(self):
        yaml_text = """
title: Test
logsource:
  category: test
detection:
  selection:
    field: value
"""
        errors = _basic_sigma_validation(yaml_text)
        assert any("condition" in e for e in errors)
