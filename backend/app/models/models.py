from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Enum, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class RolEnum(str, enum.Enum):
    admin = "admin"
    cobrador = "cobrador"


class EstadoPrestamoEnum(str, enum.Enum):
    activo = "activo"
    completado = "completado"
    vencido = "vencido"


class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    nombre_completo = Column(String(100), nullable=False)
    password_hash = Column(String(255), nullable=False)
    rol = Column(Enum(RolEnum), nullable=False, default=RolEnum.cobrador)
    activo = Column(Integer, default=1)
    notas_admin = Column(Text, nullable=True)
    creado_en = Column(DateTime(timezone=True), server_default=func.now())
    actualizado_en = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    clientes = relationship("Cliente", back_populates="cobrador")


class Cliente(Base):
    __tablename__ = "clientes"
    id = Column(Integer, primary_key=True, index=True)
    cedula = Column(String(20), unique=True, nullable=False, index=True)
    nombre = Column(String(100), nullable=False)
    apellido = Column(String(100), nullable=False)
    telefono = Column(String(20), nullable=True)
    direccion = Column(Text, nullable=True)
    cobrador_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    activo = Column(Integer, default=1)
    notas_admin = Column(Text, nullable=True)
    notas_cobrador = Column(Text, nullable=True)
    creado_en = Column(DateTime(timezone=True), server_default=func.now())
    actualizado_en = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    cobrador = relationship("Usuario", back_populates="clientes")
    prestamos = relationship("Prestamo", back_populates="cliente", cascade="all, delete-orphan")


class Prestamo(Base):
    __tablename__ = "prestamos"
    id = Column(Integer, primary_key=True, index=True)
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=False)
    monto_base = Column(Float, nullable=False)
    tasa_interes = Column(Float, nullable=False)
    ganancia = Column(Float, nullable=False)
    saldo_total = Column(Float, nullable=False)
    saldo_pendiente = Column(Float, nullable=False)
    cuotas_totales = Column(Integer, nullable=False, default=30)
    monto_cuota = Column(Float, nullable=False)
    estado = Column(Enum(EstadoPrestamoEnum), default=EstadoPrestamoEnum.activo)
    fecha_inicio = Column(DateTime(timezone=True), server_default=func.now())
    fecha_vencimiento = Column(DateTime(timezone=True), nullable=True)
    notas = Column(Text, nullable=True)
    creado_en = Column(DateTime(timezone=True), server_default=func.now())
    actualizado_en = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    cliente = relationship("Cliente", back_populates="prestamos")
    pagos = relationship("Pago", back_populates="prestamo", cascade="all, delete-orphan")


class Pago(Base):
    __tablename__ = "pagos"
    id = Column(Integer, primary_key=True, index=True)
    prestamo_id = Column(Integer, ForeignKey("prestamos.id"), nullable=False)
    monto_abonado = Column(Float, nullable=False)
    fecha_pago = Column(DateTime(timezone=True), server_default=func.now())
    registrado_por_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    notas = Column(Text, nullable=True)
    prestamo = relationship("Prestamo", back_populates="pagos")
    registrado_por = relationship("Usuario")
