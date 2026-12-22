"""Thin wrapper around PhonePe's APIs. Routes call this; they never call PhonePe directly."""
import logging
import time

import requests

from app.config import Settings, get_settings

log = logging.getLogger("phonepe")

TOKEN_REFRESH_MARGIN_S = 60   # refresh a little before the token really expires
FALLBACK_TOKEN_TTL_S = 300    # used only if the response has no expiry field
REQUEST_TIMEOUT_S = 10


class PhonePeError(Exception):
    """Raised when PhonePe returns an error or cannot be reached."""


class PhonePeClient:
    def __init__(self, settings: Settings | None = None):
        self.s = settings or get_settings()
        self._token: str | None = None
        self._token_expires_at: float = 0.0

    def get_token(self) -> str:
        """Return a cached token, fetching a new one if missing or about to expire."""
        if self._token and time.time() < self._token_expires_at - TOKEN_REFRESH_MARGIN_S:
            return self._token

        url = f"{self.s.auth_base_url}/v1/oauth/token"
        # Form-encoded, NOT JSON (per PhonePe docs).
        form = {
            "client_id": self.s.client_id,
            "client_version": self.s.client_version,
            "client_secret": self.s.client_secret,
            "grant_type": "client_credentials",
        }
        try:
            resp = requests.post(url, data=form, timeout=REQUEST_TIMEOUT_S)
        except requests.RequestException as exc:
            log.error("token request failed: %s", exc)
            raise PhonePeError("could not reach PhonePe auth endpoint") from exc

        if resp.status_code != 200:
            # Log status and body, never the secret.
            log.error("token request rejected: status=%s body=%s", resp.status_code, resp.text[:300])
            raise PhonePeError(f"token request failed with status {resp.status_code}")

        data = resp.json()
        self._token = data["access_token"]
        # VERIFY the exact expiry field name against your real Postman response.
        expiry = data.get("expires_at") or data.get("session_expires_at")
        self._token_expires_at = float(expiry) if expiry else time.time() + FALLBACK_TOKEN_TTL_S
        log.info("token fetched (ends with ...%s)", self._token[-4:])
        return self._token

    def _post_json(self, path: str, payload: dict) -> dict:
        """POST JSON with the O-Bearer token. On a 401, refresh the token and retry once."""
        url = f"{self.s.pg_base_url}{path}"
        for attempt in (1, 2):
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"O-Bearer {self.get_token()}",
            }
            try:
                resp = requests.post(url, json=payload, headers=headers, timeout=REQUEST_TIMEOUT_S)
            except requests.RequestException as exc:
                log.error("POST %s failed: %s", path, exc)
                raise PhonePeError(f"could not reach PhonePe ({path})") from exc

            if resp.status_code == 401 and attempt == 1:
                log.warning("401 from %s, refreshing token and retrying once", path)
                self._token = None  # force a fresh token on the retry
                continue
            if resp.status_code != 200:
                log.error("POST %s rejected: status=%s body=%s", path, resp.status_code, resp.text[:300])
                raise PhonePeError(f"{path} failed with status {resp.status_code}")
            return resp.json()
        raise PhonePeError(f"{path} failed after token refresh")

    def create_payment(self, merchant_order_id: str, amount_paise: int, message: str | None = None) -> dict:
        """Create a payment. Returns PhonePe's response (orderId, state, expireAt, redirectUrl)."""
        payload = {
            "merchantOrderId": merchant_order_id,
            "amount": amount_paise,
            "expireAfter": 1200,
            "paymentFlow": {
                "type": "PG_CHECKOUT",
                "message": message or "Payment",
                "merchantUrls": {"redirectUrl": self.s.merchant_redirect_url},
            },
        }
        data = self._post_json("/checkout/v2/pay", payload)
        log.info("payment created: merchant_order_id=%s state=%s", merchant_order_id, data.get("state"))
        return data