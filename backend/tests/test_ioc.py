"""Tests for IoC Enrichment module."""

import pytest

from modules.ioc.service import detect_ioc_type


class TestIoCTypeDetection:
    def test_ipv4(self):
        assert detect_ioc_type("8.8.8.8") == "ip"
        assert detect_ioc_type("192.168.1.1") == "ip"

    def test_ipv6(self):
        assert detect_ioc_type("2001:0db8:85a3::8a2e:0370:7334") == "ip"

    def test_md5(self):
        assert detect_ioc_type("d41d8cd98f00b204e9800998ecf8427e") == "hash_md5"

    def test_sha1(self):
        assert detect_ioc_type("da39a3ee5e6b4b0d3255bfef95601890afd80709") == "hash_sha1"

    def test_sha256(self):
        assert detect_ioc_type("e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855") == "hash_sha256"

    def test_domain(self):
        assert detect_ioc_type("evil.com") == "domain"
        assert detect_ioc_type("malware.bad-domain.net") == "domain"

    def test_url(self):
        assert detect_ioc_type("https://evil.com/payload.exe") == "url"
        assert detect_ioc_type("http://192.168.1.1/c2") == "url"

    def test_email(self):
        assert detect_ioc_type("attacker@evil.com") == "email"

    def test_unknown(self):
        assert detect_ioc_type("not_a_valid_ioc") == "unknown"

    def test_whitespace_handling(self):
        assert detect_ioc_type("  8.8.8.8  ") == "ip"
        assert detect_ioc_type("  evil.com  ") == "domain"
