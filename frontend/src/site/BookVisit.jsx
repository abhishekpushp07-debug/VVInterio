import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { CalendarCheck2, Clock3 } from "lucide-react";
import { pget, ppost, useSite } from "./SiteShell";
import { Eyebrow, H1, H2 } from "./Home";
import { SlotPicker } from "../components/SlotPicker";

const inp = "h-12 w-full min-w-0 rounded-2xl border border-[#E6DED2] bg-white/90 px-3 text-base focus:outline-none focus:ring-2 focus:ring-[#7CC6E8]";
const TYPES = ["showroom", "site", "video"];

function useCountdown(until) {
  const [left, setLeft] = useState(0);
  useEffect(() => {
    if (!until) return undefined;
    const tick = () => setLeft(Math.max(0, Math.round((new Date(until) - Date.now()) / 1000)));
    tick();
    const i = setInterval(tick, 1000);
    return () => clearInterval(i);
  }, [until]);
  return `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
}

function Done({ d, t }) {
  return (
    <div className="glass rounded-[28px] p-6 sm:p-8" role="status" data-testid="booking-confirmation">
      <CalendarCheck2 className="h-8 w-8 text-[#17628D]" />
      <p className="mt-3 font-serif text-3xl text-[#6B1F2A] sm:text-4xl" data-testid="booking-confirmed-title">{t("booked")}</p>
      <p className="mt-3 text-lg font-semibold" data-testid="booking-time">{d.start_label}</p>
      <p className="mt-1 text-ink/75" data-testid="booking-type">{d.type_label} · {d.minutes} {t("minutes")} · {d.branch.name}</p>
      <p className="mt-4 text-sm text-ink/65">{t("booked_ref")}: <b className="font-mono" data-testid="booking-ref">{d.ref}</b></p>
      <p className="mt-2 text-sm text-ink/65">{t("booked_note")}</p>
      <Link to="/" className="mt-6 inline-flex min-h-[44px] items-center font-semibold text-[#17628D]">{t("home")}</Link>
    </div>
  );
}

export default function BookVisit() {
  const { t } = useSite();
  const [sp] = useSearchParams();
  const [type, setType] = useState(TYPES.includes(sp.get("type")) ? sp.get("type") : null);
  const [opts, setOpts] = useState(null);
  const [slots, setSlots] = useState(null);
  const [hold, setHold] = useState(null);
  const [f, setF] = useState({ name: "", phone: "", society: sp.get("society") || "", flat: sp.get("flat") || "", website: "" });
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(null);
  const [wait, setWait] = useState(null);
  const left = useCountdown(hold?.hold_until);
  useEffect(() => { pget("/public/visits/options").then(setOpts).catch(() => setErr(t("error"))); }, [t]);
  const load = useCallback(() => type && pget(`/public/visits/slots?type=${type}`).then(setSlots).catch(() => setErr(t("error"))), [type, t]);
  useEffect(() => { setSlots(null); setHold(null); load(); }, [load]);
  const pick = async (s) => {
    setErr(""); setBusy(true);
    try { setHold({ ...(await ppost("/public/visits/hold", { type, start: s.start })), start: s.start }); }
    catch (x) { setErr(x.message); setHold(null); load(); } finally { setBusy(false); }
  };
  const confirm = async (e) => {
    e.preventDefault();
    const d = f.phone.replace(/\D/g, "").replace(/^91(?=\d{10}$)/, "").replace(/^0(?=\d{10}$)/, "");
    if (f.name.trim().length < 2) { setErr(t("name_needed")); return; }
    if (!/^[6-9]\d{9}$/.test(d)) { setErr("Enter a 10-digit mobile number"); return; }
    setBusy(true); setErr("");
    try { setDone(await ppost("/public/visits/confirm", { hold_id: hold.hold_id, ...f, estimate_token: sp.get("estimate") || null, referral_code: sessionStorage.getItem("vv_ref") || "", family_page: sp.get("fp") || "", look: sp.get("look") || "" })); }
    catch (x) { setErr(x.message); if (x.status === 409) { setHold(null); load(); } } finally { setBusy(false); }
  };
  const joinWait = async () => {
    setBusy(true); setErr("");
    try { setDone({ waitlist: (await ppost("/public/visits/waitlist", { type, date: wait, name: f.name, phone: f.phone, society: f.society, flat: f.flat })).message }); }
    catch (x) { setErr(x.message); } finally { setBusy(false); }
  };
  const on = (k) => (e) => setF({ ...f, [k]: e.target.value });
  if (done?.waitlist) return <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6"><div className="glass rounded-[28px] p-6 font-serif text-2xl text-[#6B1F2A]" role="status" data-testid="waitlist-confirmation">{done.waitlist}</div></div>;
  if (done) return <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6"><Done d={done} t={t} /></div>;
  const mins = (k) => opts?.types.find((x) => x.key === k)?.minutes;
  return (
    <div className="mx-auto max-w-5xl space-y-10 px-4 py-10 sm:px-6" data-testid="book-visit-page">
      <div><Eyebrow>{[f.society, f.flat].filter(Boolean).join(" · ") || "VV Interio"}</Eyebrow><div className="mt-3"><H1 testid="book-visit-title">{t("book_title")}</H1></div><p className="mt-4 max-w-2xl text-base text-ink/75">{t("book_sub")}</p></div>
      <section className="space-y-4" data-testid="book-step-type"><H2>{t("pick_type")}</H2>
        <div className="grid gap-3 sm:grid-cols-3">{TYPES.map((k) => (
          <button key={k} type="button" onClick={() => setType(k)} aria-pressed={type === k} data-testid={`book-type-${k}`}
            className={`min-h-[72px] rounded-2xl border px-4 text-left transition-colors ${type === k ? "border-[#6B1F2A] bg-white text-[#6B1F2A]" : "border-[#E6DED2] bg-white/70 hover:bg-white"}`}>
            <span className="block font-semibold">{t(k)}</span>{mins(k) && <span className="text-sm text-ink/60">{mins(k)} {t("minutes")}</span>}</button>))}</div>
      </section>
      {type && <section className="space-y-4" data-testid="book-step-time"><H2>{t("pick_time")}</H2>
        {slots ? <SlotPicker days={slots.days} value={hold?.start} onPick={pick} onWaitlist={setWait} labels={{ full: t("full_day"), waitlist: t("join_waitlist"), tz: t("tz") }} /> : <div className="h-40 animate-pulse rounded-2xl bg-white/60" />}
      </section>}
      {(hold || wait) && <form onSubmit={confirm} className="glass grid gap-4 rounded-[28px] p-5 sm:grid-cols-2 sm:p-8" noValidate data-testid="book-step-details">
        <div className="sm:col-span-2"><H2>{t("your_details")}</H2>
          {hold && <p className="mt-2 inline-flex items-center gap-2 rounded-full bg-[#EAF5FB] px-4 py-2 text-sm font-semibold text-[#17628D]" data-testid="hold-banner"><Clock3 className="h-4 w-4" />{hold.start_label} · {t("held")} {left}</p>}</div>
        <label className="grid gap-1 text-sm font-medium text-ink/75">{t("name")}<input className={inp} value={f.name} onChange={on("name")} autoComplete="name" data-testid="book-name" /></label>
        <label className="grid gap-1 text-sm font-medium text-ink/75">{t("phone")}<input className={inp} value={f.phone} onChange={on("phone")} inputMode="tel" autoComplete="tel" data-testid="book-phone" /></label>
        <label className="grid gap-1 text-sm font-medium text-ink/75">{t("society")}<input className={inp} value={f.society} onChange={on("society")} data-testid="book-society" /></label>
        <label className="grid gap-1 text-sm font-medium text-ink/75">{t("flat")}<input className={inp} value={f.flat} onChange={on("flat")} data-testid="book-flat" /></label>
        <input type="text" name="website" value={f.website} onChange={on("website")} tabIndex={-1} autoComplete="off" aria-hidden="true" className="absolute -left-[9999px] h-0 w-0 opacity-0" />
        {hold ? <button type="submit" disabled={busy} className="droplet-pill min-h-[52px] rounded-full px-8 text-base font-semibold disabled:opacity-60 sm:w-fit" data-testid="book-confirm-btn">{t("confirm_visit")}</button>
          : <button type="button" onClick={joinWait} disabled={busy} className="droplet-pill min-h-[52px] rounded-full px-8 text-base font-semibold disabled:opacity-60 sm:w-fit" data-testid="waitlist-submit-btn">{t("join_waitlist")}</button>}
      </form>}
      {err && <p className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 font-semibold text-red-800" role="alert" data-testid="book-error">{err}</p>}
    </div>
  );
}
