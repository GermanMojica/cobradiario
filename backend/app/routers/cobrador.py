from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from datetime import date
from typing import List

from app.database import get_db
from app.models.models import Usuario, Cliente, Prestamo, Pago, EstadoPrestamoEnum
from app.schemas.schemas import ClienteConCobrador, PrestamoDetalle, PagoCreate, PagoResponse, ClienteUpdate
from app.core.security import require_cobrador_or_admin

router = APIRouter(prefix="/api/cobrador", tags=["Cobrador"])


@router.get("/mis-clientes", response_model=List[ClienteConCobrador])
async def mis_clientes(db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_cobrador_or_admin)):
    if current_user.rol == "admin":
        result = await db.execute(select(Cliente).options(selectinload(Cliente.cobrador)).where(Cliente.activo == 1))
    else:
        result = await db.execute(
            select(Cliente).options(selectinload(Cliente.cobrador))
            .where(Cliente.cobrador_id == current_user.id, Cliente.activo == 1)
        )
    return result.scalars().all()


@router.get("/clientes/{cliente_id}/prestamos", response_model=List[PrestamoDetalle])
async def prestamos_cliente(cliente_id: int, db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_cobrador_or_admin)):
    cliente = await db.get(Cliente, cliente_id)
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    if current_user.rol == "cobrador" and cliente.cobrador_id != current_user.id:
        raise HTTPException(status_code=403, detail="Este cliente no está en tu cartera")
    result = await db.execute(
        select(Prestamo).options(selectinload(Prestamo.pagos), selectinload(Prestamo.cliente))
        .where(Prestamo.cliente_id == cliente_id, Prestamo.estado == EstadoPrestamoEnum.activo)
    )
    prestamos = result.scalars().all()
    return [
        PrestamoDetalle(
            **{c: getattr(p, c) for c in ['id','cliente_id','monto_base','tasa_interes','ganancia','saldo_total','saldo_pendiente','cuotas_totales','monto_cuota','estado','fecha_inicio','notas']},
            cliente=p.cliente, pagos=p.pagos, total_abonado=sum(pg.monto_abonado for pg in p.pagos)
        ) for p in prestamos
    ]


@router.put("/clientes/{cliente_id}/notas")
async def actualizar_notas_cobrador(
    cliente_id: int, notas: str,
    db: AsyncSession = Depends(get_db),
    current_user: Usuario = Depends(require_cobrador_or_admin)
):
    """Permite al cobrador actualizar sus notas sobre el cliente."""
    cliente = await db.get(Cliente, cliente_id)
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    if current_user.rol == "cobrador" and cliente.cobrador_id != current_user.id:
        raise HTTPException(status_code=403, detail="No tienes acceso a este cliente")
    cliente.notas_cobrador = notas
    return {"mensaje": "Notas actualizadas"}


@router.post("/pagos", response_model=PagoResponse, status_code=201)
async def registrar_pago(data: PagoCreate, db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_cobrador_or_admin)):
    result = await db.execute(select(Prestamo).options(selectinload(Prestamo.cliente)).where(Prestamo.id == data.prestamo_id))
    prestamo = result.scalar_one_or_none()
    if not prestamo:
        raise HTTPException(status_code=404, detail="Préstamo no encontrado")
    if current_user.rol == "cobrador" and prestamo.cliente.cobrador_id != current_user.id:
        raise HTTPException(status_code=403, detail="No tienes acceso a este préstamo")
    if prestamo.estado != EstadoPrestamoEnum.activo:
        raise HTTPException(status_code=400, detail="Este préstamo ya no está activo")
    if data.monto_abonado > prestamo.saldo_pendiente:
        raise HTTPException(status_code=400, detail=f"El abono supera el saldo pendiente ({prestamo.saldo_pendiente})")
    pago = Pago(prestamo_id=data.prestamo_id, monto_abonado=data.monto_abonado, registrado_por_id=current_user.id, notas=data.notas)
    db.add(pago)
    prestamo.saldo_pendiente = round(prestamo.saldo_pendiente - data.monto_abonado, 2)
    if prestamo.saldo_pendiente <= 0:
        prestamo.estado = EstadoPrestamoEnum.completado
    await db.flush()
    await db.refresh(pago)
    return pago


@router.get("/cobros-hoy")
async def cobros_hoy(db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_cobrador_or_admin)):
    hoy = date.today()
    query = select(func.count(Pago.id).label("cantidad"), func.coalesce(func.sum(Pago.monto_abonado), 0).label("total")).where(func.date(Pago.fecha_pago) == hoy)
    if current_user.rol == "cobrador":
        query = query.where(Pago.registrado_por_id == current_user.id)
    result = await db.execute(query)
    row = result.one()
    return {"fecha": hoy.isoformat(), "cantidad_cobros": row.cantidad, "total_cobrado": float(row.total)}
