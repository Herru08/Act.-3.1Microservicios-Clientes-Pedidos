from __future__ import annotations
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import AsyncGenerator
import httpx
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from .config import settings
from .database import engine, Base, get_db
from .models import Cliente
from .schemas import ClienteCreate, ClienteUpdate, ClienteResponse, ClienteConPedidos
from .rabbitmq import publish_event

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    logger.info("🚀 Iniciando Clientes Service...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("✅ Tablas MySQL listas.")
    yield
    await engine.dispose()

app = FastAPI(title="Clientes Service", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.get("/health")
async def health():
    return {"status": "ok", "service": "clientes", "db": "mysql"}

@app.post("/clientes/", response_model=ClienteResponse, status_code=status.HTTP_201_CREATED)
async def crear_cliente(payload: ClienteCreate, db: AsyncSession = Depends(get_db)):
    cliente = Cliente(**payload.model_dump())
    db.add(cliente)
    await db.commit()
    await db.refresh(cliente)
    await publish_event("clientes.creado", {"tipo": "cliente_creado", "cliente_id": cliente.id, "nombre": cliente.nombre, "email": cliente.email})
    return cliente

@app.get("/clientes/", response_model=list[ClienteResponse])
async def listar_clientes(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Cliente).where(Cliente.activo == True))
    return result.scalars().all()

@app.get("/clientes/{cliente_id}", response_model=ClienteResponse)
async def obtener_cliente(cliente_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Cliente).where(Cliente.id == cliente_id))
    cliente = result.scalar_one_or_none()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return cliente

@app.get("/clientes/{cliente_id}/pedidos", response_model=ClienteConPedidos)
async def cliente_con_pedidos(cliente_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Cliente).where(Cliente.id == cliente_id))
    cliente = result.scalar_one_or_none()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    pedidos = []
    try:
        async with httpx.AsyncClient(timeout=5.0) as http:
            resp = await http.get(f"{settings.pedidos_service_url}/pedidos/", params={"cliente_id": cliente_id})
            resp.raise_for_status()
            pedidos = resp.json()
    except httpx.HTTPError as exc:
        logger.warning(f"⚠️ No se pudo consultar Pedidos Service: {exc}")
    return ClienteConPedidos(**ClienteResponse.model_validate(cliente).model_dump(), pedidos=pedidos)

@app.put("/clientes/{cliente_id}", response_model=ClienteResponse)
async def actualizar_cliente(cliente_id: int, payload: ClienteUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Cliente).where(Cliente.id == cliente_id))
    cliente = result.scalar_one_or_none()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    for campo, valor in payload.model_dump(exclude_unset=True).items():
        setattr(cliente, campo, valor)
    await db.commit()
    await db.refresh(cliente)
    await publish_event("clientes.actualizado", {"tipo": "cliente_actualizado", "cliente_id": cliente_id})
    return cliente

@app.delete("/clientes/{cliente_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_cliente(cliente_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Cliente).where(Cliente.id == cliente_id))
    cliente = result.scalar_one_or_none()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    cliente.activo = False
    await db.commit()
    await publish_event("clientes.eliminado", {"tipo": "cliente_eliminado", "cliente_id": cliente_id})
