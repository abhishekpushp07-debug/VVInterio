import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CalendarClock, Copy, MonitorPlay, Tv } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "../../components/ui/dialog";
import { VvButton, VvQuiet } from "./kit";
import { DateField, ddmm } from "../../components/DateField";

// VVC2: the meeting side of a VV profile — Present for one flat, Pair TV, meetings, hearts, book versions, share link, visits, next step, in-app viewer.
const card = "glass rounded-[22px] p-5 md:p-6";
const when = (at) => new Date(at).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
const H = ({ children, right }) => <div className="mb-3 flex flex-wrap items-center justify-between gap-2"><h2 className="text-base font-semibold md:text-lg">{children}</h2>{right}</div>;
const useGet = (url) => { const [d, setD] = useState(null); const load = useCallback(() => api.get(url).then((r) => setD(r.data)).catch(() => setD({})), [url]); useEffect(() => { load(); }, [load]); return [d, load]; };

export function Viewer({ file, onClose }) {  // REQ-2108: image (tap to zoom) or PDF pages, inside the app
  const [url, setUrl] = useState(null);
  const [zoom, setZoom] = useState(false);
  useEffect(() => { if (!file) return undefined; let u; api.get(file.src, { responseType: "blob" }).then((r) => { u = URL.createObjectURL(r.data); setUrl(u); }).catch((e) => toast.error(errMsg(e))); return () => { if (u) URL.revokeObjectURL(u); setUrl(null); }; }, [file]);
  return <Dialog open={!!file} onOpenChange={(o) => !o && onClose()}>
    <DialogContent className="vv h-[92vh] max-w-5xl p-3" data-testid="vv-viewer">
      <div className="flex min-h-[44px] items-center pl-2 pr-12"><DialogTitle className="truncate text-base">{file?.name}</DialogTitle></div>
      <DialogDescription className="sr-only">Attachment preview</DialogDescription>
      <div className="h-[calc(92vh-80px)] overflow-auto rounded-xl bg-ink/5">
        {url && file && (file.mime === "application/pdf" ? <iframe title={file.name} src={url} className="h-full w-full rounded-xl" data-testid="vv-viewer-pdf" />
          : <img src={url} alt={file.name} onClick={() => setZoom(!zoom)} className={zoom ? "max-w-none cursor-zoom-out" : "mx-auto h-full cursor-zoom-in object-contain"} data-testid="vv-viewer-img" />)}
      </div>
    </DialogContent>
  </Dialog>;
}

export function PresentButtons({ c }) {
  const nav = useNavigate();
  const [choose, setChoose] = useState(null);
  const [tv, setTv] = useState(null);
  const start = async (unit, then) => { try { const r = await api.post(`/vv/customers/${c.id}/present`, { unit_id: unit }); await then(r.data); } catch (e) { toast.error(errMsg(e)); } };
  const go = (mode, unit) => start(unit, async (m) => { if (mode === "tv") setTv({ ...(await api.post(`/present/${m.id}/tv`)).data, flat: m.flat, sid: m.id }); else nav(`/vv/meet/${m.id}`); });
  const tap = (mode) => (!c.flats.length ? toast.error("Connect a flat first — a meeting is always for one flat") : c.flats.length > 1 ? setChoose(mode) : go(mode, c.flats[0].unit_id));
  const btn = "flex min-h-[44px] items-center gap-2 rounded-full px-5 text-sm font-semibold";
  return <>
    <button onClick={() => tap("present")} className={`${btn} bg-white text-[var(--vv-red)]`} data-testid="vv-cust-present"><MonitorPlay className="h-4 w-4" />Present</button>
    <button onClick={() => tap("tv")} className={`${btn} bg-white/15 text-white hover:bg-white/25`} data-testid="vv-cust-pair-tv"><Tv className="h-4 w-4" />Pair TV</button>
    <Dialog open={!!choose} onOpenChange={(o) => !o && setChoose(null)}>
      <DialogContent className="vv max-w-sm" data-testid="vv-present-choose"><DialogTitle className="display text-xl">Which flat?</DialogTitle><DialogDescription>The meeting shows only this flat's model.</DialogDescription>
        {c.flats.map((f) => <VvButton key={f.unit_id} onClick={() => { const m = choose; setChoose(null); go(m, f.unit_id); }} data-testid={`vv-present-flat-${f.unit_id}`}>{f.name}{f.model ? ` · ${f.model}` : ""}</VvButton>)}
      </DialogContent>
    </Dialog>
    <Dialog open={!!tv} onOpenChange={(o) => !o && setTv(null)}>
      <DialogContent className="vv max-w-sm text-center" data-testid="vv-tv-code-card"><DialogTitle className="display text-xl">Pair the TV · {tv?.flat}</DialogTitle><DialogDescription>On the TV open /tv and enter</DialogDescription>
        <div className="font-serif text-5xl tracking-[0.2em]" data-testid="vv-tv-code">{tv?.code}</div><p className="text-xs text-ink/55">Valid for {tv?.minutes} minutes.</p>
        <VvButton onClick={() => nav(`/vv/meet/${tv.sid}`)} data-testid="vv-tv-open-meeting">Open the meeting</VvButton>
      </DialogContent>
    </Dialog>
  </>;
}

export function Meetings({ c }) {
  const [d] = useGet(`/vv/customers/${c.id}/meetings`);
  return <section className={card} data-testid="vv-cust-meetings"><H>Meetings</H>
    <ul className="space-y-1.5">{(d?.meetings || []).map((m) => <li key={m.id} className="rounded-2xl border border-forest/10 bg-white/60 px-4 py-2 text-sm" data-testid={`vv-cust-meeting-${m.id}`}>
      <b>{when(m.at)}</b> · {m.flat || "—"} · {m.by} · {m.open ? "open now" : `${m.minutes || 1} min`} · reached {m.furthest}</li>)}
      {d && !d.meetings?.length && <li className="text-sm text-ink/50">No meetings yet.</li>}</ul></section>;
}

export function Hearts({ c }) {
  const [d] = useGet(`/vv/customers/${c.id}/hearts`);
  return <section className={card} data-testid="vv-cust-hearts"><H>Hearts</H>
    {(d?.flats || []).map((f) => <div key={f.unit_id} className="mb-2" data-testid={`vv-cust-hearts-${f.unit_id}`}><div className="text-sm font-semibold">{f.flat} · {f.total} ♥</div>
      <ul className="mt-1 flex flex-wrap gap-1.5">{f.rooms.map((r) => <li key={r.room} className="rounded-full border border-forest/15 bg-white/70 px-3 py-1 text-xs" title={r.titles.join(", ")}>{r.room} · {r.count}</li>)}</ul></div>)}
    {d && !d.flats?.length && <p className="text-sm text-ink/50">Connect a flat to see hearts.</p>}</section>;
}

export function Books({ c, open, sharesOnly }) {
  const [d] = useGet(`/vv/customers/${c.id}/versions`);
  const [s, loadS] = useGet(`/families/${c.id}/shares`);
  const [fresh, setFresh] = useState(null);
  const copy = (u) => navigator.clipboard?.writeText(u).then(() => toast.success("Link copied")).catch(() => toast("Copy this link: " + u));
  const share = async (unit) => { try { const r = await api.post(`/families/${c.id}/shares`, { unit_id: unit }); const u = `${window.location.origin}${r.data.path}`; setFresh({ id: r.data.id, url: u }); copy(u); loadS(); } catch (e) { toast.error(errMsg(e)); } };
  const revoke = (x) => api.post(`/families/${c.id}/shares/${x.id}/revoke`).then(() => { toast.success("Link revoked"); loadS(); }).catch((e) => toast.error(errMsg(e)));
  const live = (s?.shares || []).filter((x) => x.status === "Active");
  return <section className={card} data-testid="vv-cust-books"><H>{sharesOnly ? "Share" : <>Book &amp; share</>}</H>
    {!sharesOnly && <ul className="space-y-1.5">{(d?.versions || []).map((v) => <li key={v.id} className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-forest/10 bg-white/60 pl-4 text-sm" data-testid={`vv-cust-version-${v.n}`}>
      <span>Version {v.n} · {v.flat} · {when(v.at)} · {v.by}</span>
      {v.pdf && <VvQuiet onClick={() => open({ src: `/vv/customers/${c.id}/versions/${v.id}/pdf`, name: `Book v${v.n}.pdf`, mime: "application/pdf" })} className="min-h-[44px]" data-testid={`vv-cust-version-pdf-${v.n}`}>Open PDF</VvQuiet>}</li>)}
      {d && !d.versions?.length && <li className="text-sm text-ink/50">No confirmed book yet.</li>}</ul>}
    {c.can_edit && <div className="mt-3 space-y-1.5">
      {live.map((x) => <div key={x.id} className="flex flex-wrap items-center gap-2 text-sm" data-testid={`vv-cust-share-${x.id}`}><span className="min-w-0 flex-1 truncate text-ink/70">Share link · {x.flat} · until {new Date(x.expires_at).toLocaleDateString("en-IN")} · {x.opens} open{x.opens === 1 ? "" : "s"}</span>
        {fresh?.id === x.id && <button onClick={() => copy(fresh.url)} className="grid h-11 w-11 place-items-center rounded-full hover:bg-ink/5" aria-label="Copy link" data-testid={`vv-cust-share-copy-${x.id}`}><Copy className="h-4 w-4" /></button>}
        <VvQuiet onClick={() => revoke(x)} className="min-h-[44px]" data-testid={`vv-cust-share-revoke-${x.id}`}>Revoke</VvQuiet></div>)}
      <div className="flex flex-wrap gap-2">{c.flats.map((f) => <VvQuiet key={f.unit_id} onClick={() => share(f.unit_id)} className="min-h-[44px]" data-testid={`vv-cust-share-create-${f.unit_id}`}>Make share link{c.flats.length > 1 ? ` · ${f.name}` : ""}</VvQuiet>)}</div></div>}
  </section>;
}

export function Visits({ c, reload }) {
  const [d, load] = useGet(`/vv/customers/${c.id}/visits`);
  const [type, setType] = useState("showroom");
  const [slots, setSlots] = useState(null);
  const [move, setMove] = useState(null);
  useEffect(() => { if (slots !== null) api.get("/visits/slots", { params: { type, days: 7 } }).then((r) => setSlots(r.data.days.flatMap((x) => x.slots.map((y) => ({ ...y, day: x.label }))).slice(0, 12))); }, [type]);  // eslint-disable-line react-hooks/exhaustive-deps
  const open = () => api.get("/visits/slots", { params: { type, days: 7 } }).then((r) => setSlots(r.data.days.flatMap((x) => x.slots.map((y) => ({ ...y, day: x.label }))).slice(0, 12)));
  const pick = async (sl) => {
    try {
      if (move) await api.post(`/visits/${move.id}/reschedule`, { start: sl.start, reason: "Rescheduled from the VV profile" });
      else await api.post("/visits", { type, start: sl.start, family_id: c.id, consultant_id: sl.consultant_id, room_id: sl.room_id });
      toast.success(move ? "Visit moved" : `Visit booked · ${sl.day} ${sl.label}`); setSlots(null); setMove(null); load(); reload();
    } catch (e) { toast.error(errMsg(e)); }
  };
  const cancel = (v) => api.post(`/visits/${v.id}/cancel`, { reason: "Cancelled from the VV profile" }).then(() => { toast.success("Visit cancelled"); load(); reload(); }).catch((e) => toast.error(errMsg(e)));
  return <section className={card} data-testid="vv-cust-visits"><H right={c.can_edit && <VvQuiet onClick={() => { setMove(null); open(); }} className="min-h-[44px]" data-testid="vv-cust-visit-book"><CalendarClock className="h-4 w-4" />Book visit</VvQuiet>}>Visits</H>
    <ul className="space-y-1.5">{(d?.visits || []).map((v) => <li key={v.id} className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-forest/10 bg-white/60 pl-4 text-sm" data-testid={`vv-cust-visit-${v.id}`}>
      <span>{when(v.start)} · {v.type} · {v.consultant_name} · {v.status}</span>
      {c.can_edit && v.status === "Booked" && <span className="flex gap-1"><VvQuiet onClick={() => { setMove(v); open(); }} className="min-h-[44px]" data-testid={`vv-cust-visit-move-${v.id}`}>Reschedule</VvQuiet><VvQuiet onClick={() => cancel(v)} className="min-h-[44px]" data-testid={`vv-cust-visit-cancel-${v.id}`}>Cancel</VvQuiet></span>}</li>)}
      {d && !d.visits?.length && <li className="text-sm text-ink/50">No visits yet.</li>}</ul>
    {slots && <div className="mt-3 rounded-2xl border border-forest/10 p-3" data-testid="vv-cust-slots">
      {!move && <div className="mb-2 flex flex-wrap gap-2">{["showroom", "site", "video"].map((t) => <button key={t} onClick={() => setType(t)} className="vv-chip min-h-[44px] rounded-full px-4 text-sm font-semibold capitalize" data-on={type === t} data-testid={`vv-cust-visit-type-${t}`}>{t}</button>)}</div>}
      <div className="flex flex-wrap gap-2">{slots.map((sl) => <button key={sl.start + sl.consultant_id} onClick={() => pick(sl)} className="min-h-[44px] rounded-full border border-forest/15 bg-white px-3 text-xs font-semibold" data-testid="vv-cust-slot">{sl.day} {sl.label} · {sl.consultant_name}</button>)}
        {!slots.length && <span className="text-sm text-ink/55">No free time in the next 7 days.</span>}</div>
      <VvQuiet onClick={() => { setSlots(null); setMove(null); }} className="mt-2 min-h-[44px]">Close</VvQuiet></div>}
  </section>;
}

export function NextStep({ c, reload }) {
  const [date, setDate] = useState(c.next?.date || "");
  const [note, setNote] = useState(c.next?.note || "");
  const save = () => api.post(`/vv/customers/${c.id}/next`, { date: date || null, note }).then(() => { toast.success(date ? "Next step saved" : "Next step cleared"); reload(); }).catch((e) => toast.error(errMsg(e)));
  return <section className={card} data-testid="vv-cust-next"><H right={c.next?.due && <span className={`rounded-full px-3 py-1 text-xs font-bold text-white ${c.next.due === "Overdue" ? "bg-red-700" : "bg-amber-700"}`} data-testid="vv-cust-next-due">{c.next.due}</span>}>Next step</H>
    <div className="flex flex-wrap gap-2">{c.can_edit ? <DateField value={date} onChange={setDate} label="Next step date" testid="vv-cust-next-date" className="min-w-[200px]" future />
      : <span className="glass flex min-h-[44px] items-center rounded-2xl px-4 text-sm" data-testid="vv-cust-next-date">{date ? ddmm(date) : "No date"}</span>}
      <input value={note} disabled={!c.can_edit} onChange={(e) => setNote(e.target.value)} maxLength={200} placeholder="Call about the 3D plan" className="glass min-h-[44px] min-w-[180px] flex-1 rounded-2xl px-4" data-testid="vv-cust-next-note" />
      {c.can_edit && <VvButton onClick={save} data-testid="vv-cust-next-save">Save</VvButton>}</div></section>;
}
