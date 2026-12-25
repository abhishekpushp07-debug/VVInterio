import { createContext, createElement, useContext, useEffect, useSyncExternalStore } from "react";
import { toast } from "sonner";
import { api, errWithRef } from "../../lib/api";

// NOTE2 — the meeting's step + item notes: loaded ONCE per meeting and shared by every Notes control, card mark and the Summary (no call per card).
const S = {};
const st = (sid) => (S[sid] ||= { d: null, subs: new Set(), p: null });
const emit = (sid) => st(sid).subs.forEach((f) => f());
const set = (sid, fn) => { const x = st(sid); x.d = fn(x.d || {}); emit(sid); };

export function load2(sid, force = false) {
  const x = st(sid);
  if (!x.p || force) x.p = api.get(`/note2/${sid}`).then((r) => { x.d = r.data; emit(sid); }).catch((e) => { x.d = { error: errWithRef(e, "Couldn't load notes") }; x.p = null; emit(sid); });
  return x.p;
}

export function useNotes2(sid) {
  const x = st(sid || "-");
  const d = useSyncExternalStore((f) => { x.subs.add(f); return () => x.subs.delete(f); }, () => x.d);
  useEffect(() => { if (sid) load2(sid); }, [sid]);
  return d;
}

export async function saveStep(sid, step, room, points) {
  const r = await api.put(`/note2/${sid}/step`, { step, room, points });
  set(sid, (d) => { const steps = { ...d.steps }; const k = `${step}|${room}`; if (r.data.points?.length) steps[k] = r.data; else delete steps[k]; return { ...d, steps }; });
  return r.data;
}

export async function saveItem(sid, key, text, meta = {}) {
  const r = await api.put(`/note2/${sid}/item`, { key, text, title: (meta.title || "").slice(0, 160), step: meta.step, room: meta.room });
  set(sid, (d) => { const items = { ...d.items }; if (r.data.text) items[key] = r.data; else delete items[key]; return { ...d, items }; });
  return r.data;
}

export const undo2 = (sid, id) => api.post(`/note2/${sid}/undo`, { undo_id: id }).then(() => load2(sid, true));
export const undoToast = (sid, r, msg) => toast(msg, { duration: 10000, action: { label: "Undo", onClick: () => undo2(sid, r.undo_id).catch((e) => toast.error(errWithRef(e, "Couldn't undo"))) } });

export const stepCount = (d, step) => Object.values(d?.steps || {}).filter((x) => x.step === step).reduce((n, x) => n + (x.points?.length || 0), 0);

export function askKeep(sid, key) {  // REQ-2796: un-hearting keeps the note and asks
  const n = st(sid).d?.items?.[key];
  if (!n) return;
  toast("Keep the note on this item?", { id: `note2-keep-${key}`, duration: 15000, description: n.text, action: { label: "Keep", onClick: () => {} },
    cancel: { label: "Delete", onClick: () => saveItem(sid, key, "").then((r) => undoToast(sid, r, "Note deleted")).catch((e) => toast.error(errWithRef(e, "Couldn't delete the note"))) } });
}

export function groupNotes(d) {  // = note2.grouped: step order, then the flat's room order (Whole home last)
  if (!d?.rooms) return [];
  const names = Object.fromEntries(d.rooms.map((r) => [r.id, r.name]));
  const ord = Object.fromEntries(d.rooms.map((r, i) => [r.id, i]));
  const steps = Object.keys(d.labels || {});
  const g = {};
  const cell = (stp, rm) => ((g[stp] ||= {})[rm] ||= { room: rm, name: names[rm] || (rm === "whole" ? "Whole home" : "Earlier room"), points: [], items: [] });
  Object.values(d.steps || {}).forEach((x) => { cell(x.step, x.room || "whole").points = x.points; });
  Object.values(d.items || {}).forEach((x) => cell(x.step || "heart", x.room || "whole").items.push({ key: x.item_key, title: x.title || "Item", text: x.text }));
  return Object.entries(g).sort(([a], [b]) => steps.indexOf(a) - steps.indexOf(b))
    .map(([stp, v]) => ({ step: stp, label: d.labels?.[stp] || stp, rooms: Object.values(v).sort((a, b) => (ord[a.room] ?? 999) - (ord[b.room] ?? 999)) }));
}

const Ctx = createContext(null);
export const useNoteScope = () => useContext(Ctx);

export function NotesScope({ sid, step, room, children }) {  // the presenter only — TV / share / public pages never mount it
  useEffect(() => {
    const id = api.interceptors.response.use((r) => {
      const c = r.config || {};
      if (c.method === "post" && new RegExp(`/card1/${sid}/unheart$`).test(c.url || "")) { try { askKeep(sid, JSON.parse(c.data).key); } catch { /* not JSON */ } }
      return r;
    });
    return () => api.interceptors.response.eject(id);
  }, [sid]);
  return createElement(Ctx.Provider, { value: { sid, step, room } }, children);
}
