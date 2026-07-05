/** Store d'authentification / profil (zustand). */

import { create } from 'zustand';
import { getToken } from '../api/client';
import { getMe, login, logout, register } from '../api/endpoints';
import type { Me } from '../types';

interface AuthState {
  me: Me | null;
  loading: boolean;
  bootstrap: () => Promise<void>;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (email: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
  refreshMe: () => Promise<void>;
}

export const useAuth = create<AuthState>((set) => ({
  me: null,
  loading: true,

  bootstrap: async () => {
    try {
      const token = await getToken();
      if (token) set({ me: await getMe() });
    } catch {
      // token expiré / backend injoignable : on repart déconnecté
    } finally {
      set({ loading: false });
    }
  },

  signIn: async (email, password) => {
    await login(email, password);
    set({ me: await getMe() });
  },

  signUp: async (email, password) => {
    await register(email, password);
    set({ me: await getMe() });
  },

  signOut: async () => {
    await logout();
    set({ me: null });
  },

  refreshMe: async () => {
    set({ me: await getMe() });
  },
}));
