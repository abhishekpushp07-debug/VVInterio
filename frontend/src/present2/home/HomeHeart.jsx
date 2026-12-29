import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Heart, ImagePlus, Loader2, RefreshCw, StickyNote, Trash2 } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { readMsg } from "../../home/vvConnect";
import { homeProblem, withRef } from "./problem";
import { ItemNote } from "../notes/ItemNote";
import { Popover, PopoverContent, PopoverTrigger } from "../../components/ui/popover";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "../../components/ui/dialog";

// HOME H2 — the ♥ on Home: VV Connect `capture` → one Home design heart (REQ-3050–3060, 3078, 3081). It sits in our own title row, never on the site.
const WAIT_MS = 6000;
const NO_REPLY = "Couldn't take this design — try again";
const SHOT_MAX = 25 * 1024 * 1024;
const HEIC = "HEIC photos can't be read here — please send a JPG, PNG or WebP";
const ref = (e) => e?.response?.data?.error?.reference;
const saveFail = (e) => (!e?.response ? "Couldn't save — no connection. Try again" : e.response.status >= 500 ? `Couldn't save — Ref ${ref(e)}` : errMsg(e));

function toBlob(u) {
  if (typeof u !== "string" || !u.startsWith("data:") || !u.includes(",")) return new Blob([], { type: "application/octet-stream" });
  const [head, b64] = u.split(",", 2);
  try { const bin = atob(b64); const a = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i += 1) a[i] = bin.charCodeAt(i); return new Blob([a], { type: (head.match(/data:([^;]+)/) || [])[1] || "application/octet-stream" }); }
  catch { return new Blob([], { type: "application/octet-stream" }); }
}

export function ask(frame, origin) {  // capture → the `design` reply with our reqId, from our own frame and the saved origin only
  const reqId = `vv-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
  return new Promise((ok, no) => {
    const t = setTimeout(() => { window.removeEventListener("message", on); no(new Error("timeout")); }, WAIT_MS);
    function on(e) { const m = readMsg(e, origin, frame); if (m?.type === "design" && m.reqId === reqId) { clearTimeout(t); window.removeEventListener("message", on); ok(m); } }
    window.addEventListener("message", on);
    frame?.contentWindow?.postMessage({ vv: "home", v: 1, type: "capture", reqId }, origin);
  });
}

function WhichSpace({ q, spaces, onPick, onClose }) {
  return <Dialog open={!!q} onOpenChange={(o) => !o && onClose()}><DialogContent className="glass max-w-md rounded-[26px]" data-testid="home-which-space">
    <DialogHeader><DialogTitle className="font-serif text-2xl">Which space is this for?</DialogTitle>
      <DialogDescription>{q?.space?.name ? `"${q.space.name}" on the site — we'll remember your answer for this model.` : "We'll file the design there."}</DialogDescription></DialogHeader>
    <div className="grid grid-cols-2 gap-2">{spaces.map((s) => <button key={s.id} type="button" onClick={() => onPick(s.id)} className="min-h-[48px] rounded-2xl bg-white/70 px-3 text-sm font-semibold text-ink transition-colors duration-150 hover:bg-white" data-testid={`home-which-space-${s.id}`}>{s.name}</button>)}</div>
  </DialogContent></Dialog>;
}

function Screenshot({ open, onClose, sid, spaces, link, onSaved }) {
  const [file, setFile] = useState(null);
  const [room, setRoom] = useState("");
  const [name, setName] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (open) { setFile(null); setRoom(""); setName(""); setErr(""); } }, [open]);
  const pick = (f) => { setErr(""); if (!f) return setFile(null);
    if (/\.(heic|heif)$/i.test(f.name) || /hei[cf]/i.test(f.type)) { setFile(null); return setErr(HEIC); }
    if (!/^image\/(jpeg|png|webp)$/.test(f.type)) { setFile(null); return setErr("Only JPG, PNG or WebP pictures"); }
    if (f.size > SHOT_MAX) { setFile(null); return setErr("The picture is larger than 25 MB"); }
    setFile(f); };
  const save = async () => { setBusy(true); setErr("");
    const fd = new FormData(); fd.append("file", file); fd.append("room_id", room); fd.append("name", name); fd.append("link", link || "");
    try { const r = await api.post(`/home2/${sid}/screenshots`, fd); onSaved(r.data.design); onClose(); } catch (e) { setErr(saveFail(e)); } finally { setBusy(false); } };
  return <Dialog open={open} onOpenChange={(o) => !o && onClose()}><DialogContent className="glass max-w-md rounded-[26px]" data-testid="home-shot">
    <DialogHeader><DialogTitle className="font-serif text-2xl">Add screenshot of the final design</DialogTitle>
      <DialogDescription>This site isn't connected yet, so take a screenshot of the finished design and add it here.</DialogDescription></DialogHeader>
    <label className="flex min-h-[88px] cursor-pointer flex-col items-center justify-center gap-1 rounded-2xl border border-dashed border-ink/25 bg-white/50 px-4 text-center text-sm text-ink/70 hover:bg-white/80" data-testid="home-shot-drop">
      <ImagePlus className="h-5 w-5" />{file ? file.name : "Choose one JPG, PNG or WebP (up to 25 MB)"}
      <input type="file" accept="image/jpeg,image/png,image/webp" className="sr-only" onChange={(e) => pick(e.target.files?.[0])} data-testid="home-shot-file" /></label>
    <select value={room} onChange={(e) => setRoom(e.target.value)} className="glass min-h-[44px] rounded-full px-4 text-sm" aria-label="Space" data-testid="home-shot-space">
      <option value="">Which space is this for?</option>{spaces.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select>
    <input value={name} onChange={(e) => setName(e.target.value)} maxLength={120} placeholder="Name (optional)" className="glass min-h-[44px] rounded-full px-4 text-sm" data-testid="home-shot-name" />
    {err && <p role="alert" className="text-sm font-semibold text-[#A2384B]" data-testid="home-shot-error">{err}</p>}
    <button type="button" disabled={!file || !room || busy} onClick={save} className="inline-flex min-h-[48px] items-center justify-center gap-2 rounded-full bg-[#A2384B] px-5 text-sm font-semibold text-white transition-transform duration-150 hover:-translate-y-0.5 disabled:opacity-40" data-testid="home-shot-save">
      {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Heart className="h-4 w-4" fill="currentColor" />}Save design</button>
  </DialogContent></Dialog>;
}

export function useHomeDesigns(sid) {
  const [d, setD] = useState({ designs: [], spaces: [] });
  const load = useCallback(() => api.get(`/home2/${sid}/designs`).then((r) => setD(r.data)).catch(() => {}), [sid]);
  useEffect(() => { load(); }, [load]);
  return [d, load];
}

export function HomeHeart({ sid, home, st, frame, dark }) {
  const [d, load] = useHomeDesigns(sid);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  const [q, setQ] = useState(null);
  const [shot, setShot] = useState(false);
  const lock = useRef(false);
  const connected = !!st;
  const filled = connected && d.designs.find((x) => x.hearted && x.link === st.link);
  const post = async (reply, roomId) => {
    const { picture, type: _t, vv: _v, v: _n, ...meta } = reply;
    const fd = new FormData(); fd.append("meta", JSON.stringify(meta)); fd.append("picture", toBlob(picture), "design");
    if (roomId) fd.append("room_id", roomId);
    try {
      const r = await api.post(`/home2/${sid}/designs`, fd);
      setErr(null); load(); toast.success(`Saved for ${r.data.design.room}`, { id: "home-saved" });
    } catch (e) {
      if (e?.response?.data?.error?.code === "which_space") { setQ(reply); return; }
      setErr({ msg: saveFail(e), retry: () => go(reply, roomId) });
    }
  };
  const go = async (again, roomId) => {  // REQ-3078: one save in flight; a second tap while saving does nothing
    if (lock.current) return;
    lock.current = true; setBusy(true); setErr(null);
    try { await post(again || await ask(frame.current, home.origin), roomId); }
    catch { const r = await homeProblem(sid, "capture_failed", home.url); setErr({ msg: withRef(NO_REPLY, r), retry: () => go() }); }  // REQ-3107
    finally { lock.current = false; setBusy(false); }
  };
  const remove = async () => { try { const r = await api.delete(`/home2/${sid}/designs/${filled.id}`); load();
    toast.success(`Removed from ${filled.room}`, { duration: 10000, action: { label: "Undo", onClick: () => api.post(`/hrt1/${sid}/undo`, { undo_id: r.data.undo_id }).then(load).catch((e) => toast.error(errMsg(e))) } }); } catch (e) { toast.error(errMsg(e)); } };
  const base = `inline-flex min-h-[48px] shrink-0 items-center gap-2.5 rounded-full px-5 max-sm:px-4 text-sm font-semibold backdrop-blur-xl transition-[transform,background-color] duration-200 hover:-translate-y-0.5 motion-reduce:transition-none motion-reduce:hover:translate-y-0 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1C6E9E] focus-visible:ring-offset-2 ${dark ? "bg-white/20 text-white ring-1 ring-white/30 hover:bg-white/30" : "bg-white/70 text-ink shadow-[0_10px_30px_-14px_rgba(162,56,75,.55)] ring-1 ring-white/80 hover:bg-white/90"}`;
  const sub = connected ? [st.space?.name, st.title].filter(Boolean).join(" · ") : "Add a screenshot";
  const label = <><span className="text-left leading-tight"><span className="block max-sm:hidden">{filled ? `Saved for ${filled.room}` : "Heart this design"}</span><span className="sm:hidden">{filled ? "Saved" : "Heart"}</span>
    {!filled && <span className={`block max-w-[14rem] truncate text-[11px] font-medium ${dark ? "text-white/70" : "text-ink/55"} max-md:hidden`}>{sub}</span>}</span></>;
  const icon = busy ? <Loader2 className="h-5 w-5 animate-spin text-[#A2384B] motion-reduce:animate-none" /> : <Heart className={`h-5 w-5 ${dark ? "text-white" : "text-[#A2384B]"}`} fill={filled ? "currentColor" : "none"} strokeWidth={2.2} />;
  return <>
    {err && <span className={`inline-flex items-center gap-2 text-xs font-semibold ${dark ? "text-white" : "text-[#A2384B]"}`} role="alert" data-testid="home-heart-error"><span className="max-w-[16rem] truncate" title={err.msg}>{err.msg}</span>
      <button type="button" onClick={err.retry} className="inline-flex min-h-[36px] items-center gap-1 rounded-full bg-white/80 px-3 text-ink" data-testid="home-heart-retry"><RefreshCw className="h-3.5 w-3.5" />Retry</button></span>}
    {filled ? <Popover><PopoverTrigger asChild><button type="button" className={base} aria-label={`Saved for ${filled.room}`} data-testid="home-heart" data-state="filled">{icon}{label}</button></PopoverTrigger>
      <PopoverContent align="end" className="glass w-64 space-y-1 rounded-2xl p-2" data-testid="home-heart-menu">
        <button type="button" onClick={remove} className="flex min-h-[44px] w-full items-center gap-2 rounded-xl px-3 text-sm font-semibold text-ink hover:bg-white/70" data-testid="home-heart-remove"><Trash2 className="h-4 w-4" />Remove</button>
        <div className="flex min-h-[44px] items-center gap-2 px-3 text-sm font-semibold text-ink" data-testid="home-heart-note"><StickyNote className="h-4 w-4" /><ItemNote c={{ key: filled.key, title: filled.title, hearted: true }} room={filled.room_id} variant="inline" testid="home-heart-note-btn" /></div>
      </PopoverContent></Popover>
      : <button type="button" onClick={() => (connected ? go() : setShot(true))} aria-label={`Heart this design${sub ? ` · ${sub}` : ""}`} className={base} data-testid="home-heart" data-state={busy ? "busy" : "empty"}>{icon}{label}</button>}
    <WhichSpace q={q} spaces={d.spaces} onClose={() => setQ(null)} onPick={(rid) => { const r = q; setQ(null); lock.current = false; go(r, rid); }} />
    <Screenshot open={shot} onClose={() => setShot(false)} sid={sid} spaces={d.spaces} link={home.url} onSaved={(x) => { load(); toast.success(`Saved for ${x.room}`); }} />
  </>;
}
