// Same /api endpoints as the web (frontend/src/lib/api.js). The web sends the httpOnly cookie;
// the app sends the same session JWT (returned as `token` by /auth/login) as a Bearer header.
import { storage } from "@/src/utils/storage";
import { uploadForm, type LocalFile } from "@/src/utils/upload";

export const BASE = process.env.EXPO_PUBLIC_BACKEND_URL as string;
export const OFFLINE = "You're offline — changes are not saved";
const TOKEN_KEY = "vv_session_token";

let token: string | null = null;
let onUnauthorized: (() => void) | null = null;

export const loadToken = async () => (token = (await storage.secureGet(TOKEN_KEY, null)) as string | null);
export const saveToken = async (t: string | null) => {
  token = t;
  if (t) await storage.secureSet(TOKEN_KEY, t);
  else await storage.secureRemove(TOKEN_KEY);
};
export const setUnauthorizedHandler = (fn: (() => void) | null) => (onUnauthorized = fn);
// LIVE2 (lib/auth.jsx): a network error or a 5xx never signs out — it shows "Connection lost · Retry"; any answer clears it
let onLost: ((lost: boolean) => void) | null = null;
export const setLostHandler = (fn: typeof onLost) => (onLost = fn);
export const authHeaders = (): Record<string, string> => (token ? { Authorization: `Bearer ${token}` } : {});

export class ApiError extends Error {
  status: number;
  code?: string;
  offline: boolean;
  fields?: string[];
  reference?: string;
  constructor(status: number, message: string, extra: { code?: string; offline?: boolean; fields?: string[]; reference?: string } = {}) {
    super(message);
    this.status = status;
    this.code = extra.code;
    this.offline = !!extra.offline;
    this.fields = extra.fields;
    this.reference = extra.reference;
  }
}

type Opts = { method?: string; body?: unknown; params?: Record<string, unknown> };

const query = (params?: Record<string, unknown>) => {
  const p = Object.entries(params || {}).filter(([, v]) => v !== undefined && v !== null && v !== "");
  return p.length ? `?${p.map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`).join("&")}` : "";
};

async function handle(res: Response, path: string) {
  onLost?.(res.status >= 500);
  const data = await res.json().catch(() => ({}));
  if (res.ok) return data;
  const er = data?.error || {};
  if (res.status === 401 && !path.startsWith("/auth/")) onUnauthorized?.();
  throw new ApiError(res.status, er.message || "Something went wrong", { code: er.code, fields: er.fields, reference: er.reference });
}

export async function api<T = any>(path: string, { method = "GET", body, params }: Opts = {}): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE}/api${path}${query(params)}`, {
      method,
      headers: { ...authHeaders(), ...(body !== undefined ? { "Content-Type": "application/json" } : {}) },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    onLost?.(true);
    throw new ApiError(0, OFFLINE, { offline: true });
  }
  const data: any = await handle(res, path);
  if (data?.complete?.message) onComplete?.(data.complete);  // HJ3: any heart action may finish a room
  return data;
}

// HJ3: the meeting screen listens for "<Room> is complete" in any API answer (web: an axios interceptor in Present.jsx)
let onComplete: ((c: { room_id: string; message: string }) => void) | null = null;
export const setCompleteListener = (f: typeof onComplete) => { onComplete = f; };

// Multipart upload to the existing documents API (Object Storage on the backend; no base64 anywhere).
export async function upload<T = any>(path: string, file: LocalFile, fields: Record<string, string>, field = "file"): Promise<T> {
  let res: Response;
  try {
    res = (await uploadForm(`${BASE}/api${path}`, { files: { [field]: file }, fields, headers: authHeaders() })) as unknown as Response;
  } catch {
    onLost?.(true);
    throw new ApiError(0, OFFLINE, { offline: true });
  }
  return handle(res, path);
}

// lib/api.js errWithRef: a message that always carries a reference staff can quote
export function errWithRef(e: unknown, what = "Something went wrong") {
  if (!(e instanceof ApiError) || e.offline || (!e.reference && e.status >= 500)) return `${what} — the server took too long or the connection dropped (${e instanceof ApiError && e.status ? e.status : "no reply"}). Wait a minute and refresh before trying again`;
  const ref = /Ref [0-9A-F]{8}/.test(e.message) ? "" : e.reference ? ` · Ref ${e.reference}` : "";
  return `${e.message}${ref}`;
}
export const errMsg = (e: unknown, fallback = "Something went wrong") => (e instanceof ApiError ? e.message : fallback);
export const mediaUrl = (id?: string | null, variant = "card") => (id ? `${BASE}/api/media/${id}/${variant}` : null);
export const abs = (u?: string | null) => (u ? (u.startsWith("/") ? `${BASE}${u}` : u) : null);
// pages/id1/common.jsx picSrc + components/fit.jsx absPic
export const picUri = (p: any, size: "thumb" | "card" | "large" = "card") => {
  if (!p) return null;
  if (p.display) return abs(size === "thumb" ? p.display.thumb : size === "large" ? p.display.src : p.display.card);
  return mediaUrl(p.asset_id, size);
};
