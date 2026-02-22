import asyncio
import random
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from .db import engine, SessionLocal, Base
from .models import Payment

from fastapi import Response
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from shared.metrics import MetricsMiddleware
from shared.tracing import setup_tracing

app = FastAPI(title="Payments Service")

app.add_middleware(MetricsMiddleware, service_name="payments")  # change per service


setup_tracing(app, service_name="payments", engine=engine.sync_engine)

FAIL_RATE = 0.10  # 10% failures
MIN_DELAY = 0.5
MAX_DELAY = 2.0

class ChargeRequest(BaseModel):
    order_id: str
    amount: float = Field(gt=0)

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.post("/charge")
async def charge(req: ChargeRequest):
    await asyncio.sleep(random.uniform(MIN_DELAY, MAX_DELAY))

    should_fail = random.random() < FAIL_RATE
    status = "FAILED" if should_fail else "SUCCEEDED"

    async with SessionLocal() as session:
        p = Payment(order_id=req.order_id, amount=req.amount, status=status)
        session.add(p)
        await session.commit()
        await session.refresh(p)

    if should_fail:
        raise HTTPException(status_code=402, detail="Payment failed")

    return {"payment_id": p.id, "order_id": req.order_id, "status": status}


@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)