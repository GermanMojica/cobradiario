from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload
from datetime import datetime, date
from typing import List
import io

from app.database import get_db
from app.models.models import Usuario, Cliente, Prestamo, Pago, EstadoPrestamoEnum
from app.schemas.schemas import (
    UsuarioCreate, UsuarioUpdate, UsuarioResponse,
    ClienteCreate, ClienteUpdate, ClienteConCobrador,
    PrestamoCreate, PrestamoResponse, PrestamoDetalle,
    DashboardStats, PagoResponse
)
from app.core.security import get_password_hash, require_admin

router = APIRouter(prefix="/api/admin", tags=["Administración"])


# ─── Dashboard ────────────────────────────────────────────────────────────────
@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard(db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_admin)):
    stats = await db.execute(select(
        func.coalesce(func.sum(Prestamo.monto_base), 0),
        func.coalesce(func.sum(Prestamo.ganancia), 0),
        func.coalesce(func.sum(Prestamo.saldo_pendiente), 0),
        func.count(Prestamo.id).filter(Prestamo.estado == "activo"),
        func.count(Prestamo.id).filter(Prestamo.estado == "completado"),
    ))
    row = stats.one()
    total_clientes = (await db.execute(select(func.count(Cliente.id)).where(Cliente.activo == 1))).scalar()
    total_cobradores = (await db.execute(select(func.count(Usuario.id)).where(Usuario.rol == "cobrador", Usuario.activo == 1))).scalar()
    hoy = date.today()
    cobros_hoy = (await db.execute(select(func.coalesce(func.sum(Pago.monto_abonado), 0)).where(func.date(Pago.fecha_pago) == hoy))).scalar()
    return DashboardStats(
        total_prestado=float(row[0]),
        ganancias_proyectadas=float(row[1]),
        capital_en_calle=float(row[2]),
        total_clientes=total_clientes or 0,
        total_cobradores=total_cobradores or 0,
        prestamos_activos=row[3] or 0,
        prestamos_completados=row[4] or 0,
        cobros_hoy=float(cobros_hoy)
    )


# ─── Exportar Excel ───────────────────────────────────────────────────────────
@router.get("/exportar-reporte")
async def exportar_reporte(db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_admin)):
    """Genera un archivo Excel con el resumen completo de préstamos."""
    try:
        import pandas as pd
    except ImportError:
        raise HTTPException(status_code=500, detail="pandas no instalado. Ejecuta: pip install pandas openpyxl")

    result = await db.execute(
        select(Prestamo)
        .options(selectinload(Prestamo.cliente), selectinload(Prestamo.pagos))
        .order_by(Prestamo.fecha_inicio.desc())
    )
    prestamos = result.scalars().all()

    rows = []
    for p in prestamos:
        total_abonado = sum(pg.monto_abonado for pg in p.pagos)
        rows.append({
            "ID": p.id,
            "Cliente": f"{p.cliente.nombre} {p.cliente.apellido}" if p.cliente else "",
            "Cédula": p.cliente.cedula if p.cliente else "",
            "Capital (COP)": p.monto_base,
            "Tasa (%)": p.tasa_interes,
            "Ganancia (COP)": p.ganancia,
            "Total (COP)": p.saldo_total,
            "Saldo Pendiente (COP)": p.saldo_pendiente,
            "Total Abonado (COP)": total_abonado,
            "Cuotas": p.cuotas_totales,
            "Cuota Diaria (COP)": p.monto_cuota,
            "Estado": p.estado,
            "Fecha Inicio": p.fecha_inicio.strftime("%Y-%m-%d") if p.fecha_inicio else "",
        })

    df = pd.DataFrame(rows)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Préstamos", index=False)
        ws = writer.sheets["Préstamos"]
        for col in ws.columns:
            max_len = max((len(str(cell.value)) for cell in col if cell.value), default=10)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 40)
    output.seek(0)
    fecha = datetime.now().strftime("%Y%m%d_%H%M")
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=cobradiario_reporte_{fecha}.xlsx"}
    )


# ─── CRUD Usuarios ────────────────────────────────────────────────────────────
@router.get("/usuarios", response_model=List[UsuarioResponse])
async def listar_usuarios(db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_admin)):
    result = await db.execute(select(Usuario).order_by(Usuario.creado_en.desc()))
    return result.scalars().all()


@router.post("/usuarios", response_model=UsuarioResponse, status_code=201)
async def crear_usuario(data: UsuarioCreate, db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_admin)):
    existing = await db.execute(select(Usuario).where(Usuario.username == data.username))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="El username ya existe")
    user = Usuario(
        username=data.username, nombre_completo=data.nombre_completo,
        password_hash=get_password_hash(data.password), rol=data.rol,
        notas_admin=data.notas_admin
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


@router.get("/usuarios/{user_id}", response_model=UsuarioResponse)
async def obtener_usuario(user_id: int, db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_admin)):
    result = await db.execute(select(Usuario).where(Usuario.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return user


@router.put("/usuarios/{user_id}", response_model=UsuarioResponse)
async def actualizar_usuario(user_id: int, data: UsuarioUpdate, db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_admin)):
    result = await db.execute(select(Usuario).where(Usuario.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    update_data = data.model_dump(exclude_unset=True)
    if "password" in update_data:
        user.password_hash = get_password_hash(update_data.pop("password"))
    for field, value in update_data.items():
        setattr(user, field, value)
    await db.flush()
    await db.refresh(user)
    return user


@router.delete("/usuarios/{user_id}")
async def eliminar_usuario(user_id: int, db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_admin)):
    result = await db.execute(select(Usuario).where(Usuario.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    if user.rol == "admin":
        raise HTTPException(status_code=403, detail="No se puede eliminar un usuario con rol Admin")
    if user.id == current_user.id:
        raise HTTPException(status_code=403, detail="No puedes eliminar tu propio usuario")
    user.activo = 0
    return {"mensaje": "Usuario desactivado correctamente"}


# ─── CRUD Clientes ────────────────────────────────────────────────────────────
@router.get("/clientes", response_model=List[ClienteConCobrador])
async def listar_clientes(db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_admin)):
    result = await db.execute(
        select(Cliente).options(selectinload(Cliente.cobrador)).where(Cliente.activo == 1).order_by(Cliente.nombre)
    )
    return result.scalars().all()


@router.get("/clientes/{cliente_id}", response_model=ClienteConCobrador)
async def obtener_cliente(cliente_id: int, db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_admin)):
    result = await db.execute(
        select(Cliente).options(selectinload(Cliente.cobrador)).where(Cliente.id == cliente_id)
    )
    cliente = result.scalar_one_or_none()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return cliente


@router.post("/clientes", response_model=ClienteConCobrador, status_code=201)
async def crear_cliente(data: ClienteCreate, db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_admin)):
    existing = await db.execute(select(Cliente).where(Cliente.cedula == data.cedula))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Ya existe un cliente con esa cédula")

    primer_prestamo_data = data.primer_prestamo
    cliente_data = data.model_dump(exclude={"primer_prestamo"})
    cliente = Cliente(**cliente_data)
    db.add(cliente)
    await db.flush()

    # Crear primer préstamo si se proporcionó
    if primer_prestamo_data:
        ganancia = round(primer_prestamo_data.monto_base * primer_prestamo_data.tasa_interes / 100, 2)
        saldo_total = round(primer_prestamo_data.monto_base + ganancia, 2)
        monto_cuota = round(saldo_total / primer_prestamo_data.cuotas_totales, 2)
        prestamo = Prestamo(
            cliente_id=cliente.id,
            monto_base=primer_prestamo_data.monto_base,
            tasa_interes=primer_prestamo_data.tasa_interes,
            ganancia=ganancia, saldo_total=saldo_total,
            saldo_pendiente=saldo_total, cuotas_totales=primer_prestamo_data.cuotas_totales,
            monto_cuota=monto_cuota, notas=primer_prestamo_data.notas
        )
        db.add(prestamo)

    await db.flush()
    result = await db.execute(
        select(Cliente).options(selectinload(Cliente.cobrador)).where(Cliente.id == cliente.id)
    )
    return result.scalar_one()


@router.put("/clientes/{cliente_id}", response_model=ClienteConCobrador)
async def actualizar_cliente(cliente_id: int, data: ClienteUpdate, db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_admin)):
    result = await db.execute(select(Cliente).options(selectinload(Cliente.cobrador)).where(Cliente.id == cliente_id))
    cliente = result.scalar_one_or_none()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(cliente, field, value)
    await db.flush()
    await db.refresh(cliente)
    return cliente


@router.delete("/clientes/{cliente_id}")
async def eliminar_cliente(cliente_id: int, db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_admin)):
    result = await db.execute(select(Cliente).where(Cliente.id == cliente_id))
    cliente = result.scalar_one_or_none()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    cliente.activo = 0
    return {"mensaje": "Cliente desactivado correctamente"}


# ─── CRUD Préstamos ───────────────────────────────────────────────────────────
@router.get("/prestamos", response_model=List[PrestamoDetalle])
async def listar_prestamos(db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_admin)):
    result = await db.execute(
        select(Prestamo).options(selectinload(Prestamo.pagos), selectinload(Prestamo.cliente)).order_by(Prestamo.fecha_inicio.desc())
    )
    prestamos = result.scalars().all()
    return [
        PrestamoDetalle(
            **{c: getattr(p, c) for c in ['id','cliente_id','monto_base','tasa_interes','ganancia','saldo_total','saldo_pendiente','cuotas_totales','monto_cuota','estado','fecha_inicio','notas']},
            cliente=p.cliente, pagos=p.pagos, total_abonado=sum(pg.monto_abonado for pg in p.pagos)
        ) for p in prestamos
    ]


@router.post("/prestamos", response_model=PrestamoResponse, status_code=201)
async def crear_prestamo(data: PrestamoCreate, db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_admin)):
    cliente = await db.get(Cliente, data.cliente_id)
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    ganancia = round(data.monto_base * data.tasa_interes / 100, 2)
    saldo_total = round(data.monto_base + ganancia, 2)
    monto_cuota = round(saldo_total / data.cuotas_totales, 2)
    prestamo = Prestamo(
        cliente_id=data.cliente_id, monto_base=data.monto_base, tasa_interes=data.tasa_interes,
        ganancia=ganancia, saldo_total=saldo_total, saldo_pendiente=saldo_total,
        cuotas_totales=data.cuotas_totales, monto_cuota=monto_cuota, notas=data.notas
    )
    db.add(prestamo)
    await db.flush()
    await db.refresh(prestamo)
    return prestamo


@router.post("/asignar-cobrador")
async def asignar_cobrador(cliente_id: int, cobrador_id: int, db: AsyncSession = Depends(get_db), current_user: Usuario = Depends(require_admin)):
    cliente = await db.get(Cliente, cliente_id)
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    cobrador = await db.get(Usuario, cobrador_id)
    if not cobrador or cobrador.rol != "cobrador":
        raise HTTPException(status_code=404, detail="Cobrador no encontrado")
    cliente.cobrador_id = cobrador_id
    return {"mensaje": f"Cliente {cliente.nombre} asignado al cobrador {cobrador.nombre_completo}"}
