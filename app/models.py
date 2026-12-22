"""Our own view of an order. These states are OUR model, not PhonePe's status values."""
from dataclasses import dataclass
from enum import Enum


class OrderState(str, Enum):
    CREATED = "CREATED"                  # saved locally, PhonePe not called yet
    PENDING = "PENDING"                  # PhonePe accepted it, waiting for payment
    CREATION_FAILED = "CREATION_FAILED"  # PhonePe call failed; no payment page exists


@dataclass
class Order:
    merchant_order_id: str
    amount_paise: int
    state: OrderState = OrderState.CREATED
    phonepe_order_id: str | None = None
    redirect_url: str | None = None