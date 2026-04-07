from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.models import Usuario, Cliente, Prestamo, Pago
from app.schemas.schemas import (
    LoginRequest, TokenResponse, ClienteLoginRequest, ClienteSaldoResponse,
    PrestamoDetalle, PagoResponse
)
from app.core.security import verify_password, create_access_token
from sqlalchemy.orm import selectinload

router = APIRouter(prefix="/api/auth", tags=["Autenticación"])


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Login para Admin y Cobrador con usuario/contraseña."""
    result = await db.execute(
        select(Usuario).where(Usuario.username == data.username, Usuario.activo == 1)
    )
    user = result.scalar_one_or_none()

    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos"
        )

    token = create_access_token(data={"sub": user.username, "rol": user.rol})
    return TokenResponse(
        access_token=token,
        rol=user.rol,
        nombre=user.nombre_completo,
        user_id=user.id
    )


@router.post("/cliente", response_model=ClienteSaldoResponse)
async def consulta_cliente(data: ClienteLoginRequest, db: AsyncSession = Depends(get_db)):
    """Acceso de cliente con solo su Cédula de Identidad."""
    result = await db.execute(
        select(Cliente)
        .options(
            selectinload(Cliente.prestamos)
            .selectinload(Prestamo.pagos)
        )
        .where(Cliente.cedula == data.cedula, Cliente.activo == 1)
    )
    cliente = result.scalar_one_or_none()

    if not cliente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró ningún cliente con esa cédula"
        )

    prestamos_detalle = []
    saldo_total_pendiente = 0.0
    total_abonado_global = 0.0

    for p in cliente.prestamos:
        total_abonado = sum(pago.monto_abonado for pago in p.pagos)
        pagos_resp = [PagoResponse.model_validate(pago) for pago in p.pagos]

        detalle = PrestamoDetalle(
            id=p.id,
            cliente_id=p.cliente_id,
            monto_base=p.monto_base,
            tasa_interes=p.tasa_interes,
            ganancia=p.ganancia,
            saldo_total=p.saldo_total,
            saldo_pendiente=p.saldo_pendiente,
            cuotas_totales=p.cuotas_totales,
            monto_cuota=p.monto_cuota,
            estado=p.estado,
            fecha_inicio=p.fecha_inicio,
            notas=p.notas,
            pagos=pagos_resp,
            total_abonado=total_abonado
        )
        prestamos_detalle.append(detalle)
        saldo_total_pendiente += p.saldo_pendiente
        total_abonado_global += total_abonado

    return ClienteSaldoResponse(
        cedula=cliente.cedula,
        nombre=cliente.nombre,
        apellido=cliente.apellido,
        prestamos=prestamos_detalle,
        saldo_total_pendiente=saldo_total_pendiente,
        total_abonado=total_abonado_global
    )
