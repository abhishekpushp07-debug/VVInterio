import { BASE as API_BASE } from "../../lib/api";
import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Upload, Undo2 } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { PageHead, PrimaryButton, QuietButton } from "../../components/glass";
import { StatusPill } from "../../components/kit";
import { resetBrandCache } from "../../components/BrandLogo";

const BASE = API_BASE;
const FIELDS = [["studio_name", "Studio name"], ["tagline", "Tagline"], ["address", "Address"], ["phone", "Phone"], ["whatsapp", "WhatsApp number"], ["email", "Email"], ["map_url", "Map link (https://…)"], ["hours", "Working hours (e.g. Mon–Sat · 10:00–19:00)"], ["gstin", "GSTIN"],
  ["website", "Website"], ["signatory_name", "Signatory name"], ["signatory_title", "Signatory title"]];

const LogoSlot = ({ variant, b, onDone }) => {
  const ref = useRef();
  const lg = b.logo[variant];
  const up = async (file) => {
    const fd = new FormData(); fd.append("file", file);
    try { onDone((await api.post(`/brand/logo/${variant}`, fd)).data); toast.success(`${variant === "light" ? "Light" : "Dark"} logo updated — new PDFs only`); }
    catch (e) { toast.error(errMsg(e)); }
    ref.current.value = "";
  };
  const reset = async () => onDone((await api.delete(`/brand/logo/${variant}`)).data);
  return <div className="glass space-y-3 rounded-[28px] p-5" data-testid={`brand-logo-slot-${variant}`}>
    <div className="flex items-center justify-between gap-2"><div className="eyebrow">{variant === "light" ? "Light logo · for light pages" : "Dark logo · for the maroon PDF cover"}</div>
      <StatusPill tone={lg.uploaded ? "sky" : "pink"} data-testid={`brand-logo-status-${variant}`}>{lg.uploaded ? "Uploaded" : "Interim monogram"}</StatusPill></div>
    <div className={`flex h-36 items-center justify-center rounded-2xl p-4 ${variant === "dark" ? "bg-[#4A1420]" : "bg-white/70"}`}>
      <img src={`${BASE}${lg.url}?v=${encodeURIComponent(lg.version)}`} alt={`${variant} logo`} className="max-h-full max-w-full object-contain" data-testid={`brand-logo-preview-${variant}`} /></div>
    <input ref={ref} type="file" accept=".svg,.png,image/svg+xml,image/png" className="hidden" onChange={(e) => e.target.files[0] && up(e.target.files[0])} data-testid={`brand-logo-input-${variant}`} />
    <div className="flex flex-wrap gap-2"><PrimaryButton onClick={() => ref.current.click()} data-testid={`brand-logo-upload-${variant}`}><Upload className="h-4 w-4" />Upload SVG or PNG</PrimaryButton>
      {lg.uploaded && <QuietButton onClick={reset} data-testid={`brand-logo-reset-${variant}`}><Undo2 className="h-4 w-4" />Use interim monogram</QuietButton>}</div>
    <p className="text-xs text-ink/55">SVG, or PNG at least 512 px wide. Frozen selection PDFs keep the logo they were made with.</p>
  </div>;
};

export default function Brand() {
  const [b, setB] = useState(null);
  const [form, setForm] = useState({});
  const load = (d) => { setB(d); setForm(Object.fromEntries(FIELDS.map(([k]) => [k, d[k] || ""]))); resetBrandCache(); };
  useEffect(() => { api.get("/brand").then((r) => load(r.data)).catch((e) => toast.error(errMsg(e))); }, []);
  const save = async () => { try { load((await api.patch("/brand", form)).data); toast.success("Brand saved"); } catch (e) { toast.error(errMsg(e)); } };
  if (!b) return <div className="h-96 lg-skeleton rounded-[30px]" data-testid="brand-loading" />;
  return <div className="space-y-8" data-testid="brand-page">
    <PageHead eyebrow="Owner · Brand kit" title="Brand" testid="brand-head">Shown on selection PDFs, estimate PDFs, Present welcome, the showroom TV and shared pages.</PageHead>
    <div className="grid gap-5 md:grid-cols-2"><LogoSlot variant="light" b={b} onDone={load} /><LogoSlot variant="dark" b={b} onDone={load} /></div>
    <div className="glass grid gap-4 rounded-[28px] p-5 sm:grid-cols-2" data-testid="brand-details">
      {FIELDS.map(([k, label]) => <label key={k} className={`space-y-1 ${k === "address" ? "sm:col-span-2" : ""}`}><span className="eyebrow">{label}</span>
        <input value={form[k]} onChange={(e) => setForm({ ...form, [k]: e.target.value })} className="w-full rounded-full border border-ink/15 bg-white px-4 py-2.5 text-sm text-ink outline-none focus:ring-2 focus:ring-sky-200" data-testid={`brand-field-${k}`} /></label>)}
      <div className="sm:col-span-2"><PrimaryButton onClick={save} data-testid="brand-save">Save brand</PrimaryButton></div>
    </div>
  </div>;
}
