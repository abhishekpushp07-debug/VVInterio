import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "./api";

const AuthCtx = createContext(null);

export function AuthProvider({ children }) {
  const [state, setState] = useState({ loading: true, user: null, studio: null });

  const refresh = useCallback(async () => {
    try {
      const { data } = await api.get("/auth/me");
      setState({ loading: false, user: data.user, studio: data.studio });
    } catch {
      setState({ loading: false, user: null, studio: null });
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  useEffect(() => {
    const id = api.interceptors.response.use((r) => r, (e) => {
      const url = e?.config?.url || "";
      if (e?.response?.status === 401 && !url.includes("/auth/")) setState({ loading: false, user: null, studio: null });
      return Promise.reject(e);
    });
    return () => api.interceptors.response.eject(id);
  }, []);

  const login = async (email, password) => {
    const { data } = await api.post("/auth/login", { email, password });
    setState({ loading: false, user: data.user, studio: data.studio });
    return data.user;
  };

  const logout = async () => {
    try { await api.post("/auth/logout"); } catch { /* session may already be gone */ }
    setState({ loading: false, user: null, studio: null });
  };

  return <AuthCtx.Provider value={{ ...state, login, logout, refresh }}>{children}</AuthCtx.Provider>;
}

export const useAuth = () => useContext(AuthCtx);
