// Mirrors frontend/src/lib/auth.jsx: /auth/me on start, /auth/login, /auth/logout.
import { createContext, useCallback, useContext, useEffect, useState, type PropsWithChildren } from "react";

import { api, ApiError, loadToken, saveToken, setUnauthorizedHandler } from "@/src/api";
import { storage } from "@/src/utils/storage";

const USER_KEY = "vv_user";

export type User = { id: string; name: string; email: string; role: string; role_label?: string; sales_manager?: boolean };
type State = { loading: boolean; user: User | null; studio: { name: string } | null };
type Ctx = State & { login: (email: string, password: string) => Promise<User>; logout: () => Promise<void> };

const AuthCtx = createContext<Ctx | null>(null);

export function AuthProvider({ children }: PropsWithChildren) {
  const [state, setState] = useState<State>({ loading: true, user: null, studio: null });
  const signedOut = useCallback(() => {
    saveToken(null);
    storage.removeItem(USER_KEY);
    setState({ loading: false, user: null, studio: null });
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(signedOut);
    (async () => {
      if (!(await loadToken())) return setState({ loading: false, user: null, studio: null });
      try {
        const d = await api("/auth/me");
        setState({ loading: false, user: d.user, studio: d.studio });
        storage.setItem(USER_KEY, JSON.stringify({ user: d.user, studio: d.studio }));
      } catch (e) {
        // offline at start: keep the saved session, show the sign-in only when the server says it ended
        if (e instanceof ApiError && e.offline) {
          const cached = await storage.getItem(USER_KEY, null);
          const c = cached ? JSON.parse(String(cached)) : null;
          setState({ loading: false, user: c?.user || null, studio: c?.studio || null });
        } else signedOut();
      }
    })();
    return () => { setUnauthorizedHandler(null); };
  }, [signedOut]);

  const login = async (email: string, password: string) => {
    const d = await api("/auth/login", { method: "POST", body: { email: email.trim(), password } });
    await saveToken(d.token);
    storage.setItem(USER_KEY, JSON.stringify({ user: d.user, studio: d.studio }));
    setState({ loading: false, user: d.user, studio: d.studio });
    return d.user as User;
  };

  const logout = async () => {
    try {
      await api("/auth/logout", { method: "POST" });
    } catch {
      /* session may already be gone */
    }
    signedOut();
  };

  return <AuthCtx.Provider value={{ ...state, login, logout }}>{children}</AuthCtx.Provider>;
}

export const useAuth = () => useContext(AuthCtx) as Ctx;

// Same role rules as the web (pages/p5/Families.jsx FamilyProfile, fm1/MediaHub.jsx)
export const canMoney = (role?: string) => ["Owner", "Consultant"].includes(role || "");
export const canQuote = (role?: string) => ["Owner", "Consultant", "Estimator"].includes(role || "");
export const canLibrary = (role?: string) => ["Owner", "Designer"].includes(role || "");
// REQ-1523: studio pictures (/meetings/*, /spec/*) are readable only by the backend's `front` roles (families.py roles_only).
// Estimator, Publisher and the finance roles get 403 there, so the app hides Site photos for them.
export const SITE_READ_ROLES = ["Owner", "Consultant", "Front desk", "Designer"];
export const SITE_EDIT_ROLES = ["Owner", "Designer"];
export const canReadSites = (role?: string) => SITE_READ_ROLES.includes(role || "");
export const canEditSites = (role?: string) => SITE_EDIT_ROLES.includes(role || "");
