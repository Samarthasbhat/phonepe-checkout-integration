"""This wrapper around the PhonePe API to make it easier to use."""

import logging
import time

import requests

from app.config import Settings, get_settings

log = logging.getLogger("phonepe")

TOKEN_REFRESH_MARGIN_S = 60 # REFRESH TOKEN 1 MINUTE BEFORE EXPIRY
FALLBACK_TOKEN_TTL_S = 300 # used only if the response has no expiry
REQUEST_TIMEOUT_S = 10 # timeout for requests to PhonePe API

class PhonePeError(Exception):
    """Base class for PhonePe API errors."""

class PhonePeClient:
    def __init__(self, settings: Settings | None = None):
        self.s = settings or get_settings()
        self._token: str | None = None
        self._token_expires_at: float = 0.0

    def get_token(self)-> str:
        """Return a cached token, fetching a new one if missing or about to expire."""
        if self._token and time.time() < self._token_expires_at - TOKEN_REFRESH_MARGIN_S:
            return self._token

        url = f"{self.s.auth_base_url}/v1/oauth/token"
        # Form-encoded, NOT JSON (per PhonePe docs)
        form = {
            "client_id": self.s.client_id,
            "client_version": self.s.client_version,
            "client_secret": self.s.client_secret,
            "grant_type": "client_credentials",
        }
        try:
            resp = requests.post(url, data = form, timeout = REQUEST_TIMEOUT_S)
        except requests.RequestException as e:
            log.error("Error fetching token from PhonePe: %s", e)
            raise PhonePeError("Failed to fetch token") from e

        if resp.status_code != 200:
            log.error("Error fetching token from PhonePe: %s", resp.text)
            raise PhonePeError(f"Failed to fetch token: {resp.status_code} {resp.text}")

        data = resp.json()
        self._token = data.get("access_token")
        # VERIFY the exact expiry field name against your real Postman response.
        expiry = data.get("expires_at") or data.get("session_expires_at") 
        self._token_expires_at = float(expiry) if expiry else time.time() + FALLBACK_TOKEN_TTL_S
        log.info("token fetched")
        return self._token