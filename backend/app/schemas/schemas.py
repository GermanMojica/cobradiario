from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class LoginRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    rol: str
    nombre: str
    user_id: int

class ClienteLoginRequest(BaseModel):
    cedula: str

# ─── Usuarios ─────────────────────────────────────────────────────────────────
class UsuarioCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    nombre_completo: str = Field(..., min_length=2)
    password: str = Field(..., min_length=6)
    rol: str = Field(..., pattern="^(admin|cobrador)$")
    notas_admin: Optional[str] = None

class UsuarioUpdate(BaseModel):
    nombre_completo: Optional[str] = None
    password: Optional[str] = None
    rol: Optional[str] = None
    activo: Optional[int] = None
    notas_admin: Optional[str] = None

class UsuarioResponse(BaseModel):
    id: int
    username: str
    nombre_completo: str
    rol: str
    activo: int
    notas_admin: Optional[str] = None
    creado_en: datetime
    class Config:
        from_attributes = True

# ─── Clientes ─────────────────────────────────────────────────────────────────
class PrestamoInline(BaseModel):
    """Préstamo inline al crear cliente"""
    monto_base: float = Field(..., gt=0)
    tasa_interes: float = Field(..., ge=0, le=200)
    cuotas_totales: int = Field(default=30, ge=1)
    notas: Optional[str] = None

class ClienteCreate(BaseModel):
    cedula: str = Field(..., min_length=5, max_length=20)
    nombre: str = Field(..., min_length=2)
    apellido: str = Field(..., min_length=2)
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    cobrador_id: Optional[int] = None
    notas_admin: Optional[str] = None
    notas_cobrador: Optional[str] = None
    primer_prestamo: Optional[PrestamoInline] = None   # ← crear préstamo al mismo tiempo

class ClienteUpdate(BaseModel):
    nombre: Optional[str] = None
    apellido: Optional[str] = None
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    cobrador_id: Optional[int] = None
    activo: Optional[int] = None
    notas_admin: Optional[str] = None
    notas_cobrador: Optional[str] = None

class ClienteResponse(BaseModel):
    id: int
    cedula: str
    nombre: str
    apellido: str
    telefono: Optional[str] = None
    direccion: Optional[str] = None
    cobrador_id: Optional[int] = None
    activo: int
    notas_admin: Optional[str] = None
    notas_cobrador: Optional[str] = None
    creado_en: datetime
    actualizado_en: Optional[datetime] = None
    class Config:
        from_attributes = True

class ClienteConCobrador(ClienteResponse):
    cobrador: Optional[UsuarioResponse] = None

# ─── Préstamos ────────────────────────────────────────────────────────────────
class PrestamoCreate(BaseModel):
    cliente_id: int
    monto_base: float = Field(..., gt=0)
    tasa_interes: float = Field(..., ge=0, le=200)
    cuotas_totales: int = Field(default=30, ge=1)
    notas: Optional[str] = None

class PrestamoResponse(BaseModel):
    id: int
    cliente_id: int
    monto_base: float
    tasa_interes: float
    ganancia: float
    saldo_total: float
    saldo_pendiente: float
    cuotas_totales: int
    monto_cuota: float
    estado: str
    fecha_inicio: datetime
    notas: Optional[str] = None
    class Config:
        from_attributes = True

class PagoResponse(BaseModel):
    id: int
    prestamo_id: int
    monto_abonado: float
    fecha_pago: datetime
    registrado_por_id: Optional[int] = None
    notas: Optional[str] = None
    class Config:
        from_attributes = True

class PrestamoDetalle(PrestamoResponse):
    cliente: Optional[ClienteResponse] = None
    pagos: List[PagoResponse] = []
    total_abonado: float = 0.0

# ─── Pagos ────────────────────────────────────────────────────────────────────
class PagoCreate(BaseModel):
    prestamo_id: int
    monto_abonado: float = Field(..., gt=0)
    notas: Optional[str] = None

# ─── Dashboard Admin ──────────────────────────────────────────────────────────
class DashboardStats(BaseModel):
    total_prestado: float
    ganancias_proyectadas: float
    capital_en_calle: float
    total_clientes: int
    total_cobradores: int
    prestamos_activos: int
    prestamos_completados: int
    cobros_hoy: float

# ─── Vista Cliente ────────────────────────────────────────────────────────────
class ClienteSaldoResponse(BaseModel):
    cedula: str
    nombre: str
    apellido: str
    prestamos: List[PrestamoDetalle] = []
    saldo_total_pendiente: float
    total_abonado: float

PrestamoDetalle.model_rebuild()
