from __future__ import annotations
import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import AsyncGenerator
import httpx
from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from .config import settings
from .database import engine, Base, get_db
from .models import Pedido, EstadoPedido
from .schemas import PedidoCreate, PedidoUpdate, PedidoResponse
from .rabbitmq import publish_event
from .consumer import start_consumer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    logger.info("🚀 Iniciando Pedidos Service...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("✅ Tablas PostgreSQL listas.")
    task = asyncio.create_task(start_consumer())
    yield
    task.cancel()
    await engine.dispose()

app = FastAPI(title="Pedidos Service", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

async def _verificar_cliente(cliente_id: int) -> dict:
    try:
        async with httpx.AsyncClient(timeout=5.0) as http:
            resp = await http.get(f"{settings.clientes_service_url}/clientes/{cliente_id}")
            if resp.status_code == 404:
                raise HTTPException(status_code=404, detail=f"Cliente {cliente_id} no encontrado")
            resp.raise_for_status()
            return resp.json()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="Clientes Service no disponible")

@app.get("/health")
async def health():
    return {"status": "ok", "service": "pedidos", "db": "postgresql"}

@app.post("/pedidos/", response_model=PedidoResponse, status_code=status.HTTP_201_CREATED)
async def crear_pedido(payload: PedidoCreate, db=Depends(get_db)):
    await _verificar_cliente(payload.cliente_id)
    pedido = Pedido(**payload.model_dump())
    db.add(pedido)
    await db.commit()
    await db.refresh(pedido)
    await publish_event("pedidos.creado", {"tipo": "pedido_creado", "pedido_id": pedido.id, "cliente_id": pedido.cliente_id, "total": float(pedido.total)})
    return pedido

@app.get("/pedidos/", response_model=list[PedidoResponse])
async def listar_pedidos(
    cliente_id: int | None = Query(None),
    estado: EstadoPedido | None = Query(None),
    db=Depends(get_db)
):
    stmt = select(Pedido)
    if cliente_id is not None:
        stmt = stmt.where(Pedido.cliente_id == cliente_id)
    if estado is not None:
        stmt = stmt.where(Pedido.estado == estado)
    result = await db.execute(stmt)
    return result.scalars().all()

@app.get("/pedidos/{pedido_id}", response_model=PedidoResponse)
async def obtener_pedido(pedido_id: int, db=Depends(get_db)):
    result = await db.execute(select(Pedido).where(Pedido.id == pedido_id))
    pedido = result.scalar_one_or_none()
    if not pedido:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return pedido

@app.patch("/pedidos/{pedido_id}/estado", response_model=PedidoResponse)
async def actualizar_estado(pedido_id: int, payload: PedidoUpdate, db=Depends(get_db)):
    result = await db.execute(select(Pedido).where(Pedido.id == pedido_id))
    pedido = result.scalar_one_or_none()
    if not pedido:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    pedido.estado = payload.estado
    await db.commit()
    await db.refresh(pedido)
    routing = "pedidos.cancelado" if payload.estado == EstadoPedido.CANCELADO else "pedidos.actualizado"
    await publish_event(routing, {"tipo": f"pedido_{payload.estado}", "pedido_id": pedido_id, "cliente_id": pedido.cliente_id})
    return pedido

@app.delete("/pedidos/{pedido_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_pedido(pedido_id: int, db=Depends(get_db)):
    result = await db.execute(select(Pedido).where(Pedido.id == pedido_id))
    pedido = result.scalar_one_or_none()
    if not pedido:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    await db.delete(pedido)
    await db.commit()
