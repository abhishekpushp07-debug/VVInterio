import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { CheckCircle2, Download, History } from "lucide-react";
import { api, errWithRef } from "../lib/api";
import { src } from "./cards/Card";
import { SafeImg } from "../components/SafeImg";

// PRE5 — Choose items as the review hub: Whole home once on top, then every space in model order (Look → Pattern → categories → other picks).
export const backKey = (sid) => `pre5.back.${sid}`;
const CHIP = { picked: ["♥", "bg-white/90 text-[#A2384B]"], default: ["Default", "bg-white/90 text-ink/70"], missing: ["Not chosen", "bg-[#A2384B] text-white"] };

export async function downloadVersion(sid, n, name) {
  const r = await api.get(`/card1/${sid}/versions/${n}/pdf`, { responseType: "blob" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(r.data); a.download = `${name || "Your selections"} v${n}.pdf`; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}

export const HUB_EVENT = "meet3:hub";  // MEET3: a Confirm, Keep / Rejected or its Undo → every hub (Heart, Summary) reloads its version state
export const hubChanged = () => window.dispatchEvent(new Event(HUB_EVENT));

export function useHub(sid) {
  const [d, setD] = useState(null);
  const load = useCallback(() => api.get(`/card1/${sid}/hub`).then((r) => setD(r.data)).catch((e) => setD({ error: errWithRef(e, "Couldn't load Confirm") })), [sid]);  // CONF2: 502/504 without a Ref still says what to do
  useEffect(() => { load(); const on = () => load(); window.addEventListener(HUB_EVENT, on); return () => window.removeEventListener(HUB_EVENT, on); }, [load]);
  return { d, setD, load };
}

const pdfFlag = { p: null };
export const pdfInMeeting = () => (pdfFlag.p ||= api.get("/meet3/settings").then((r) => r.data.pdf_in_meeting).catch(() => false));  // MEET3 switch, default OFF
export function usePdfOn() {
  const [on, setOn] = useState(false);
  useEffect(() => { pdfInMeeting().then(setOn); }, []);
  return on;
}
export async function confirmNow(sid) {  // MEET3: Heart Confirm and Summary's Final confirmation — the same freeze, no PDF
  const r = await api.post(`/card1/${sid}/confirm`, { anyway: true });
  hubChanged();
  return r;
}

// CONF2: ONE confirm control for Heart (header + bottom) and Summary — never hidden, never silently disabled
export function ConfirmControl({ sid, hub, load, onConfirmed, onLinkFlat, size = "md", testid }) {
  const [sheet, setSheet] = useState(false);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);
  const big = size === "lg";
  const btn = `${big ? "min-h-[56px] px-9 text-base" : "min-h-[44px] px-5 text-sm"} rounded-full bg-ink font-semibold text-white transition-opacity disabled:opacity-50`;
  const line = (t, tone = "text-ink/60") => <span className={`text-sm ${tone}`} role="status" data-testid={`${testid}-status`}>{t}</span>;  // testids: <testid> = the button
  const go = async () => {
    setBusy(true); setMsg(null);
    try { const r = await confirmNow(sid); onConfirmed?.(r.data); setSheet(false); setMsg({ ok: r.data.confirm_note || `Confirmed · version ${r.data.version.n}` }); toast.success(r.data.confirm_note || `v${r.data.version.n} confirmed`); }
    catch (e) { setSheet(false); setMsg({ err: errWithRef(e, "Couldn't confirm") }); if (e?.response?.status === 409) load?.(); }
    finally { setBusy(false); }
  };
  const wrap = (kids) => <div className={`flex flex-wrap items-center gap-3 ${big ? "justify-center" : ""}`} data-testid={`${testid}-row`}>{kids}</div>;
  if (!hub) return wrap(<button type="button" disabled className={btn} data-testid={testid}>Checking…</button>);
  if (hub.error) return wrap(<>{line(hub.error.startsWith("Couldn't load Confirm") ? hub.error : `Couldn't load Confirm — ${hub.error}`, "text-[#A2384B]")}<button type="button" onClick={() => load?.()} className={btn} data-testid={`${testid}-retry`}>Retry</button></>);
  if (hub.no_flat) return wrap(<>{line(hub.reason || "Link the family's flat to this meeting to confirm")}
    {onLinkFlat ? <button type="button" onClick={onLinkFlat} className={btn} data-testid={`${testid}-link-flat`}>Bring the flat</button>
      : <a href={hub.family_id ? `/families/${hub.family_id}` : "/families"} className={`${btn} inline-flex items-center`} data-testid={`${testid}-link-flat`}>Link flat</a>}</>);
  const done = hub.version && !hub.version.changed;
  return wrap(<>
    <button type="button" onClick={() => setSheet(true)} disabled={busy || done} className={`${btn} ${done || !big ? "" : "meet3-glow"}`} data-testid={testid}>
      {busy ? "Confirming…" : done ? `Confirmed · version ${hub.version.n}` : hub.version ? `Confirm · version ${hub.version.n + 1}` : "Confirm"}</button>
    {done && !msg && line("Nothing new to confirm")}
    {msg?.ok && line(msg.ok, "text-[#1E5B2E]")}
    {msg?.err && <>{line(msg.err, "text-[#A2384B]")}<button type="button" onClick={go} className="min-h-[44px] rounded-full border border-ink/25 px-4 text-sm font-semibold" data-testid={`${testid}-retry`}>Retry</button></>}
    {sheet && <ConfirmSheet d={hub} busy={busy} onConfirm={go} onClose={() => setSheet(false)} />}</>);
}

// CONF2: a meeting with no flat — Confirm still shows the plain reason and the in-meeting "Bring the flat" action
export function NoFlatConfirm({ sid, chapter }) {
  const { d, setD, load } = useHub(sid);
  const bring = () => { const g = document.getElementById("link-flat-gate"); g?.scrollIntoView({ block: "center" }); g?.querySelector("button, [role=switch], input")?.focus(); };
  const one = (testid, size) => <ConfirmControl sid={sid} hub={d} load={load} onConfirmed={setD} onLinkFlat={bring} size={size} testid={testid} />;
  return <div className="space-y-5" data-testid="no-flat-confirm">
    {one(chapter === "review" ? "summary-final-confirm" : "hub-confirm")}
    <p className="text-sm text-ink/60" data-testid="no-flat-hearts">No hearts saved yet — hearts are kept with the flat, so bring the flat first and then tap ♥ on anything they love.</p>
    {chapter === "customise" && one("hub-confirm-bottom", "lg")}
  </div>;
}

export function FinalConfirm({ sid }) {
  const { d, setD, load } = useHub(sid);
  return <div className="pt-4" data-testid="summary-final-row"><ConfirmControl sid={sid} hub={d} load={load} onConfirmed={setD} size="lg" testid="summary-final-confirm" /></div>;
}

export function Badge({ v }) {
  if (!v) return null;
  return <span className={`inline-flex min-h-[32px] items-center gap-1.5 rounded-full px-3 text-xs font-semibold ${v.changed ? "bg-[#F4E3C7] text-[#7A4B0B]" : "bg-[#DDEBDD] text-[#1E5B2E]"}`} data-testid="hub-version-badge">
    <CheckCircle2 className="h-3.5 w-3.5" />{v.changed ? `Changed since v${v.n}` : `v${v.n} confirmed`}</span>;
}

function Tile({ it, name, onOptions, testid }) {
  const [chip, cls] = CHIP[it.state];
  const img = it.asset_id ? src(`/api/media/${it.asset_id}/card`) : src(it.img);
  return <figure className="group w-full" data-testid={testid}>
    <div className="relative aspect-[4/3] overflow-hidden rounded-2xl bg-[#EFE9E0]">
      {img && it.state !== "missing" ? <SafeImg src={img} alt={it.title} title={it.title} className="h-full w-full object-contain p-1.5" />
        : <div className="grid h-full place-items-center text-xs text-ink/40">{it.state === "missing" ? "Nothing yet" : ""}</div>}
      <span className={`absolute left-2 top-2 rounded-full px-2.5 py-0.5 text-[11px] font-semibold shadow-sm ${cls}`} data-testid={`${testid}-chip`}>{chip}</span>
    </div>
    <figcaption className="mt-1.5 space-y-0.5">
      <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-ink/40">{name}</p>
      <p className="line-clamp-1 text-sm font-medium text-ink" data-testid={`${testid}-title`}>{it.state === "missing" ? "Not chosen" : it.title}</p>
      {it.label && it.label !== "Default" && <p className="line-clamp-1 text-xs text-ink/55" data-testid={`${testid}-label`}>{it.label}</p>}
      {it.colours?.length > 0 && <span className="flex gap-1 pt-0.5" data-testid={`${testid}-colours`}>{it.colours.map((c, i) => <span key={`${c}${i}`} className="h-3.5 w-3.5 rounded-full ring-1 ring-black/10" style={{ background: c }} />)}</span>}
      {onOptions && <button type="button" onClick={onOptions} className="min-h-[44px] text-xs font-semibold text-[#17628D] underline-offset-4 hover:underline" data-testid={`${testid}-options`}>Options</button>}
    </figcaption>
  </figure>;
}

function Space({ sp, go, tv }) {
  const t = (k) => `hub-${sp.id}-${k}`;
  return <section id={`hub-space-${sp.id}`} className="scroll-mt-24 space-y-3" data-testid={`hub-space-${sp.id}`}>
    <div className="flex items-baseline justify-between gap-3"><h3 className="font-serif text-2xl text-ink sm:text-3xl">{sp.name}</h3>{sp.size && <span className="text-xs text-ink/45">{sp.size}</span>}</div>
    <div className="grid grid-cols-2 gap-x-3 gap-y-4 sm:grid-cols-4 lg:grid-cols-6">
      {sp.looks.map((it, i) => <Tile key={`l${i}`} it={it} name="Look" testid={t(`look-${i}`)} />)}
      <Tile it={sp.pattern} name="Pattern" testid={t("pattern")} onOptions={!tv && (() => go("pattern", sp.id))} />
      {sp.categories.flatMap((c) => (c.items.length ? c.items : [{ state: "missing", title: c.name }]).map((it, i) =>
        <Tile key={`${c.id}${i}`} it={it} name={c.name} testid={t(`cat-${c.id}-${i}`)} onOptions={!tv && i === 0 && (() => go("specific", sp.id, c.id))} />))}
      {sp.extras.map((it, i) => <Tile key={`x${i}`} it={it} name={it.category || "Also loved"} testid={t(`extra-${i}`)} />)}
      {(sp.homes || []).map((it, i) => <Tile key={`h${i}`} it={it} name="Home design" testid={t(`home-${i}`)} />)}
    </div>
  </section>;
}

export function ConfirmSheet({ d, busy, onConfirm, onClose }) {
  return <div className="fixed inset-0 z-50 flex items-end justify-center bg-ink/40 p-0 backdrop-blur-sm sm:items-center sm:p-6" onClick={onClose} data-testid="hub-confirm-sheet">
    <div className="w-full max-w-md space-y-4 rounded-t-3xl bg-[#F7F3EC] p-6 sm:rounded-3xl" onClick={(e) => e.stopPropagation()}>
      <p className="font-serif text-2xl text-ink">{d.n_missing ? `${d.n_missing} still to choose` : "Confirm these choices?"}</p>
      {d.n_missing > 0 && <ul className="space-y-1 text-sm text-ink/70" data-testid="hub-confirm-missing">{d.missing.map((m) => <li key={`${m.space_id}-${m.category_id}`}>{m.space} · {m.category}</li>)}</ul>}
      {d.book_leaves_out?.length > 0 && <p className="rounded-2xl bg-[#F1E4D8] px-3 py-2 text-sm text-ink" data-testid="hub-confirm-leaves-out">This version will leave out: {d.book_leaves_out.join(", ")}</p>}
      <p className="text-xs text-ink/50">This saves version {(d.version?.n || 0) + 1} — their choices are frozen as they are now.</p>
      <div className="flex flex-wrap gap-2">
        <button type="button" disabled={busy} onClick={onConfirm} className="min-h-[44px] rounded-full bg-ink px-5 text-sm font-semibold text-white disabled:opacity-60" data-testid="hub-confirm-anyway">
          {busy ? "Confirming…" : d.n_missing ? "Confirm anyway" : "Confirm"}</button>
        <button type="button" onClick={onClose} className="min-h-[44px] rounded-full border border-ink/20 px-5 text-sm font-semibold text-ink" data-testid="hub-keep-choosing">Keep choosing</button>
      </div></div></div>;
}

export function Versions({ sid, d, name }) {
  const [open, setOpen] = useState(false);
  const pdf = usePdfOn();
  if (!pdf || !d.versions?.length) return null;
  return <div className="relative">
    <button type="button" onClick={() => setOpen(!open)} className="inline-flex min-h-[44px] items-center gap-1.5 rounded-full border border-ink/15 px-4 text-sm text-ink/75" data-testid="hub-versions-btn"><History className="h-4 w-4" />Versions</button>
    {open && <ul className="absolute right-0 z-20 mt-2 w-64 space-y-1 rounded-2xl bg-white p-2 shadow-xl" data-testid="hub-versions">{d.versions.map((v) => <li key={v.n}>
      <button type="button" onClick={() => downloadVersion(sid, v.n, name).catch(() => toast.error("Couldn't download — try again"))} className="flex min-h-[44px] w-full items-center justify-between rounded-xl px-3 text-left text-sm hover:bg-paper-2" data-testid={`hub-version-${v.n}`}>
        <span>v{v.n} · {new Date(v.at).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}</span><Download className="h-4 w-4 text-ink/50" /></button></li>)}</ul>}
  </div>;
}

export function ChooseHub({ sid, patch, fallback }) {
  const { d, setD } = useHub(sid);
  const [sheet, setSheet] = useState(false);
  const [busy, setBusy] = useState(false);
  const pdf = usePdfOn();
  useEffect(() => {  // REQ-1930: back from Inspiration lands on the same space
    const b = d?.spaces && JSON.parse(sessionStorage.getItem(backKey(sid)) || "null");
    if (!b) return;
    sessionStorage.removeItem(backKey(sid));
    requestAnimationFrame(() => document.getElementById(`hub-space-${b.space}`)?.scrollIntoView({ block: "start" }));
  }, [d?.spaces, sid]);
  if (!d) return <div className="mt-8 space-y-4" data-testid="hub-loading">{[0, 1, 2].map((i) => <div key={i} className="h-40 animate-pulse rounded-3xl bg-paper-2" />)}</div>;
  if (d.error) return <p className="mt-8 text-sm text-ink/60" data-testid="hub-error">{d.error}</p>;
  if (!d.vv) return fallback;
  const go = (sub, space, cat) => { sessionStorage.setItem(backKey(sid), JSON.stringify({ space, cat })); patch({ chapter: "inspiration", sub, focus: { p3_space: space } }); };
  const confirm = async () => {
    setBusy(true);
    try { const r = await confirmNow(sid); setD(r.data); setSheet(false); toast.success(r.data.confirm_note || `v${r.data.version.n} confirmed`); if (r.data.confirm_note) toast.warning(r.data.confirm_note, { duration: 15000 }); } catch (e) { toast.error(errWithRef(e, "Couldn't confirm"), { duration: 15000 }); } finally { setBusy(false); }
  };
  return <main className="mt-8 space-y-10" data-testid="hub">
    <header className="flex flex-wrap items-end justify-between gap-4">
      <div className="space-y-2"><div className="flex flex-wrap items-center gap-2"><h2 className="font-serif text-4xl text-ink sm:text-5xl">Choose items</h2><Badge v={d.version} /></div>
        <p className="text-sm text-ink/60" data-testid="hub-missing">{d.n_missing ? <><b className="font-semibold text-[#A2384B]">{d.n_missing} to choose</b> · {d.missing.map((m) => `${m.category} (${m.space})`).join(", ")}</> : "Everything has a pick or a default"}</p></div>
      <div className="flex flex-wrap items-center gap-2">
        <Versions sid={sid} d={d} />
        {pdf && d.version && <button type="button" onClick={() => downloadVersion(sid, d.version.n).catch(() => toast.error("Couldn't download — try again"))} className="inline-flex min-h-[44px] items-center gap-2 rounded-full border border-ink/20 px-4 text-sm font-semibold text-ink" data-testid="hub-download">
          <Download className="h-4 w-4" />Download book (PDF)</button>}
        <button type="button" onClick={() => setSheet(true)} disabled={d.version && !d.version.changed} className="min-h-[44px] rounded-full bg-ink px-5 text-sm font-semibold text-white disabled:opacity-40" data-testid="hub-confirm">
          {d.version ? (d.version.changed ? `Confirm v${d.version.n + 1}` : "Confirmed") : "Confirm"}</button>
      </div></header>
    {d.whole.length > 0 && <section className="space-y-3" data-testid="hub-whole"><h3 className="font-serif text-2xl text-ink">Whole home</h3>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6">{d.whole.map((it, i) => <Tile key={i} it={it} name="Whole home" testid={`hub-whole-${i}`} />)}</div></section>}
    {d.spaces.map((sp) => <Space key={sp.id} sp={sp} go={go} />)}
    {sheet && <ConfirmSheet d={d} busy={busy} onConfirm={confirm} onClose={() => setSheet(false)} />}
  </main>;
}

export { Space as HubSpace };
