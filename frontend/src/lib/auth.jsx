import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "./api";

const AuthCtx = createContext(null);

export function AuthProvider({ children }) {
  const [state, setState] = useState({ loading: true, user: null, studio: null });
  const [lost, setLost] = useState(false);  // LIVE2: network error / timeout / 5xx — the user stays signed in

  const refresh = useCallback(async () => {
    try {
      const { data } = await api.get("/auth/session");  // REL3: 200 + user null when signed out
      setState({ loading: false, user: data.user, studio: data.studio });
      setLost(false);
    } catch (e) {
      if (e?.response?.status === 401) setState({ loading: false, user: null, studio: null });  // only a real 401 signs out
      else { setLost(true); setState((s) => ({ ...s, loading: s.user ? false : s.loading })); }
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  useEffect(() => {
    const id = api.interceptors.response.use((r) => { setLost(false); return r; }, (e) => {
      const url = e?.config?.url || "";
      const st = e?.response?.status;
      if (st === 401 && !url.includes("/auth/")) setState({ loading: false, user: null, studio: null });
      else if (!st || st >= 500) setLost(true);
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

  return <AuthCtx.Provider value={{ ...state, lost, login, logout, refresh }}>{children}{lost && <ConnectionLost onRetry={refresh} />}</AuthCtx.Provider>;
}

export const useAuth = () => useContext(AuthCtx);

function ConnectionLost({ onRetry }) {
  return <div role="status" className="fixed inset-x-0 bottom-4 z-[200] mx-auto flex w-fit items-center gap-3 rounded-full bg-ink px-4 py-2 text-sm text-white shadow-lg" data-testid="connection-lost">
    Connection lost
    <button type="button" onClick={onRetry} className="rounded-full bg-white/15 px-3 py-1 font-semibold hover:bg-white/25" data-testid="connection-lost-retry">Retry</button>
  </div>;
}
