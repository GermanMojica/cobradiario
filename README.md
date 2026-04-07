# CobraDiario v2 💰

Sistema de gestión de préstamos y cobros diarios para Colombia (COP).  
**FastAPI** (Backend) · **Astro SSR** (Frontend) · **Modo Claro/Oscuro** · **Exportar Excel**

---

## 🚀 Inicio rápido en macOS

```bash
chmod +x setup.sh && ./setup.sh
./start-all.sh
```

| | URL |
|--|--|
| 🌐 App | http://localhost:4321 |
| 📡 API | http://localhost:8000 |
| 📚 Docs | http://localhost:8000/docs |

**Admin por defecto:** `admin` / `admin123`

---

## ✨ Novedades v2

| Mejora | Detalle |
|--------|---------|
| 💱 Pesos COP | `Intl.NumberFormat('es-CO')` en toda la app |
| 🌙 Modo Dual | Selector Claro/Oscuro persistente en localStorage |
| 🔲 KPIs Responsivos | Grid con `clamp()` + `text-overflow: ellipsis` |
| 🗂 Sidebar | Navegación persistente con rol y nombre del usuario |
| 📝 Notas | `notas_admin` + `notas_cobrador` en clientes; `notas_admin` en cobradores |
| ➕ Cliente + Préstamo | Al crear cliente, opción de generar su primer préstamo en el mismo formulario |
| 👁 Detalles | Vista detallada de cliente con todos sus préstamos |
| ✏️ Editar/Eliminar | CRUD completo con confirmación; soft-delete seguro |
| 🔒 Seguridad Admin | Botón Eliminar bloqueado para usuarios con rol `admin` |
| 📊 Exportar Excel | Endpoint `/api/admin/exportar-reporte` con pandas + botón en dashboard |

---

## 🗄️ Esquema actualizado

```sql
clientes:   ... notas_admin TEXT, notas_cobrador TEXT, actualizado_en DATETIME
usuarios:   ... notas_admin TEXT, actualizado_en DATETIME
prestamos:  ... actualizado_en DATETIME  (sin cambios de campos)
pagos:      sin cambios
```

---

## 📡 Endpoints nuevos

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/api/admin/exportar-reporte` | Descarga Excel con pandas |
| GET | `/api/admin/clientes/{id}` | Detalle de cliente |
| DELETE | `/api/admin/clientes/{id}` | Soft-delete cliente |
| GET | `/api/admin/usuarios/{id}` | Detalle de usuario |
| PUT | `/api/admin/usuarios/{id}` | Actualizar usuario |
| DELETE | `/api/admin/usuarios/{id}` | Soft-delete (bloqueado en admins) |
| PUT | `/api/cobrador/clientes/{id}/notas` | Cobrador actualiza sus notas |

---

## 🔑 Flujo Completo

1. **Admin** crea cobrador → crea cliente (con primer préstamo inline) → asigna cobrador
2. **Cobrador** hace login → ve cartera → registra abonos → actualiza notas del cliente  
3. **Cliente** ingresa cédula → ve saldos en COP con barra de progreso y historial
