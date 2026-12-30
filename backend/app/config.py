"""Security configuration loaded from environment variables.

Secrets must never fall back to hard-coded defaults.  ``SECRET_KEY`` is
required for the application to start; the admin key is optional so that a
deployment without it can still serve normal users, but all admin endpoints
stay disabled until a strong ``ADMIN_KEY`` is configured.
"""

import os

MIN_SECRET_KEY_LENGTH = 32
MIN_ADMIN_KEY_LENGTH = 24
DEFAULT_ADMIN_TOKEN_EXPIRE_MINUTES = 120

_KNOWN_INSECURE_SECRETS = {
    "cet4-vocab-secret-key-change-in-production",
    "change-me",
    "changeme",
    "secret",
    "secret-key",
    "your-secret-key",
}
_KNOWN_INSECURE_ADMIN_KEYS = {
    "admin-secret-change-me",
    "change-me",
    "changeme",
    "admin",
    "admin-key",
}
_INSECURE_PREFIXES = (
    "change-me",
    "changeme",
    "your-secret",
    "replace-me",
    "replace-with",
    "admin-secret",
)


class InsecureConfigurationError(RuntimeError):
    """Raised when a required security setting is missing or insecure."""


def _read_env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def _looks_like_placeholder(value: str, known: set[str]) -> bool:
    lowered = value.lower()
    return lowered in known or lowered.startswith(_INSECURE_PREFIXES)


def get_secret_key() -> str:
    """Return a strong JWT signing key or fail fast with a clear message."""
    value = _read_env("SECRET_KEY")
    if not value:
        raise InsecureConfigurationError(
            "SECRET_KEY is not set. Generate a random value (for example "
            "`python -c \"import secrets; print(secrets.token_hex(32))\"`) "
            "and configure it as an environment variable."
        )
    if _looks_like_placeholder(value, _KNOWN_INSECURE_SECRETS) or len(value) < MIN_SECRET_KEY_LENGTH:
        raise InsecureConfigurationError(
            "SECRET_KEY is insecure. It must be a random value of at least "
            f"{MIN_SECRET_KEY_LENGTH} characters and must not be a known default."
        )
    return value


def get_admin_key() -> str | None:
    """Return the configured admin bootstrap key, or None when unsafe/absent.

    The admin key is exchanged for a short-lived admin JWT at
    ``POST /api/admin/session``; it is never accepted directly on admin routes.
    """
    value = _read_env("ADMIN_KEY")
    if not value:
        return None
    if _looks_like_placeholder(value, _KNOWN_INSECURE_ADMIN_KEYS) or len(value) < MIN_ADMIN_KEY_LENGTH:
        return None
    return value


def get_admin_token_expire_minutes() -> int:
    """Lifetime of an admin session token in minutes (clamped to 5 min..24 h)."""
    raw = _read_env("ADMIN_TOKEN_EXPIRE_MINUTES")
    try:
        minutes = int(raw) if raw else DEFAULT_ADMIN_TOKEN_EXPIRE_MINUTES
    except ValueError:
        minutes = DEFAULT_ADMIN_TOKEN_EXPIRE_MINUTES
    return max(5, min(minutes, 24 * 60))
