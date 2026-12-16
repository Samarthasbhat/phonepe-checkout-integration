"""
SIMULATION of PhonePe's sandbox, NOT PhonePe
Response shapes follow PhonePe's public docs; behaviour is simplified.
Run: python -m uvicorn mock_phonepe.server:app --port 9000
"""

import logging
import time
from urllib.parse import parse_qs

from fastapi import FastAPI, Request, Header, HTTPException
from pydantic import BaseModel, Field

log = logging.getLogger("mock_phonepe")
app = FastAPI(title="MOCK PhonePe (simulation)")

MOCK_TOKEN = "mock-access-token"
ORDERS: dict[str, dict] = {}

@app.post("/v1/oauth/token")
async def oauth_token(request: Request):
    # Real PhonePe expects form-encoded data, so the mock enforces that too
    if "application/x-www-form-urlencoded" not in request.headers.get("content-type", ""):
        raise HTTPException(status_code=400, detail="token request must be form-urlencoded")
    form = {k: v[0] for k, v in parse_qs((await request.body()).decode()).items()}
    required = ["client_id", "client_version" , "client_secret", "grant_type"]
    missing = [f for f in required if f not in form]
    if missing or form["grant_type"] != "client_credentials":
        raise HTTPException(status_code=400, detail=f"missing or invalid fields: {missing}")
    return {
        "access_token": MOCK_TOKEN, 
        "token_type": "0-Bearer", 
        "expires_in": int(time.time()) +3600
    }

class MerchantUrls(BaseModel):
    redirect_url: str

class PaymentFlow(BaseModel):
    type: str 
    message: str | None = None
    merchant_urls: MerchantUrls

class PayRequest(BaseModel):
    merchantOrderId: str
    amount: int = Field(gt=0)
    expireAfter: int = 1200
    paymentFlow: PaymentFlow


@app.post("/checkout/v2/pay")
def pay(body: PayRequest, authorization: str = Header(default="")):
    if authorization != f"O-Bearer {MOCK_TOKEN}":
        raise HTTPException(401, "invalid or missing token")
    if body.paymentFlow.type != "PG_CHECKOUT":
        raise HTTPException(400, "paymentFlow.type must be PG_CHECKOUT")
    if body.merchantOrderId in ORDERS:
        raise HTTPException(409, "merchantOrderId already used")
    order = {
        "orderId": f"MOCK_OM_{len(ORDERS) + 1:06d}",
        "state": "PENDING",
        "expireAt": int(time.time() * 1000) + body.expireAfter * 1000,
        "amount": body.amount,
        "redirectUrl": f"http://localhost:9000/mock-checkout/{body.merchantOrderId}",
    }
    ORDERS[body.merchantOrderId] = order
    log.info("MOCK order created: %s", body.merchantOrderId)
    return {k: order[k] for k in ("orderId", "state", "expireAt", "redirectUrl")}
    