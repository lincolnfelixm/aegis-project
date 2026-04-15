"""API routes for API key management."""

import os
import logging
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

import config
from config import reload_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/settings", tags=["Settings"])

# --- Provider registry ---

PROVIDERS: List[Dict] = [
    {
        "id": "abusech",
        "name": "abuse.ch",
        "env_var": "ABUSECH_AUTH_KEY",
        "setting_attr": "abusech_auth_key",
        "description": "URLhaus, MalwareBazaar, ThreatFox",
        "signup_url": "https://auth.abuse.ch/",
    },
    {
        "id": "virustotal",
        "name": "VirusTotal",
        "env_var": "VIRUSTOTAL_API_KEY",
        "setting_attr": "virustotal_api_key",
        "description": "File, URL, IP and domain scanning",
        "signup_url": "https://www.virustotal.com/",
    },
    {
        "id": "abuseipdb",
        "name": "AbuseIPDB",
        "env_var": "ABUSEIPDB_API_KEY",
        "setting_attr": "abuseipdb_api_key",
        "description": "IP reputation database",
        "signup_url": "https://www.abuseipdb.com/",
    },
    {
        "id": "greynoise",
        "name": "GreyNoise",
        "env_var": "GREYNOISE_API_KEY",
        "setting_attr": "greynoise_api_key",
        "description": "Internet scanner and noise detection",
        "signup_url": "https://www.greynoise.io/",
    },
    {
        "id": "alienvault",
        "name": "AlienVault OTX",
        "env_var": "ALIENVAULT_OTX_KEY",
        "setting_attr": "alienvault_otx_key",
        "description": "Open threat intelligence platform",
        "signup_url": "https://otx.alienvault.com/",
    },
    {
        "id": "ipinfo",
        "name": "IPinfo",
        "env_var": "IPINFO_TOKEN",
        "setting_attr": "ipinfo_token",
        "description": "IP geolocation and ASN data",
        "signup_url": "https://ipinfo.io/",
    },
    {
        "id": "anthropic",
        "name": "Anthropic",
        "env_var": "ANTHROPIC_API_KEY",
        "setting_attr": "anthropic_api_key",
        "description": "Claude AI cloud provider",
        "signup_url": "https://console.anthropic.com/",
    },
    {
        "id": "openai",
        "name": "OpenAI",
        "env_var": "OPENAI_API_KEY",
        "setting_attr": "openai_api_key",
        "description": "ChatGPT / GPT-4o cloud provider",
        "signup_url": "https://platform.openai.com/",
    },
    {
        "id": "gemini",
        "name": "Google Gemini",
        "env_var": "GEMINI_API_KEY",
        "setting_attr": "gemini_api_key",
        "description": "Gemini AI cloud provider",
        "signup_url": "https://aistudio.google.com/",
    },
]


def _mask_key(key: str) -> str:
    """Mask an API key for display, showing only first 4 and last 4 chars."""
    if len(key) <= 8:
        return "*" * len(key)
    return key[:4] + "*" * (len(key) - 8) + key[-4:]


def _get_env_path() -> Path:
    """Return the path to the backend .env file."""
    return Path(__file__).resolve().parent.parent.parent / ".env"


# --- Schemas ---

class ApiKeyStatus(BaseModel):
    id: str
    name: str
    description: str
    signup_url: str
    is_set: bool
    masked_key: Optional[str] = None


class ApiKeysResponse(BaseModel):
    keys: List[ApiKeyStatus]


class ApiKeysUpdateRequest(BaseModel):
    keys: Dict[str, str] = Field(
        ...,
        description="Map of provider id to API key value. Empty string clears the key.",
    )


class ApiKeysUpdateResponse(BaseModel):
    updated: List[str]
    message: str


# --- Endpoints ---

@router.get("/api-keys", response_model=ApiKeysResponse)
async def get_api_keys():
    """Return the configuration status of all API keys (masked)."""
    result = []
    for p in PROVIDERS:
        value = getattr(config.settings, p["setting_attr"], "")
        is_set = bool(value)
        result.append(
            ApiKeyStatus(
                id=p["id"],
                name=p["name"],
                description=p["description"],
                signup_url=p["signup_url"],
                is_set=is_set,
                masked_key=_mask_key(value) if is_set else None,
            )
        )
    return ApiKeysResponse(keys=result)


@router.put("/api-keys", response_model=ApiKeysUpdateResponse)
async def update_api_keys(body: ApiKeysUpdateRequest):
    """Update API keys in .env and reload settings."""
    provider_map = {p["id"]: p for p in PROVIDERS}
    updated = []

    # Build the env var updates
    env_updates: Dict[str, str] = {}
    for provider_id, key_value in body.keys.items():
        provider = provider_map.get(provider_id)
        if not provider:
            continue
        env_updates[provider["env_var"]] = key_value
        updated.append(provider_id)

    if not env_updates:
        return ApiKeysUpdateResponse(updated=[], message="No valid providers specified")

    # Read, update, and write the .env file
    env_path = _get_env_path()
    _update_env_file(env_path, env_updates)

    # Also set in the current process environment so reload picks them up
    for env_var, value in env_updates.items():
        os.environ[env_var] = value

    # Reload settings singleton and re-create AI providers with new keys
    reload_settings()
    from ai.router import reset_ai_router
    reset_ai_router()

    logger.info("API keys updated for: %s", updated)
    return ApiKeysUpdateResponse(
        updated=updated,
        message=f"Updated {len(updated)} API key(s)",
    )


# --- Cloud AI Provider selection ---

CLOUD_PROVIDER_OPTIONS = [
    {"id": "anthropic", "name": "Anthropic Claude", "description": "Claude Sonnet / Opus"},
    {"id": "openai", "name": "OpenAI ChatGPT", "description": "GPT-4o / GPT-4 Turbo"},
    {"id": "gemini", "name": "Google Gemini", "description": "Gemini 3.1 Flash Lite / Pro"},
]


class CloudProviderResponse(BaseModel):
    active: str
    options: List[Dict]


class CloudProviderUpdateRequest(BaseModel):
    provider: str = Field(..., description="anthropic | openai | gemini")


@router.get("/cloud-provider", response_model=CloudProviderResponse)
async def get_cloud_provider():
    """Return the active cloud AI provider and available options."""
    return CloudProviderResponse(
        active=config.settings.ai_cloud_provider,
        options=CLOUD_PROVIDER_OPTIONS,
    )


@router.put("/cloud-provider")
async def set_cloud_provider(body: CloudProviderUpdateRequest):
    """Change the active cloud AI provider."""
    valid_ids = {o["id"] for o in CLOUD_PROVIDER_OPTIONS}
    if body.provider not in valid_ids:
        return {"error": f"Invalid provider. Choose from: {', '.join(valid_ids)}"}

    env_path = _get_env_path()
    _update_env_file(env_path, {"AI_CLOUD_PROVIDER": body.provider})
    os.environ["AI_CLOUD_PROVIDER"] = body.provider
    reload_settings()

    # Re-create AI router with new provider selection
    from ai.router import reset_ai_router
    reset_ai_router()

    logger.info("Cloud AI provider changed to: %s", body.provider)
    return {"active": body.provider, "message": f"Switched to {body.provider}"}


def _update_env_file(env_path: Path, updates: Dict[str, str]):
    """Update or append key=value pairs in the .env file."""
    lines = []
    if env_path.exists():
        lines = env_path.read_text(encoding="utf-8").splitlines(keepends=True)

    remaining = dict(updates)
    new_lines = []

    for line in lines:
        stripped = line.strip()
        # Match lines like KEY=value or KEY= (possibly with comments before)
        matched = False
        for env_var, new_value in list(remaining.items()):
            if stripped.startswith(f"{env_var}=") or stripped == env_var:
                new_lines.append(f"{env_var}={new_value}\n")
                remaining.pop(env_var)
                matched = True
                break
        if not matched:
            new_lines.append(line if line.endswith("\n") else line + "\n")

    # Append any keys that weren't found in existing file
    for env_var, new_value in remaining.items():
        new_lines.append(f"{env_var}={new_value}\n")

    env_path.write_text("".join(new_lines), encoding="utf-8")
