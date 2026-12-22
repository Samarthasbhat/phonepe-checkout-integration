""" Loads settings from environment variables and .env file """

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Settings:
    auth_base_url: str
    pg_base_url: str
    client_id: str
    client_secret: str
    client_version: str
    merchant_redirect_url: str

def get_settings() -> Settings:

    return Settings(
        auth_base_url=os.getenv("PHONEPE_AUTH_BASE_URL", "http://localhost:9000"),
        pg_base_url=os.getenv("PHONEPE_PG_BASE_URL", "http://localhost:9000"),
        client_id=os.getenv("PHONEPE_CLIENT_ID", "mock-client-id"),
        client_secret=os.getenv("PHONEPE_CLIENT_SECRET", "mock-client-secret"),
        client_version=os.getenv("PHONEPE_CLIENT_VERSION", "1"),
        merchant_redirect_url=os.getenv(
            "MERCHANT_REDIRECT_URL", "http://localhost:8000/payment-complete"
        ),
    )