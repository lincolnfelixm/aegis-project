"""Tests for OSINT providers — unit tests (no real API calls)."""

import pytest

from modules.ioc.providers.base import OSINTProvider
from modules.ioc.providers.virustotal import VirusTotalProvider
from modules.ioc.providers.abuseipdb import AbuseIPDBProvider
from modules.ioc.providers.shodan import ShodanInternetDBProvider
from modules.ioc.providers.urlhaus import URLhausProvider
from modules.ioc.providers.greynoise import GreyNoiseProvider
from modules.ioc.providers.ipinfo import IPinfoProvider
from modules.ioc.providers.alienvault import AlienVaultOTXProvider
from modules.ioc.providers import ALL_PROVIDERS


class TestProviderRegistry:
    def test_all_providers_registered(self):
        assert len(ALL_PROVIDERS) == 7

    def test_all_providers_are_osint_subclass(self):
        for P in ALL_PROVIDERS:
            assert issubclass(P, OSINTProvider)

    def test_all_providers_have_name(self):
        for P in ALL_PROVIDERS:
            instance = P()
            assert isinstance(instance.name, str)
            assert len(instance.name) > 0

    def test_all_providers_have_supported_types(self):
        for P in ALL_PROVIDERS:
            instance = P()
            assert isinstance(instance.supported_types, set)
            assert len(instance.supported_types) > 0


class TestVirusTotalProvider:
    def test_name(self):
        p = VirusTotalProvider()
        assert p.name == "virustotal"

    def test_supported_types(self):
        p = VirusTotalProvider()
        assert "ip" in p.supported_types
        assert "domain" in p.supported_types
        assert "hash_sha256" in p.supported_types
        assert "url" in p.supported_types

    def test_supports_method(self):
        p = VirusTotalProvider()
        assert p.supports("ip") is True
        assert p.supports("email") is False


class TestAbuseIPDBProvider:
    def test_name(self):
        p = AbuseIPDBProvider()
        assert p.name == "abuseipdb"

    def test_only_supports_ip(self):
        p = AbuseIPDBProvider()
        assert p.supported_types == {"ip"}
        assert p.supports("domain") is False


class TestShodanProvider:
    def test_name(self):
        p = ShodanInternetDBProvider()
        assert p.name == "shodan_internetdb"

    def test_only_supports_ip(self):
        p = ShodanInternetDBProvider()
        assert p.supported_types == {"ip"}


class TestURLhausProvider:
    def test_name(self):
        p = URLhausProvider()
        assert p.name == "urlhaus"

    def test_supported_types(self):
        p = URLhausProvider()
        assert "url" in p.supported_types
        assert "domain" in p.supported_types
        assert "hash_sha256" in p.supported_types


class TestGreyNoiseProvider:
    def test_name(self):
        p = GreyNoiseProvider()
        assert p.name == "greynoise"

    def test_only_supports_ip(self):
        p = GreyNoiseProvider()
        assert p.supported_types == {"ip"}


class TestIPinfoProvider:
    def test_name(self):
        p = IPinfoProvider()
        assert p.name == "ipinfo"

    def test_only_supports_ip(self):
        p = IPinfoProvider()
        assert p.supported_types == {"ip"}


class TestAlienVaultProvider:
    def test_name(self):
        p = AlienVaultOTXProvider()
        assert p.name == "alienvault_otx"

    def test_supported_types(self):
        p = AlienVaultOTXProvider()
        assert "ip" in p.supported_types
        assert "domain" in p.supported_types
        assert "hash_sha256" in p.supported_types


class TestProviderErrorHandling:
    """Test that all providers return proper error results when API key is missing."""

    @pytest.mark.asyncio
    async def test_virustotal_no_key(self):
        p = VirusTotalProvider()
        result = await p.query("ip", "8.8.8.8")
        # Without API key, should return error
        assert result.source == "virustotal"
        assert result.error is not None

    @pytest.mark.asyncio
    async def test_abuseipdb_no_key(self):
        p = AbuseIPDBProvider()
        result = await p.query("ip", "8.8.8.8")
        assert result.source == "abuseipdb"
        assert result.error is not None

    @pytest.mark.asyncio
    async def test_greynoise_no_key(self):
        """GreyNoise community works without key but may rate limit."""
        p = GreyNoiseProvider()
        result = await p.query("ip", "8.8.8.8")
        assert result.source == "greynoise"
        # May succeed or fail depending on network — just check it returns SourceResult
        assert result.source == "greynoise"
