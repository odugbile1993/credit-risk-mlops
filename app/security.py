"""
API key authentication.

Keys are read from the CREDIT_API_KEYS environment variable as
comma-separated ``client_name:key`` pairs, for example:

    CREDIT_API_KEYS="acme_bank:sk_live_abc123,demo:sk_test_xyz789"

If no keys are configured the API runs in open development mode
and every caller is treated as the client "anonymous". Set
CREDIT_API_REQUIRE_KEY=1 to refuse requests when no keys are set.
"""

import hashlib
import hmac
import os

from fastapi import Header, HTTPException

from src.logger import logger

API_KEY_HEADER = "X-API-Key"
ANONYMOUS_CLIENT = "anonymous"


def _hash(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def load_api_keys() -> dict[str, str]:
    """
    Read configured keys.

    Returns
    -------
    dict[str, str]
        Mapping of key hash to client name. Raw keys are
        never kept in memory after loading.
    """

    raw = os.getenv("CREDIT_API_KEYS", "")

    keys = {}

    for pair in raw.split(","):
        pair = pair.strip()

        if not pair:
            continue

        if ":" not in pair:
            logger.warning(
                "Ignoring malformed CREDIT_API_KEYS entry "
                "(expected client_name:key)"
            )
            continue

        client, key = pair.split(":", 1)
        client, key = client.strip(), key.strip()

        if client and key:
            keys[_hash(key)] = client

    return keys


def key_required() -> bool:
    """Whether requests must be refused when no keys are set."""

    return os.getenv("CREDIT_API_REQUIRE_KEY", "0") == "1"


def authenticate(api_key: str | None) -> str:
    """
    Resolve an API key to a client name.

    Raises
    ------
    HTTPException
        401 if the key is missing or not recognised.
        503 if keys are required but none are configured.
    """

    keys = load_api_keys()

    if not keys:
        if key_required():
            raise HTTPException(
                status_code=503,
                detail="API keys are not configured on this server",
            )
        return ANONYMOUS_CLIENT

    if not api_key:
        raise HTTPException(
            status_code=401,
            detail=f"Missing API key. Send it in the {API_KEY_HEADER} header",
        )

    supplied = _hash(api_key)

    for stored, client in keys.items():
        if hmac.compare_digest(supplied, stored):
            return client

    raise HTTPException(status_code=401, detail="Invalid API key")


def require_api_key(
    x_api_key: str | None = Header(default=None),
) -> str:
    """FastAPI dependency: returns the calling client's name."""

    return authenticate(x_api_key)
