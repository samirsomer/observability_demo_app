from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from fastapi import Response
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from shared.metrics import MetricsMiddleware
from shared.tracing import setup_tracing

from sqlalchemy import select, update
from .db import engine, SessionLocal, Base
from .models import Order
import os


import httpx
from shared.http import get_async_client

app = FastAPI(title="Orders Service")

app.add_middleware(MetricsMiddleware, service_name="orders")  # change per service

setup_tracing(app, service_name="orders", engine=engine.sync_engine)

INVENTORY_URL = os.getenv("INVENTORY_URL", "http://inventory:8003")
PAYMENTS_URL = os.getenv("PAYMENTS_URL", "http://payments:8002")

class CreateOrderRequest(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)
    amount: float = Field(gt=0)

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.get("/orders/{order_id}")
async def get_order(order_id: int):
    async with SessionLocal() as session:
        res = await session.execute(select(Order).where(Order.id == order_id))
        o = res.scalar_one_or_none()
        if not o:
            raise HTTPException(status_code=404, detail="Order not found")
        return {
            "order_id": o.id,
            "product_id": o.product_id,
            "quantity": o.quantity,
            "amount": o.amount,
            "status": o.status,
            "failure_reason": o.failure_reason,
        }

@app.post("/orders")
async def create_order(req: CreateOrderRequest):
    # 1) Create order as PENDING
    async with SessionLocal() as session:
        o = Order(product_id=req.product_id, quantity=req.quantity, amount=req.amount, status="PENDING")
        session.add(o)
        await session.commit()
        await session.refresh(o)
        order_id = o.id

    async with get_async_client() as client:
        # 2) Reserve inventory
        try:
            inv_resp = await client.post(
                f"{INVENTORY_URL}/reserve",
                json={"product_id": req.product_id, "quantity": req.quantity},
            )
            inv_resp.raise_for_status()
        except httpx.HTTPStatusError as e:
            reason = f"Inventory error: {e.response.status_code} {e.response.text}"
            await _fail_order(order_id, reason)
            raise HTTPException(status_code=409, detail=reason)
        except httpx.RequestError as e:
            reason = f"Inventory request failed: {str(e)}"
            await _fail_order(order_id, reason)
            raise HTTPException(status_code=503, detail=reason)

        # 3) Charge payment
        try:
            pay_resp = await client.post(
                f"{PAYMENTS_URL}/charge",
                json={"order_id": str(order_id), "amount": req.amount},
            )
            pay_resp.raise_for_status()
        except httpx.HTTPStatusError as e:
            reason = f"Payment error: {e.response.status_code} {e.response.text}"
            await _fail_order(order_id, reason)
            # compensation later (no release inventory yet)
            raise HTTPException(status_code=402, detail=reason)
        except httpx.RequestError as e:
            reason = f"Payment request failed: {str(e)}"
            await _fail_order(order_id, reason)
            raise HTTPException(status_code=503, detail=reason)

    # 4) Mark paid
    await _set_status(order_id, "PAID", None)

    return {"order_id": order_id, "status": "PAID"}

async def _fail_order(order_id: int, reason: str):
    await _set_status(order_id, "FAILED", reason)

async def _set_status(order_id: int, status: str, reason: str | None):
    async with SessionLocal() as session:
        await session.execute(
            update(Order)
            .where(Order.id == order_id)
            .values(status=status, failure_reason=reason)
        )
        await session.commit()


@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)