"""In-memory order store. Data is lost on restart; fine for learning, replaced by a DB later."""
from app.models import Order


class OrderStore:
    def __init__(self):
        self._orders: dict[str, Order] = {}

    def add(self, order: Order) -> None:
        self._orders[order.merchant_order_id] = order

    def get(self, merchant_order_id: str) -> Order | None:
        return self._orders.get(merchant_order_id)