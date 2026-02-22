from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from .db import engine, SessionLocal, Base
from .models import Product

from fastapi import Response
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from shared.metrics import MetricsMiddleware
from shared.tracing import setup_tracing

app = FastAPI(title="Inventory Service")

app.add_middleware(MetricsMiddleware, service_name="inventory")  # change per service

setup_tracing(app, service_name="inventory", engine=engine.sync_engine)

class SeedItem(BaseModel):
    name: str
    stock: int = Field(ge=0)

class ReserveRequest(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.post("/seed", summary="Create a product")
async def seed_product(item: SeedItem):
    async with SessionLocal() as session:
        p = Product(name=item.name, stock=item.stock)
        session.add(p)
        await session.commit()
        await session.refresh(p)
        return {"product_id": p.id, "name": p.name, "stock": p.stock}

@app.get("/products/{product_id}")
async def get_product(product_id: int):
    async with SessionLocal() as session:
        res = await session.execute(select(Product).where(Product.id == product_id))
        p = res.scalar_one_or_none()
        if not p:
            raise HTTPException(status_code=404, detail="Product not found")
        return {"product_id": p.id, "name": p.name, "stock": p.stock}

@app.post("/reserve", summary="Reserve stock (decrement)")
async def reserve(req: ReserveRequest):
    async with SessionLocal() as session:
        res = await session.execute(select(Product).where(Product.id == req.product_id))
        p = res.scalar_one_or_none()
        if not p:
            raise HTTPException(status_code=404, detail="Product not found")
        if p.stock < req.quantity:
            raise HTTPException(status_code=409, detail="Insufficient stock")

        # Decrement stock
        new_stock = p.stock - req.quantity
        await session.execute(
            update(Product)
            .where(Product.id == req.product_id)
            .values(stock=new_stock)
        )
        await session.commit()
        return {"product_id": req.product_id, "reserved": req.quantity, "remaining": new_stock}
    

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)