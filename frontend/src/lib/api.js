import axios from "axios";

// LIVE2: every API / media call goes to the page's own origin (vvinterio.com, b2bpe.com, preview …) so the host-only session cookie always travels.
// Only local dev (localhost) uses the build-time REACT_APP_BACKEND_URL.
const LOCAL = typeof window === "undefined" || /^(localhost|127\.0\.0\.1|0\.0\.0\.0)$/.test(window.location.hostname);
export const BASE = LOCAL ? process.env.REACT_APP_BACKEND_URL : window.location.origin;
export const api = axios.create({ baseURL: `${BASE}/api`, withCredentials: true });

// P0 (DRM1): a failure without the {error:{reference}} envelope (proxy 502/504, no reply) gets a client-made 8-character Ref, logged to the backend with URL + status
const makeRef = () => Array.from(crypto.getRandomValues(new Uint8Array(4)), (b) => b.toString(16).padStart(2, "0")).join("").toUpperCase();
api.interceptors.response.use(undefined, (e) => {
  if (axios.isCancel(e) || e?.response?.data?.error?.reference) return Promise.reject(e);
  e.clientRef = makeRef();
  const c = e?.config || {};
  fetch(`${BASE}/api/client-errors`, { method: "POST", headers: { "Content-Type": "application/json" }, keepalive: true,
    body: JSON.stringify({ ref: e.clientRef, url: String(c.url || "").slice(0, 300), method: String(c.method || "").toUpperCase(), status: e?.response?.status || null,
      page: window.location.pathname.slice(0, 300), message: String(e?.message || "").slice(0, 300) }) }).catch(() => {});
  return Promise.reject(e);
});

export const media = (id, variant = "card") => (id ? `${BASE}/api/media/${id}/${variant}` : null);

export function errMsg(e, fallback = "Something went wrong") {
  const er = e?.response?.data?.error;
  if (!er) return e?.clientRef ? `${fallback} · Ref ${e.clientRef}` : fallback;
  return er.message;
}

export function errRef(e) {
  return e?.response?.data?.error?.reference || e?.clientRef;
}

// GAL2: a message that always carries a reference staff can quote (it is in the backend log with the stack trace)
export function errWithRef(e, what = "Something went wrong") {
  const er = e?.response?.data?.error;
  if (!er) return `${what} — the server took too long or the connection dropped (${e?.response?.status || "no reply"}). Wait a minute and refresh before trying again${e?.clientRef ? ` · Ref ${e.clientRef}` : ""}`;
  const ref = /Ref [0-9A-F]{8}/.test(er.message) ? "" : er.reference ? ` · Ref ${er.reference}` : "";
  return `${er.message}${ref}`;
}
