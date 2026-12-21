// Mirrors frontend/src/lib/auth.jsx: /auth/me on start, /auth/login, /auth/logout.
import { createContext, useCallback, useContext, useEffect, useRef, useState, type PropsWithChildren } from "react";
import { Pressable, Text, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, ApiError, loadToken, saveToken, setLostHandler, setUnauthorizedHandler } from "@/src/api";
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

  const [lost, setLost] = useState(false);
  const cachedUser = async () => { const c = await storage.getItem(USER_KEY, null); return c ? JSON.parse(String(c)) : null; };
  const refresh = useCallback(async () => {
    try {
      const d = await api("/auth/me");
      setState({ loading: false, user: d.user, studio: d.studio });
      storage.setItem(USER_KEY, JSON.stringify({ user: d.user, studio: d.studio }));
    } catch (e) {
      // only a real 401 signs out (handled by the 401 handler); offline / 5xx keeps the saved session and shows the pill
      if (e instanceof ApiError && e.status === 401) signedOut();
      else { const c = await cachedUser(); setState((x) => (x.user ? { ...x, loading: false } : { loading: false, user: c?.user || null, studio: c?.studio || null })); setLost(true); }
    }
  }, [signedOut]);
  useEffect(() => {
    setUnauthorizedHandler(signedOut);
    setLostHandler(setLost);
    (async () => {
      if (!(await loadToken())) return setState({ loading: false, user: null, studio: null });
      refresh();
    })();
    return () => { setUnauthorizedHandler(null); setLostHandler(null); };
  }, [signedOut, refresh]);

  const inflight = useRef<Promise<User> | null>(null);
  const login = (email: string, password: string) => {  // LIVE2: double-tap safe — a second tap joins the first sign-in
    if (!inflight.current) inflight.current = doLogin(email, password).finally(() => { inflight.current = null; });
    return inflight.current;
  };
  const doLogin = async (email: string, password: string) => {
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

  return <AuthCtx.Provider value={{ ...state, login, logout }}>{children}{lost && state.user && <ConnectionLost onRetry={refresh} />}</AuthCtx.Provider>;
}

function ConnectionLost({ onRetry }: { onRetry: () => void }) {
  const insets = useSafeAreaInsets();
  return <View pointerEvents="box-none" style={{ position: "absolute", left: 0, right: 0, bottom: 16 + insets.bottom, alignItems: "center", zIndex: 200 }}>
    <View accessibilityRole="alert" style={{ flexDirection: "row", alignItems: "center", gap: 12, borderRadius: 999, backgroundColor: "#1F2A37", paddingLeft: 18, paddingRight: 6, paddingVertical: 6 }} testID="connection-lost">
      <Text style={{ fontSize: 14, color: "#FFFFFF" }}>Connection lost</Text>
      <Pressable onPress={onRetry} accessibilityRole="button" style={{ minHeight: 44, justifyContent: "center", borderRadius: 999, backgroundColor: "rgba(255,255,255,0.15)", paddingHorizontal: 16 }} testID="connection-lost-retry">
        <Text style={{ fontSize: 14, fontWeight: "600", color: "#FFFFFF" }}>Retry</Text></Pressable>
    </View>
  </View>;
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
