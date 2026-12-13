import { useState } from "react";
import { CheckCircle2 } from "lucide-react";
import { ppost, useSite } from "./SiteShell";
import { H2 } from "./Home";

const inp = "h-12 w-full min-w-0 rounded-2xl border border-[#E6DED2] bg-white/90 px-3 text-base focus:outline-none focus:ring-2 focus:ring-[#7CC6E8]";

export function Enquiry({ society = "", flat = "" }) {
  const { t } = useSite();
  const [f, setF] = useState({ name: "", phone: "", society, flat, visit_type: "showroom", message: "", website: "" });
  const [err, setErr] = useState({});
  const [done, setDone] = useState("");
  const [busy, setBusy] = useState(false);
  const on = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const send = async (e) => {
    e.preventDefault();
    const d = f.phone.replace(/\D/g, "").replace(/^91(?=\d{10}$)/, "").replace(/^0(?=\d{10}$)/, "");
    if (!/^[6-9]\d{9}$/.test(d)) { setErr({ phone: "Enter a 10-digit mobile number" }); return; }
    setBusy(true); setErr({});
    try { setDone((await ppost("/public/enquiry", { ...f, referral_code: sessionStorage.getItem("vv_ref") || "" })).message); }
    catch (x) { setErr({ [(x.body?.error?.fields || ["form"])[0]]: x.message }); }
    finally { setBusy(false); }
  };
  if (done) return <div className="glass flex items-start gap-3 rounded-[28px] p-6 sm:p-8" role="status" data-testid="enquiry-success"><CheckCircle2 className="mt-1 h-6 w-6 shrink-0 text-[#1C6E9E]" /><p className="font-serif text-2xl text-[#6B1F2A]">{done}</p></div>;
  return <form onSubmit={send} className="glass grid gap-4 rounded-[28px] p-5 sm:grid-cols-2 sm:p-8" noValidate data-testid="enquiry-form">
    <div className="sm:col-span-2"><H2>{t("enquiry")}</H2></div>
    <label className="grid gap-1 text-sm font-medium text-ink/75">{t("name")}<input className={inp} value={f.name} onChange={on("name")} autoComplete="name" required data-testid="enquiry-name" />{err.name && <span className="text-red-700" data-testid="enquiry-name-error">{err.name}</span>}</label>
    <label className="grid gap-1 text-sm font-medium text-ink/75">{t("phone")}<input className={inp} value={f.phone} onChange={on("phone")} inputMode="tel" autoComplete="tel" aria-invalid={!!err.phone} data-testid="enquiry-phone" />{err.phone && <span className="text-red-700" role="alert" data-testid="enquiry-phone-error">{err.phone}</span>}</label>
    <label className="grid gap-1 text-sm font-medium text-ink/75">{t("society")}<input className={inp} value={f.society} onChange={on("society")} data-testid="enquiry-society" /></label>
    <label className="grid gap-1 text-sm font-medium text-ink/75">{t("flat")}<input className={inp} value={f.flat} onChange={on("flat")} data-testid="enquiry-flat" /></label>
    <fieldset className="grid gap-2 sm:col-span-2"><legend className="text-sm font-medium text-ink/75">{t("visit_type")}</legend><div className="flex flex-wrap gap-2">{["showroom", "site", "video"].map((v) => <label key={v} className={`inline-flex min-h-[44px] cursor-pointer items-center rounded-full border px-4 text-sm font-semibold ${f.visit_type === v ? "border-[#6B1F2A] bg-white text-[#6B1F2A]" : "border-[#E6DED2] bg-white/70"}`}>
      <input type="radio" name="visit_type" value={v} checked={f.visit_type === v} onChange={on("visit_type")} className="sr-only" data-testid={`enquiry-visit-${v}`} />{t(v)}</label>)}</div></fieldset>
    <label className="grid gap-1 text-sm font-medium text-ink/75 sm:col-span-2">{t("message")}<textarea className={`${inp} h-24 py-2`} value={f.message} onChange={on("message")} maxLength={600} data-testid="enquiry-message" /></label>
    <input type="text" name="website" value={f.website} onChange={on("website")} tabIndex={-1} autoComplete="off" aria-hidden="true" className="absolute -left-[9999px] h-0 w-0 opacity-0" data-testid="enquiry-honeypot" />
    {err.form && <p className="text-sm text-red-700 sm:col-span-2" role="alert" data-testid="enquiry-error">{err.form}</p>}
    {err.visit_type && <p className="text-sm text-red-700 sm:col-span-2">{err.visit_type}</p>}
    <button type="submit" disabled={busy} className="droplet-pill min-h-[48px] rounded-full px-6 text-sm font-semibold disabled:opacity-60 sm:w-fit" data-testid="enquiry-submit">{busy ? t("sending") : t("send")}</button>
  </form>;
}
