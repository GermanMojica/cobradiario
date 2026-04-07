from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.database import init_db
from app.core.config import settings
from app.routers import auth, admin, cobrador
from app.core.security import get_password_hash


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Crear tablas y datos iniciales al arrancar
    await init_db()
    await create_initial_data()
    yield


async def create_initial_data():
    """Crea el usuario admin por defecto si no existe."""
    from app.database import AsyncSessionLocal
    from app.models.models import Usuario
    from sqlalchemy import select

    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Usuario).where(Usuario.username == "admin"))
        if not result.scalar_one_or_none():
            admin_user = Usuario(
                username="admin",
                nombre_completo="Administrador",
                password_hash=get_password_hash("admin123"),
                rol="admin"
            )
            db.add(admin_user)
            await db.commit()
            print("✅ Usuario admin creado → usuario: admin | contraseña: admin123")
            print("⚠️  Cambia la contraseña en producción!")


app = FastAPI(
    title="CobraDiario API",
    description="Sistema de gestión de préstamos y cobros diarios",
    version="1.0.0",
    lifespan=lifespan
)

# ─── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(cobrador.router)


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "app": "CobraDiario API v1.0"}
