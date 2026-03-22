from datetime import datetime
from typing import Any
from pydantic import BaseModel, EmailStr, ConfigDict

class ClienteCreate(BaseModel):
    nombre: str
    email: EmailStr
    telefono: str | None = None
    direccion: str | None = None

class ClienteUpdate(BaseModel):
    nombre: str | None = None
    email: EmailStr | None = None
    telefono: str | None = None
    direccion: str | None = None

class ClienteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str
    email: str
    telefono: str | None
    direccion: str | None
    activo: bool
    creado_en: datetime
    actualizado_en: datetime

class ClienteConPedidos(ClienteResponse):
    pedidos: list[dict[str, Any]] = []
