from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, model_validator
from .models import EstadoPedido

class PedidoCreate(BaseModel):
    cliente_id: int
    descripcion: str
    cantidad: int = 1
    precio_unitario: Decimal
    notas: str | None = None
    total: Decimal = Decimal("0")

    @model_validator(mode="after")
    def calcular_total(self) -> "PedidoCreate":
        object.__setattr__(self, "total", self.cantidad * self.precio_unitario)
        return self

class PedidoUpdate(BaseModel):
    estado: EstadoPedido

class PedidoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    cliente_id: int
    descripcion: str
    cantidad: int
    precio_unitario: Decimal
    total: Decimal
    estado: EstadoPedido
    notas: str | None
    creado_en: datetime
    actualizado_en: datetime
