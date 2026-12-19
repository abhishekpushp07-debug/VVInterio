import { useEffect, useState } from "react";
import { ArrowRight, Archive, Check, Pencil, RotateCcw, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, media } from "../../lib/api";

// FIX1 — Studio trust pieces for the model page: Still-to-add banner (+ Go), Saved pill, visible Edit · Archive · Delete, recently deleted.
export const changed = () => window.dispatchEvent(new Event("vv-items-changed"));

export function useItemsChanged(fn) {
  useEffect(() => { window.addEventListener("vv-items-changed", fn); return () => window.removeEventListener("vv-items-changed", fn); }, [fn]);
}

export const go = (target) => {
  const el = document.getElementById(`vv-target-${target}`);
  if (!el) return;
  el.scrollIntoView({ behavior: "smooth", block: "center" });
  el.classList.add("vv-flash");
  setTimeout(() => el.classList.remove("vv-flash"), 1800);
};

export function StillToAdd({ gaps }) {
  if (!gaps?.length) return <div className="mb-5 flex items-center gap-2 rounded-2xl border border-emerald-700/25 bg-emerald-50 px-4 py-3 text-sm font-semibold text-emerald-900" data-testid="vv-still-done"><Check className="h-4 w-4" />All set ✓</div>;
  return <section className="mb-5 rounded-2xl border border-amber-700/30 bg-amber-50 px-5 py-4 text-amber-950" data-testid="vv-still-to-add">
    <div className="mb-2 text-sm font-bold" data-testid="vv-still-count">Still to add · {gaps.length}</div>
    <ul className="grid gap-1.5 sm:grid-cols-2">{gaps.map((g, i) => <li key={g.key} className="flex items-center gap-2 text-sm" data-testid={`vv-still-${i}`}>
      <span className="min-w-0 flex-1">{g.text}{g.essential && <b className="ml-1 text-[11px] uppercase">· needed to mark ready</b>}</span>
      <button onClick={() => go(g.target)} className="inline-flex min-h-[32px] items-center gap-1 rounded-full bg-amber-900 px-3 text-xs font-semibold text-white" data-testid={`vv-still-go-${i}`}>Go<ArrowRight className="h-3.5 w-3.5" /></button></li>)}</ul>
  </section>;
}

export function SavedPill() {
  const [s, setS] = useState(null);
  useEffect(() => {
    const ok = api.interceptors.response.use((r) => {
      if (r.config.method !== "get" && r.config.url?.startsWith("/vv/")) setS({ ok: true, at: new Date() });
      return r;
    }, (e) => {
      const c = e.config || {};
      if (c.method !== "get" && c.url?.startsWith("/vv/") && (!e.response || e.response.status >= 500)) setS({ ok: false, config: c });
      else if (c.method !== "get" && c.url?.startsWith("/vv/")) setS(null);  // refused (4xx): drop a stale "Saved ✓"
      return Promise.reject(e);
    });
    return () => api.interceptors.response.eject(ok);
  }, []);
  if (!s) return <span className="rounded-full bg-white/15 px-3 py-1.5 text-xs font-semibold" data-testid="vv-saved">Changes save automatically</span>;
  if (s.ok) return <span className="rounded-full bg-white/15 px-3 py-1.5 text-xs font-semibold" data-testid="vv-saved">Saved ✓ {s.at.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</span>;
  return <button onClick={() => api.request(s.config).then(() => toast.success("Saved")).catch((e) => toast.error(errMsg(e)))} className="rounded-full bg-red-700 px-3 py-1.5 text-xs font-semibold text-white" data-testid="vv-not-saved">Not saved — Retry</button>;
}

export function ItemActions({ c, kind, open }) {
  const del = async () => {
    try {
      await api.delete(`/vv/items/${c.id}`);
      changed();
      toast.success("Deleted", { duration: 10000, action: { label: "Undo", onClick: () => api.post(`/vv/items/${c.id}/restore`).then(() => { changed(); toast.success("Restored"); }).catch((e) => toast.error(errMsg(e))) } });
    } catch (e) { toast.error(errMsg(e)); if (e.response?.status === 409) changed(); }
  };
  const archive = () => api.post(`/vv/${kind}s/${c.id}/archive`, { archived: true }).then(() => { changed(); toast.success("Archived"); }).catch((e) => toast.error(errMsg(e)));
  const b = "inline-grid h-11 w-11 flex-none place-items-center rounded-full border border-ink/10 bg-white text-ink/75 hover:bg-ink/5";  // VVC2: 44 px targets
  return <div className="mt-1.5 flex flex-wrap justify-center gap-1" data-testid={`vv-${kind}-actions-${c.id}`}>
    <button onClick={() => open(c)} className={b} title="Edit" aria-label="Edit" data-testid={`vv-${kind}-edit-${c.id}`}><Pencil className="h-3.5 w-3.5" /></button>
    <button onClick={archive} className={b} title="Archive" aria-label="Archive" data-testid={`vv-${kind}-archive-${c.id}`}><Archive className="h-3.5 w-3.5" /></button>
    <button onClick={del} className={b} title="Delete" aria-label="Delete" data-testid={`vv-${kind}-delete-${c.id}`}><Trash2 className="h-3.5 w-3.5" /></button>
  </div>;
}

export function RecentlyDeleted({ mid }) {
  const [rows, setRows] = useState([]);
  const load = () => api.get(`/vv/models/${mid}/deleted`).then((r) => setRows(r.data.items)).catch(() => {});
  useEffect(() => { load(); }, [mid]);  // eslint-disable-line react-hooks/exhaustive-deps
  useItemsChanged(load);
  if (!rows.length) return null;
  return <section className="glass rounded-[24px] p-6" data-testid="vv-recently-deleted">
    <h2 className="mb-3 text-sm font-semibold">Deleted in the last 30 days · {rows.length}</h2>
    <div className="flex flex-wrap gap-2">{rows.map((r) => <div key={r.id} className="w-24 text-[11px]" data-testid={`vv-deleted-${r.id}`}>
      {r.asset_id && <img src={media(r.asset_id, "thumb")} alt="" className="aspect-square w-full rounded-xl object-cover opacity-60" />}
      <button onClick={() => api.post(`/vv/items/${r.id}/restore`).then(() => { changed(); toast.success("Restored"); }).catch((e) => toast.error(errMsg(e)))} className="mt-1 inline-flex items-center gap-1 font-semibold vv-text" data-testid={`vv-deleted-restore-${r.id}`}><RotateCcw className="h-3 w-3" />Restore</button></div>)}</div>
  </section>;
}
