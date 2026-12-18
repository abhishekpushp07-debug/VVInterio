import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Heart } from "lucide-react";
import { ViewTrigger } from "../../components/viewer/Viewer";
import { api, errMsg, media, BASE } from "../../lib/api";

export const STALE = "Updated on another device — reload";
const KEY = "vv_open_family";

export const openFamily = {
  get: () => { try { return JSON.parse(localStorage.getItem(KEY)) || null; } catch { return null; } },
  set: (f) => { if (f) localStorage.setItem(KEY, JSON.stringify(f)); else localStorage.removeItem(KEY); window.dispatchEvent(new Event("vv-open-family")); },
};

export function useOpenFamily() {
  const [f, setF] = useState(openFamily.get);
  useEffect(() => { const h = () => setF(openFamily.get()); window.addEventListener("vv-open-family", h); return () => window.removeEventListener("vv-open-family", h); }, []);
  return f;
}

export const tvMedia = (id, token, variant = "card") => (id ? `${BASE}/api/public/tv/media/${id}/${variant}?token=${encodeURIComponent(token)}` : null);

export function ProductImg({ id, w, variant = "card", alt, className = "", tvToken, view }) {
  const src = tvToken ? tvMedia(id, tvToken, variant) : media(id, variant);
  if (!src) return <div className={`flex items-center justify-center bg-paper-2 text-xs text-ink/40 ${className}`}>No image</div>;
  if (view && !tvToken) {
    const items = view.items || [{ asset_id: id, src: media(id, "large"), thumb: media(id, "thumb"), caption: view.caption || alt, credit: view.credit, label: view.label, actions: view.actions }];
    return <ViewTrigger items={items} index={view.index || 0} className={`flex items-center justify-center bg-white ${className}`} testid={view.testid} label={`Open ${view.caption || alt || "image"} full screen`}>
      <img src={src} alt={alt || ""} loading="lazy" style={w ? { maxWidth: w } : undefined} className="max-h-full w-auto max-w-full object-contain" /></ViewTrigger>;
  }
  return <div className={`flex items-center justify-center overflow-hidden bg-white ${className}`}><img src={src} alt={alt || ""} loading="lazy" style={w ? { maxWidth: w } : undefined} className="max-h-full w-auto max-w-full object-contain" /></div>;
}

export const HeartBtn = ({ on, onClick, testid, label = "Favourite" }) => (
  <button type="button" onClick={onClick} aria-pressed={!!on} aria-label={label} data-testid={testid}
    className={`flex h-9 w-9 items-center justify-center rounded-full transition-transform active:scale-90 ${on ? "droplet-pill text-rose-500" : "glass text-ink/50 hover:text-ink"}`}>
    <Heart className="h-4 w-4" fill={on ? "currentColor" : "none"} /></button>
);

export function useSelection(fid, unitId, path) {
  const [data, setData] = useState(null);
  const [stale, setStale] = useState(false);
  const [error, setError] = useState(null);
  const ver = useRef(0);
  const load = useCallback(async () => {
    if (!fid || !path) return;
    const r = await api.get(`/families/${fid}/${path}`, { params: { unit_id: unitId || undefined } });
    ver.current = r.data.version; setData(r.data); setStale(false); setError(null);
  }, [fid, unitId, path]);
  // PRE1: a flat that is not set up yet (400) shows a calm inline state, not an endless placeholder + toast
  useEffect(() => { load().catch((e) => { setError(errMsg(e)); if (e.response?.status !== 400) toast.error(errMsg(e)); }); }, [load]);
  const queue = useRef(Promise.resolve());
  // same-device writes run one after another, each with the version left by the previous one
  const send = useCallback(async (body, { ok, undo } = {}) => {
    try {
      const r = await api.patch(`/families/${fid}/selection`, { unit_id: unitId || undefined, version: ver.current, ...body });
      if (r.data.version) ver.current = r.data.version;
      const msg = ok || r.data.message;
      if (msg) toast.success(msg, undo ? { action: { label: "Undo", onClick: undo } } : undefined);
      await load();
      return r.data;
    } catch (e) {
      if (e.response?.status === 409) setStale(true);
      toast.error(errMsg(e));
      return null;
    }
  }, [fid, unitId, load]);
  const op = useCallback((body, opts) => {
    const run = queue.current.then(() => send(body, opts));
    queue.current = run.catch(() => null);
    return run;
  }, [send]);
  return { data, load, op, stale, ver, error };
}

export const StaleBanner = ({ stale, reload }) => stale ? (
  <div role="alert" className="pearl flex items-center justify-between gap-3 rounded-full px-5 py-2.5 text-sm font-semibold text-ink" data-testid="stale-banner">
    {STALE}<button type="button" className="underline" onClick={reload} data-testid="stale-reload-btn">Reload</button></div>) : null;
