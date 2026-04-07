// src/lib/store.ts
import { atom, computed } from 'nanostores';

export interface AuthState {
  token: string | null;
  rol: 'admin' | 'cobrador' | null;
  nombre: string | null;
  user_id: number | null;
}

// Estado inicial - se hidrата desde localStorage en el cliente
export const authStore = atom<AuthState>({
  token: null,
  rol: null,
  nombre: null,
  user_id: null,
});

export const isAuthenticated = computed(authStore, (state) => !!state.token);
export const isAdmin = computed(authStore, (state) => state.rol === 'admin');
export const isCobrador = computed(authStore, (state) => state.rol === 'cobrador');

export function setAuth(data: AuthState) {
  authStore.set(data);
  if (typeof window !== 'undefined') {
    localStorage.setItem('cobradiario_auth', JSON.stringify(data));
  }
}

export function clearAuth() {
  authStore.set({ token: null, rol: null, nombre: null, user_id: null });
  if (typeof window !== 'undefined') {
    localStorage.removeItem('cobradiario_auth');
  }
}

export function loadAuthFromStorage() {
  if (typeof window !== 'undefined') {
    const saved = localStorage.getItem('cobradiario_auth');
    if (saved) {
      try {
        authStore.set(JSON.parse(saved));
      } catch {
        localStorage.removeItem('cobradiario_auth');
      }
    }
  }
}
