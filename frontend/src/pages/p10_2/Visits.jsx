import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { ChevronLeft, ChevronRight, LogIn, Plus, UserX } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { Chip, PageHead, PrimaryButton, QuietButton, Segmented, Stat } from "../../components/glass";
import { SlotPicker } from "../../components/SlotPicker";
import { DemoChip } from "../../components/nav/DemoChip";

const field = "glass h-11 min-w-0 rounded-xl px-3 text-sm";
const TYPES = [{ value: "showroom", label: "Showroom" }, { value: "site", label: "Site" }, { value: "video", label: "Video" }];
const TONE = { Booked: "line", "Checked in": "ok", "No-show": "danger", Waiting: "brass", Cancelled: "soft" };
const istDate = (d = new Date()) => new Date(d.getTime() + 330 * 60000).toISOString().slice(0, 10);
const shift = (iso, n) => { const d = new Date(`${iso}T00:00:00Z`); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };

function useSlots(params) {
  const [d, setD] = useState(null);
  const key = JSON.stringify(params);
  const load = useCallback(() => { setD(null); api.get("/visits/slots", { params: JSON.parse(key) }).then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))); }, [key]);
  useEffect(() => { load(); }, [load]);
  return [d, load];
}

export function StaffBook() {
  const [sp] = useSearchParams();
  const nav = useNavigate();
  const lead = sp.get("lead");
  const family = sp.get("family");
  const [pre, setPre] = useState(null);
  const [b, setB] = useState({ type: "showroom", consultant_id: "", room_id: "", start: "", name: "", phone: "", address: "", video_link: "" });
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [slots, reload] = useSlots({ type: b.type, consultant_id: b.consultant_id || undefined, room_id: (b.type === "showroom" && b.room_id) || undefined });
  useEffect(() => {
    if (!lead && !family) return;
    api.get("/visits/prefill", { params: { lead_id: lead || undefined, family_id: family || undefined } })
      .then((r) => { setPre(r.data); setB((x) => ({ ...x, type: r.data.visit_type || x.type, address: r.data.address || "" })); }).catch((e) => setErr(errMsg(e)));
  }, [lead, family]);
  const set = (k) => (e) => setB({ ...b, [k]: e.target.value ?? e });
  const book = async () => {
    setBusy(true); setErr("");
    try {
      const { data } = await api.post("/visits", { ...b, consultant_id: b.consultant_id || null, room_id: b.room_id || null, lead_id: lead, family_id: family || pre?.family_id || null });
      toast.success(`${data.type_label} booked · ${data.start_label}`); nav(`/visits/calendar?start=${data.date}&visit=${data.id}`);
    } catch (e) { setErr(errMsg(e)); if (e?.response?.status === 409) { setB((x) => ({ ...x, start: "" })); reload(); } } finally { setBusy(false); }
  };
  return (
    <div className="space-y-8" data-testid="staff-book-visit">
      <PageHead eyebrow="Visits" title="Book a visit" testid="staff-book-title">{pre && <Chip tone="line" data-testid="book-for">{pre.name} · {pre.phone}</Chip>}</PageHead>
      <Segmented options={TYPES} value={b.type} onChange={(type) => setB({ ...b, type, start: "" })} testid="staff-book-type" />
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <select value={b.consultant_id} onChange={(e) => setB({ ...b, consultant_id: e.target.value, start: "" })} className={field} aria-label="Consultant" data-testid="staff-book-consultant">
          <option value="">Any free consultant</option>{(slots?.consultants || []).map((c) => <option key={c.user_id} value={c.user_id}>{c.name}</option>)}</select>
        {b.type === "showroom" && <select value={b.room_id} onChange={(e) => setB({ ...b, room_id: e.target.value, start: "" })} className={field} aria-label="Meeting room" data-testid="staff-book-room">
          <option value="">Any free room</option>{(slots?.rooms || []).map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}</select>}
        {!lead && !family && <><input value={b.name} onChange={set("name")} placeholder="Name" aria-label="Name" className={field} data-testid="staff-book-name" />
          <input value={b.phone} onChange={set("phone")} placeholder="10-digit mobile" inputMode="numeric" aria-label="Mobile" className={field} data-testid="staff-book-phone" /></>}
      </div>
      {b.type === "site" && <label className="block text-xs font-semibold text-ink/60">Site address (from the flat profile)<input value={b.address} onChange={set("address")} className={`${field} mt-1 w-full`} data-testid="staff-book-address" /></label>}
      {b.type === "video" && <label className="block text-xs font-semibold text-ink/60">Video-call link (paste from Meet / Zoom — optional now)<input value={b.video_link} onChange={set("video_link")} placeholder="https://" className={`${field} mt-1 w-full`} data-testid="staff-book-video-link" /></label>}
      {slots ? <SlotPicker days={slots.days} value={b.start} onPick={(s) => setB({ ...b, start: s.start })} testid="staff-slot-picker" /> : <div className="h-40 animate-pulse rounded-2xl bg-paper-2" />}
      {slots && <p className="text-xs text-ink/45" data-testid="slot-ms">Free slots for 21 days computed in {slots.ms} ms</p>}
      {err && <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-800" data-testid="staff-book-error">{err}</div>}
      <PrimaryButton onClick={book} loading={busy} disabled={!b.start} data-testid="staff-book-confirm">Book visit</PrimaryButton>
    </div>
  );
}

function Reason({ label, onSubmit, testid }) {
  const [r, setR] = useState("");
  return (
    <div className="flex flex-wrap gap-2" data-testid={testid}>
      <input value={r} onChange={(e) => setR(e.target.value)} placeholder="Reason (required)" aria-label="Reason" className={`${field} flex-1`} data-testid={`${testid}-reason`} />
      <QuietButton onClick={() => onSubmit(r)} data-testid={`${testid}-submit`}>{label}</QuietButton>
    </div>
  );
}

function Reschedule({ v, done }) {
  const [start, setStart] = useState("");
  const [slots] = useSlots({ type: v.type, consultant_id: v.consultant_id || undefined });
  const go = async (reason) => { try { await api.post(`/visits/${v.id}/reschedule`, { reason, start }); toast.success("Rescheduled — old slot freed"); done(); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="space-y-3 rounded-2xl border border-sand bg-white/60 p-3" data-testid="reschedule-panel">
      {slots ? <SlotPicker days={slots.days} value={start} onPick={(s) => setStart(s.start)} testid="reschedule-picker" /> : <div className="h-24 animate-pulse rounded-xl bg-paper-2" />}
      <Reason label="Reschedule" onSubmit={go} testid="reschedule" />
    </div>
  );
}

export function VisitPanel({ v, reload }) {
  const nav = useNavigate();
  const { user } = useAuth();
  const [mode, setMode] = useState(null);
  const [phone, setPhone] = useState(null);
  const [link, setLink] = useState(v.video_link || "");
  const act = async (path, body, msg) => { try { const { data } = await api.post(`/visits/${v.id}/${path}`, body); toast.success(msg); setMode(null); reload(); return data; } catch (e) { toast.error(errMsg(e)); return null; } };
  const checkIn = async () => { const d = await act("check-in", undefined, "Checked in — family ready for Present"); if (d?.family_id) nav(`/families/${d.family_id}?checkin=${v.id}`); };
  const started = new Date(v.start) <= new Date();
  return (
    <div className="glass space-y-3 rounded-3xl p-5" data-testid={`visit-panel-${v.id}`}>
      <div className="flex flex-wrap items-center gap-2"><span className="font-serif text-2xl text-forest" data-testid={`visit-when-${v.id}`}>{v.start_label.split(",")[0]} · {v.time_label}–{v.end_label}</span><Chip tone={TONE[v.status]} data-testid={`visit-status-${v.id}`}>{v.status}</Chip><Chip tone="soft">{v.type_label}</Chip></div>
      <div className="text-sm"><b data-testid={`visit-name-${v.id}`}>{v.name}</b>{v.demo && <DemoChip className="ml-1.5" testid={`visit-demo-${v.id}`} />} · <span className="font-mono" data-testid={`visit-phone-${v.id}`}>{phone || v.phone}</span>
        {v.phone_masked && !phone && ["Owner", "Front desk"].includes(user?.role) && <button type="button" onClick={async () => { try { setPhone((await api.post(`/visits/${v.id}/reveal`)).data.phone); } catch (e) { toast.error(errMsg(e)); } }} className="ml-2 font-semibold text-brass underline" data-testid={`visit-reveal-${v.id}`}>Show number</button>}</div>
      <div className="text-sm text-ink/65">{v.consultant_name || "No consultant yet"}{v.room_name ? ` · ${v.room_name}` : ""}{v.address ? ` · ${v.address}` : ""} · {v.ref}</div>
      {v.lead_id && <Link to={`/leads/${v.lead_id}`} className="text-sm font-semibold text-forest underline" data-testid={`visit-lead-${v.id}`}>Open lead</Link>}
      {v.type === "video" && ["Booked", "Waiting"].includes(v.status) && <div className="flex flex-wrap gap-2"><input value={link} onChange={(e) => setLink(e.target.value)} placeholder="https:// video-call link" aria-label="Video-call link" className={`${field} flex-1`} data-testid={`visit-link-${v.id}`} />
        <QuietButton onClick={async () => { try { await api.patch(`/visits/${v.id}/video-link`, { video_link: link }); toast.success("Link saved"); reload(); } catch (e) { toast.error(errMsg(e)); } }} data-testid={`visit-link-save-${v.id}`}>Save link</QuietButton></div>}
      {["Booked", "Waiting"].includes(v.status) && <div className="flex flex-wrap gap-2">
        <PrimaryButton onClick={checkIn} data-testid={`visit-checkin-${v.id}`}><LogIn className="h-4 w-4" />Check in</PrimaryButton>
        {v.status === "Booked" && <><QuietButton onClick={() => act("no-show", undefined, "Marked no-show")} disabled={!started} title={started ? "" : "Available once the visit time starts"} data-testid={`visit-noshow-${v.id}`}><UserX className="h-4 w-4" />No-show</QuietButton>
          <QuietButton onClick={() => setMode(mode === "re" ? null : "re")} data-testid={`visit-reschedule-${v.id}`}>Reschedule</QuietButton>
          <QuietButton onClick={() => setMode(mode === "cancel" ? null : "cancel")} className="text-red-800" data-testid={`visit-cancel-${v.id}`}>Cancel</QuietButton></>}
      </div>}
      {mode === "cancel" && <Reason label="Cancel visit" onSubmit={(reason) => act("cancel", { reason }, "Cancelled — slot freed")} testid="cancel" />}
      {mode === "re" && <Reschedule v={v} done={() => { setMode(null); reload(); }} />}
    </div>
  );
}

function WalkInForm({ branch, done }) {
  const [b, setB] = useState({ name: "", phone: "", society: "", flat: "" });
  const save = async () => { try { const { data } = await api.post("/visits/walk-in", { ...b, branch_id: branch }); toast.success(data.status === "Waiting" ? "Walk-in added — waiting for a free consultant" : `Walk-in with ${data.consultant_name}`); setB({ name: "", phone: "", society: "", flat: "" }); done(); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="glass grid gap-2 rounded-3xl p-4 sm:grid-cols-2 lg:grid-cols-5" data-testid="walkin-form">
      {[["name", "Name"], ["phone", "10-digit mobile"], ["society", "Society (optional)"], ["flat", "Flat (optional)"]].map(([k, ph]) => <input key={k} value={b[k]} onChange={(e) => setB({ ...b, [k]: e.target.value })} placeholder={ph} aria-label={ph} className={field} data-testid={`walkin-${k}`} />)}
      <PrimaryButton onClick={save} data-testid="walkin-save"><Plus className="h-4 w-4" />Add walk-in</PrimaryButton>
    </div>
  );
}

export function FrontDesk() {
  const [branch, setBranch] = useState("");
  const [d, setD] = useState(null);
  const load = useCallback(() => api.get("/visits-today", { params: { branch_id: branch || undefined } }).then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))), [branch]);
  useEffect(() => { load(); }, [load]);
  if (!d) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  return (
    <div className="space-y-6" data-testid="front-desk-today">
      <PageHead eyebrow={`Front desk · ${d.label}`} title="Today" testid="front-desk-title">
        <select value={d.branch.id} onChange={(e) => setBranch(e.target.value)} className={field} aria-label="Branch" data-testid="front-desk-branch">{d.branches.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}</select>
        <Link to="/visits/book"><QuietButton data-testid="front-desk-book-btn">Book a visit</QuietButton></Link>
      </PageHead>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">{Object.entries(d.counts).map(([k, n]) => <Stat key={k} label={k} value={n} testid={`today-count-${k.toLowerCase().replace(/ /g, "-")}`} />)}</div>
      <WalkInForm branch={d.branch.id} done={load} />
      <div className="space-y-3" data-testid="today-agenda">{d.visits.length ? d.visits.map((v) => <VisitPanel key={v.id} v={v} reload={load} />) : <div className="rounded-3xl border border-dashed border-sand p-8 text-center text-ink/55" data-testid="today-empty">No visits today yet.</div>}</div>
      {!!d.waitlist.length && <section data-testid="today-waitlist"><h2 className="display mb-2 text-2xl">Waitlist</h2>{d.waitlist.map((w) => <div key={w.id} className="text-sm">{w.name} · {w.type} · {w.status}</div>)}</section>}
    </div>
  );
}

function Grid({ d, onOpen }) {
  const H = 48;
  const hours = Array.from({ length: d.hours.to - d.hours.from }, (_, i) => d.hours.from + i);
  return (
    <div className="overflow-x-auto rounded-3xl border border-sand bg-white/70" data-testid="calendar-grid">
      <div className="grid" style={{ gridTemplateColumns: `56px repeat(${d.days.length}, minmax(${d.days.length > 1 ? 120 : 240}px, 1fr))`, minWidth: d.days.length > 1 ? 900 : 300 }}>
        <div />{d.days.map((x) => <div key={x.date} className={`border-b border-sand p-2 text-center text-xs font-semibold ${x.date === istDate() ? "text-[#1C6E9E]" : "text-ink/60"}`} data-testid={`cal-day-${x.date}`}>{x.label}</div>)}
        <div className="relative" style={{ height: hours.length * H }}>{hours.map((h, i) => <div key={h} className="absolute right-2 text-[10px] text-ink/45" style={{ top: i * H }}>{h > 12 ? h - 12 : h} {h >= 12 ? "PM" : "AM"}</div>)}</div>
        {d.days.map((x) => (
          <div key={x.date} className="relative border-l border-sand" style={{ height: hours.length * H }}>
            {hours.map((h, i) => <div key={h} className="absolute inset-x-0 border-t border-sand/60" style={{ top: i * H }} />)}
            {d.visits.filter((v) => v.date === x.date).map((v) => (
              <button key={v.id} type="button" onClick={() => onOpen(v)} data-testid={`cal-visit-${v.id}`}
                className={`absolute inset-x-1 overflow-hidden rounded-xl border px-2 py-1 text-left text-[11px] leading-tight ${v.status === "No-show" ? "border-red-200 bg-red-50" : v.status === "Checked in" ? "border-sky/50 bg-sky-tint" : "border-blush-edge bg-blush"}`}
                style={{ top: Math.max(0, Math.min(hours.length * H - 22, ((v.minute - d.hours.from * 60) / 60) * H)), height: Math.max(22, (v.duration / 60) * H - 2) }}>
                <b>{v.time_label}</b> {v.name}{v.demo && <DemoChip className="ml-1" testid={`cal-demo-${v.id}`} />}<div className="truncate text-ink/60">{v.type_label}{v.consultant_name ? ` · ${v.consultant_name}` : ""}{v.room_name ? ` · ${v.room_name}` : ""}</div>
              </button>))}
          </div>))}
      </div>
    </div>
  );
}

export function VisitCalendar() {
  const [sp, setSp] = useSearchParams();
  const [view, setView] = useState("week");
  const [start, setStart] = useState(sp.get("start") || istDate());
  const [cid, setCid] = useState("");
  const [d, setD] = useState(null);
  const [open, setOpen] = useState(null);
  const want = sp.get("visit");
  const load = useCallback(() => api.get("/visits-calendar", { params: { view, start, consultant_id: cid || undefined } }).then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))), [view, start, cid]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { if (want) api.get(`/visits/${want}`).then((r) => setOpen(r.data)).catch(() => {}); }, [want]);
  const refresh = () => { load(); if (open) api.get(`/visits/${open.id}`).then((r) => { setOpen(r.data); if (d && !d.days.some((x) => x.date === r.data.date)) setStart(r.data.date); }).catch(() => setOpen(null)); };
  const go = (iso) => { setStart(iso); setOpen(null); if (want) setSp({}, { replace: true }); };
  const step = view === "week" ? 7 : 1;
  return (
    <div className="space-y-6" data-testid="visit-calendar">
      <PageHead eyebrow="Visits · IST" title={d?.mine ? "My calendar" : "Visit calendar"} testid="calendar-title"><Link to="/visits/book"><QuietButton data-testid="calendar-book-btn">Book a visit</QuietButton></Link></PageHead>
      <div className="flex flex-wrap items-center gap-2">
        <Segmented options={[{ value: "day", label: "Day" }, { value: "week", label: "Week" }]} value={view} onChange={setView} testid="calendar-view" />
        <QuietButton onClick={() => go(shift(start, -step))} aria-label="Previous" data-testid="calendar-prev"><ChevronLeft className="h-4 w-4" /></QuietButton>
        <QuietButton onClick={() => go(istDate())} data-testid="calendar-today">Today</QuietButton>
        <QuietButton onClick={() => go(shift(start, step))} aria-label="Next" data-testid="calendar-next"><ChevronRight className="h-4 w-4" /></QuietButton>
        {d && !d.mine && <select value={cid} onChange={(e) => setCid(e.target.value)} className={field} aria-label="Consultant" data-testid="calendar-consultant"><option value="">All consultants</option>{d.consultants.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>}
      </div>
      {d ? <Grid d={d} onOpen={setOpen} /> : <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />}
      {open && <VisitPanel key={`${open.id}-${open.status}-${open.start}`} v={open} reload={refresh} />}
    </div>
  );
}

export function Utilisation() {
  const [d, setD] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api.get("/visits-utilisation").then((r) => setD(r.data)).catch((e) => setError(errMsg(e))); }, []);
  if (error) return <div className="rounded-2xl border border-red-200 bg-red-50 p-5 text-red-800" data-testid="utilisation-error">{error}</div>;
  if (!d) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const table = (rows, testid) => (
    <div className="overflow-x-auto rounded-3xl border border-sand bg-white/70"><table className="w-full min-w-[640px] text-sm" data-testid={testid}>
      <thead className="bg-paper-2 text-left text-[11px] uppercase tracking-[0.14em] text-ink/55"><tr>{["Name", "Branch", "Available h", "Booked h", "Utilisation", "Visits", "No-show rate"].map((h) => <th key={h} className="p-3">{h}</th>)}</tr></thead>
      <tbody>{rows.map((r) => <tr key={r.id} className="border-t border-sand" data-testid={`${testid}-${r.id}`}><td className="p-3 font-semibold">{r.name}</td><td className="p-3">{r.branch}</td><td className="p-3">{r.available_hours}</td><td className="p-3">{r.booked_hours}</td><td className="p-3">{r.utilisation_pct}%</td><td className="p-3">{r.visits}</td><td className="p-3">{r.no_show_rate_pct}%</td></tr>)}</tbody>
    </table></div>
  );
  return (
    <div className="space-y-6" data-testid="utilisation-page">
      <PageHead eyebrow={`Visits · ${d.start} to ${d.end}`} title="Utilisation" testid="utilisation-title" />
      <h2 className="display text-2xl">Consultants</h2>{table(d.consultants, "util-consultants")}
      <h2 className="display text-2xl">Meeting rooms</h2>{table(d.rooms, "util-rooms")}
    </div>
  );
}
