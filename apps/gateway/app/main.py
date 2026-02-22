from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from fastapi import Response
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from shared.metrics import MetricsMiddleware
from shared.tracing import setup_tracing

import httpx
from shared.http import get_async_client
import os


app = FastAPI(title="Gateway")

app.add_middleware(MetricsMiddleware, service_name="gateway")  # change per service

setup_tracing(app, service_name="gateway")

ORDERS_URL = os.getenv("ORDERS_URL", "http://orders:8001")

class CreateOrderRequest(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)
    amount: float = Field(gt=0)

@app.post("/create-order")
async def create_order(req: CreateOrderRequest):
    async with get_async_client() as client:
        try:
            r = await client.post(f"{ORDERS_URL}/orders", json=req.model_dump())
            r.raise_for_status()
            return r.json()
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=e.response.text)
        except httpx.RequestError as e:
            raise HTTPException(status_code=503, detail=str(e))
        

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)