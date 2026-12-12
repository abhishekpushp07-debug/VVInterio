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
