import logging
import uuid

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.models import Order, OrderState
from app.phonepe_client import PhonePeClient, PhonePeError
from app.store import OrderStore

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("app")

app = FastAPI(
    title="PhonePe Checkout Integration",
    description="Learning project: PhonePe Standard Checkout (sandbox/mock)",
    version="0.1.0",
)

client = PhonePeClient()
store = OrderStore()


class CreateOrderRequest(BaseModel):
    amount_paise: int = Field(gt=0)  # PhonePe amounts are in paise
    note: str | None = None


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/orders", status_code=201)
def create_order(body: CreateOrderRequest):
    # 1. Save our own record first, with the amount we expect to be paid.
    merchant_order_id = f"ORD_{uuid.uuid4().hex[:16]}"
    order = Order(merchant_order_id=merchant_order_id, amount_paise=body.amount_paise)
    store.add(order)

    # 2. Ask PhonePe to create the payment.
    try:
        result = client.create_payment(merchant_order_id, body.amount_paise, body.note)
    except PhonePeError as exc:
        order.state = OrderState.CREATION_FAILED
        log.error("order %s creation failed: %s", merchant_order_id, exc)
        raise HTTPException(status_code=502, detail="payment provider error") from exc

    # 3. Record what PhonePe returned and hand the checkout link back.
    order.state = OrderState.PENDING
    order.phonepe_order_id = result.get("orderId")
    order.redirect_url = result.get("redirectUrl")
    return {
        "merchant_order_id": order.merchant_order_id,
        "state": order.state,
        "checkout_url": order.redirect_url,
    }


@app.get("/orders/{merchant_order_id}")
def get_order(merchant_order_id: str):
    order = store.get(merchant_order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="order not found")
    return {
        "merchant_order_id": order.merchant_order_id,
        "amount_paise": order.amount_paise,
        "state": order.state,
        "checkout_url": order.redirect_url,
    }