import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { pget, useSite } from "./SiteShell";

const sel = "h-12 w-full min-w-0 rounded-2xl border border-[#E6DED2] bg-white/90 px-3 text-base text-ink focus:outline-none focus:ring-2 focus:ring-[#7CC6E8]";

export function FindFlat({ society: fixed }) {
  const { t } = useSite();
  const nav = useNavigate();
  const [socs, setSocs] = useState([]);
  const [f, setF] = useState({ society: fixed || "", tower: "", number: "" });
  const [miss, setMiss] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { pget("/public/societies").then((r) => setSocs(r.societies)).catch(() => setSocs([])); }, []);
  const s = socs.find((x) => x.slug === f.society);
  const go = async (e, number = f.number) => {
    e?.preventDefault();
    setMiss(null); setErr("");
    if (!f.society || !f.tower || !number.trim()) { setErr(t("find_missing")); return; }
    setBusy(true);
    try { const r = await pget(`/public/flat-lookup?society=${f.society}&tower=${encodeURIComponent(f.tower)}&number=${encodeURIComponent(number.trim())}`); nav(r.path); }
    catch (x) { if (x.body?.error?.code === "flat_not_found") setMiss(x.body.error.fields || []); else setErr(x.message); }
    finally { setBusy(false); }
  };
  return <form onSubmit={go} className="grid gap-3 md:grid-cols-[1.3fr_1fr_1fr_auto]" data-testid="find-flat-form" noValidate>
    <label className="grid gap-1 text-sm font-medium text-ink/75">{t("society")}
      <select className={sel} value={f.society} onChange={(e) => setF({ society: e.target.value, tower: "", number: f.number })} disabled={!!fixed} data-testid="find-society-select">
        <option value="">{t("choose")}</option>{socs.map((x) => <option key={x.slug} value={x.slug}>{x.name} · {x.city}</option>)}</select></label>
    <label className="grid gap-1 text-sm font-medium text-ink/75">{t("tower")}
      <select className={sel} value={f.tower} onChange={(e) => setF({ ...f, tower: e.target.value })} disabled={!s} data-testid="find-tower-select">
        <option value="">{t("choose")}</option>{(s?.towers || []).map((x) => <option key={x.code} value={x.code}>{x.name} ({x.code})</option>)}</select></label>
    <label className="grid gap-1 text-sm font-medium text-ink/75">{t("flat_no")}
      <input className={sel} inputMode="numeric" value={f.number} onChange={(e) => setF({ ...f, number: e.target.value })} placeholder="1102" maxLength={10} data-testid="find-number-input" /></label>
    <button type="submit" disabled={busy} className="droplet-pill min-h-[48px] self-end rounded-full px-6 text-sm font-semibold disabled:opacity-60" data-testid="find-submit-btn">{t("find")}</button>
    {miss && <div className="rounded-2xl bg-[#FCE8EE]/70 p-4 text-sm md:col-span-4" role="alert" data-testid="flat-not-found"><p className="font-semibold text-[#6B1F2A]">{t("not_found_flat")}</p>
      {miss.length > 0 && <p className="mt-2 flex flex-wrap items-center gap-2">{t("nearest")}: {miss.map((n) => <button key={n} type="button" onClick={(e) => { setF({ ...f, number: n }); go(e, n); }} className="min-h-[40px] rounded-full bg-white px-4 font-semibold text-[#1C6E9E]" data-testid={`nearest-${n}`}>{n}</button>)}</p>}</div>}
    {err && <p className="text-sm text-red-700 md:col-span-4" role="alert" data-testid="find-error">{err}</p>}
    {!fixed && socs.length > 0 && <p className="text-sm text-ink/60 md:col-span-4">{socs.map((x, i) => <span key={x.slug}>{i > 0 && " · "}<Link to={`/homes/${x.slug}`} className="font-semibold text-[#1C6E9E] underline-offset-4 hover:underline" data-testid={`society-link-${x.slug}`}>{x.name}</Link></span>)}</p>}
  </form>;
}
