const API_URL = import.meta.env.API_URL || 'http://localhost:8000';

// ─── COP Formatter ──────────────────────────────────────────────────────────
export const copFormatter = new Intl.NumberFormat('es-CO', {
  style: 'currency',
  currency: 'COP',
  minimumFractionDigits: 0,
  maximumFractionDigits: 0,
});

export function formatCOP(amount: number): string {
  return copFormatter.format(amount);
}

export function formatDate(dateStr: string): string {
  return new Date(dateStr).toLocaleString('es-CO', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit'
  });
}

export function formatDateShort(dateStr: string): string {
  return new Date(dateStr).toLocaleDateString('es-CO', {
    day: '2-digit', month: '2-digit', year: 'numeric'
  });
}

// ─── Types ───────────────────────────────────────────────────────────────────
export interface LoginResponse {
  access_token: string;
  token_type: string;
  rol: 'admin' | 'cobrador';
  nombre: string;
  user_id: number;
}

export interface Pago {
  id: number;
  prestamo_id: number;
  monto_abonado: number;
  fecha_pago: string;
  registrado_por_id?: number;
  notas?: string;
}

export interface Prestamo {
  id: number;
  cliente_id: number;
  monto_base: number;
  tasa_interes: number;
  ganancia: number;
  saldo_total: number;
  saldo_pendiente: number;
  cuotas_totales: number;
  monto_cuota: number;
  estado: string;
  fecha_inicio: string;
  notas?: string;
  pagos?: Pago[];
  total_abonado?: number;
}

export interface Usuario {
  id: number;
  username: string;
  nombre_completo: string;
  rol: string;
  activo: number;
  notas_admin?: string;
  creado_en: string;
}

export interface Cliente {
  id: number;
  cedula: string;
  nombre: string;
  apellido: string;
  telefono?: string;
  direccion?: string;
  cobrador_id?: number;
  activo: number;
  notas_admin?: string;
  notas_cobrador?: string;
  creado_en: string;
  cobrador?: Usuario;
  prestamos?: Prestamo[];
}

export interface ClienteSaldo {
  cedula: string;
  nombre: string;
  apellido: string;
  prestamos: Prestamo[];
  saldo_total_pendiente: number;
  total_abonado: number;
}

export interface DashboardStats {
  total_prestado: number;
  ganancias_proyectadas: number;
  capital_en_calle: number;
  total_clientes: number;
  total_cobradores: number;
  prestamos_activos: number;
  prestamos_completados: number;
  cobros_hoy: number;
}

// ─── Core fetch ───────────────────────────────────────────────────────────────
async function apiFetch<T>(
  endpoint: string,
  options: RequestInit = {},
  token?: string
): Promise<{ data: T | null; error: string | null }> {
  const headers: HeadersInit = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
  try {
    const res = await fetch(`${API_URL}${endpoint}`, {
      ...options,
      headers: { ...headers, ...options.headers },
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Error desconocido' }));
      return { data: null, error: err.detail || `Error ${res.status}` };
    }
    const data: T = await res.json();
    return { data, error: null };
  } catch {
    return { data: null, error: 'No se pudo conectar con el servidor' };
  }
}

// ─── Auth ─────────────────────────────────────────────────────────────────────
export const authApi = {
  login: (username: string, password: string) =>
    apiFetch<LoginResponse>('/api/auth/login', { method: 'POST', body: JSON.stringify({ username, password }) }),
  consultaCliente: (cedula: string) =>
    apiFetch<ClienteSaldo>('/api/auth/cliente', { method: 'POST', body: JSON.stringify({ cedula }) }),
};

// ─── Admin ─────────────────────────────────────────────────────────────────
export const adminApi = {
  getDashboard:   (token: string) => apiFetch<DashboardStats>('/api/admin/dashboard', {}, token),
  getClientes:    (token: string) => apiFetch<Cliente[]>('/api/admin/clientes', {}, token),
  getCliente:     (token: string, id: number) => apiFetch<Cliente>(`/api/admin/clientes/${id}`, {}, token),
  crearCliente:   (token: string, data: object) => apiFetch<Cliente>('/api/admin/clientes', { method: 'POST', body: JSON.stringify(data) }, token),
  actualizarCliente: (token: string, id: number, data: object) => apiFetch<Cliente>(`/api/admin/clientes/${id}`, { method: 'PUT', body: JSON.stringify(data) }, token),
  eliminarCliente:(token: string, id: number) => apiFetch<{mensaje:string}>(`/api/admin/clientes/${id}`, { method: 'DELETE' }, token),
  getUsuarios:    (token: string) => apiFetch<Usuario[]>('/api/admin/usuarios', {}, token),
  getUsuario:     (token: string, id: number) => apiFetch<Usuario>(`/api/admin/usuarios/${id}`, {}, token),
  crearUsuario:   (token: string, data: object) => apiFetch<Usuario>('/api/admin/usuarios', { method: 'POST', body: JSON.stringify(data) }, token),
  actualizarUsuario: (token: string, id: number, data: object) => apiFetch<Usuario>(`/api/admin/usuarios/${id}`, { method: 'PUT', body: JSON.stringify(data) }, token),
  eliminarUsuario:(token: string, id: number) => apiFetch<{mensaje:string}>(`/api/admin/usuarios/${id}`, { method: 'DELETE' }, token),
  getPrestamos:   (token: string) => apiFetch<Prestamo[]>('/api/admin/prestamos', {}, token),
  crearPrestamo:  (token: string, data: object) => apiFetch<Prestamo>('/api/admin/prestamos', { method: 'POST', body: JSON.stringify(data) }, token),
  exportarReporte:(token: string) => `${API_URL}/api/admin/exportar-reporte`,
  asignarCobrador:(token: string, cid: number, uid: number) =>
    apiFetch<{mensaje:string}>(`/api/admin/asignar-cobrador?cliente_id=${cid}&cobrador_id=${uid}`, { method: 'POST' }, token),
};

// ─── Cobrador ──────────────────────────────────────────────────────────────
export const cobradorApi = {
  getMisClientes:      (token: string) => apiFetch<Cliente[]>('/api/cobrador/mis-clientes', {}, token),
  getPrestamosCliente: (token: string, id: number) => apiFetch<Prestamo[]>(`/api/cobrador/clientes/${id}/prestamos`, {}, token),
  registrarPago:       (token: string, data: object) => apiFetch<Pago>('/api/cobrador/pagos', { method: 'POST', body: JSON.stringify(data) }, token),
  getCobrosHoy:        (token: string) => apiFetch<{fecha:string;cantidad_cobros:number;total_cobrado:number}>('/api/cobrador/cobros-hoy', {}, token),
  actualizarNotas:     (token: string, id: number, notas: string) =>
    apiFetch<{mensaje:string}>(`/api/cobrador/clientes/${id}/notas?notas=${encodeURIComponent(notas)}`, { method: 'PUT' }, token),
};

// ─── Helpers ────────────────────────────────────────────────────────────────
export function calcPrestamo(monto: number, tasa: number, cuotas: number) {
  const ganancia   = Math.round(monto * tasa / 100);
  const total      = monto + ganancia;
  const cuotaDia   = Math.round(total / cuotas);
  return { ganancia, total, cuotaDia };
}
