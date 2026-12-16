from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(
    title = "Payflow API",
    description ="UPI Payment Simulator",
    version="1.0.0"
)

class CreateOrderRequest(BaseModel):
    amount_paise: int = Field(gt=0)
    note: str | None = None

@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }