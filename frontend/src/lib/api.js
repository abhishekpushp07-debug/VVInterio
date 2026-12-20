import axios from "axios";

export const BASE = process.env.REACT_APP_BACKEND_URL;
export const api = axios.create({ baseURL: `${BASE}/api`, withCredentials: true });

export const media = (id, variant = "card") => (id ? `${BASE}/api/media/${id}/${variant}` : null);

export function errMsg(e, fallback = "Something went wrong") {
  const er = e?.response?.data?.error;
  if (!er) return fallback;
  return er.message;
}

export function errRef(e) {
  return e?.response?.data?.error?.reference;
}

// GAL2: a message that always carries a reference staff can quote (it is in the backend log with the stack trace)
export function errWithRef(e, what = "Something went wrong") {
  const er = e?.response?.data?.error;
  if (!er) return `${what} — the server took too long or the connection dropped (${e?.response?.status || "no reply"}). Wait a minute and refresh before trying again`;
  const ref = /Ref [0-9A-F]{8}/.test(er.message) ? "" : er.reference ? ` · Ref ${er.reference}` : "";
  return `${er.message}${ref}`;
}
