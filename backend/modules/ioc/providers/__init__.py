"""OSINT provider registry — central list of all enrichment sources."""

from modules.ioc.providers.base import OSINTProvider
from modules.ioc.providers.virustotal import VirusTotalProvider
from modules.ioc.providers.abuseipdb import AbuseIPDBProvider
from modules.ioc.providers.shodan import ShodanInternetDBProvider
from modules.ioc.providers.urlhaus import URLhausProvider
from modules.ioc.providers.greynoise import GreyNoiseProvider
from modules.ioc.providers.ipinfo import IPinfoProvider
from modules.ioc.providers.alienvault import AlienVaultOTXProvider

ALL_PROVIDERS: list[type[OSINTProvider]] = [
    VirusTotalProvider,
    AbuseIPDBProvider,
    ShodanInternetDBProvider,
    URLhausProvider,
    GreyNoiseProvider,
    IPinfoProvider,
    AlienVaultOTXProvider,
]

__all__ = [
    "OSINTProvider",
    "ALL_PROVIDERS",
    "VirusTotalProvider",
    "AbuseIPDBProvider",
    "ShodanInternetDBProvider",
    "URLhausProvider",
    "GreyNoiseProvider",
    "IPinfoProvider",
    "AlienVaultOTXProvider",
]
