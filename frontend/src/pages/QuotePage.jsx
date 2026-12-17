import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import axios from "axios";
import { FileDown } from "lucide-react";
import { BASE } from "../lib/api";

// POL1 P1.2: the family's private, read-only quotation page (7-day link); noindex, /q/ disallowed in robots.txt
const UNIT = { sqft: "sq ft", rft: "rft", nos: "nos" };
const inr = (p) => `₹${(p / 100).toLocaleString("en-IN", { minimumFractionDigits: p % 100 ? 2 : 0, maximumFractionDigits: 2 })}`;
const ink = "text-[#2B2620]";

function useNoIndex() {
  useEffect(() => {
    const m = document.createElement("meta");
    m.name = "robots"; m.content = "noindex, nofollow";
    document.head.appendChild(m);
    return () => m.remove();
  }, []);
}

const Room = ({ name, lines }) => <section className="space-y-2" data-testid={`q-room-${name.replace(/\W+/g, "-").toLowerCase()}`}>
  <h2 className={`font-serif text-2xl ${ink}`}>{name}</h2>
  <ul className="divide-y divide-black/5 rounded-[22px] bg-white/80 px-4 shadow-sm sm:px-5">{lines.map((x, i) => <li key={i} className="flex items-start justify-between gap-4 py-3 text-sm" data-testid="q-line">
    <div className="min-w-0"><p className={`font-semibold ${ink}`}>{x.item}</p>
      <p className="text-xs text-[#2B2620]/60">{[x.category, x.spec, x.note, x.kept && "keeping your own"].filter(Boolean).join(" · ")}</p>
      <p className="mt-0.5 text-xs tabular-nums text-[#2B2620]/75">{x.qty} {UNIT[x.basis]} × {inr(x.rate)}</p></div>
    <p className={`shrink-0 font-semibold tabular-nums ${ink}`}>{inr(x.amount)}</p></li>)}</ul></section>;

export default function QuotePage() {
  const { token } = useParams();
  const [d, setD] = useState(null);
  const [gone, setGone] = useState(false);
  useNoIndex();
  useEffect(() => { axios.get(`${BASE}/api/public/q/${token}`).then((r) => setD(r.data)).catch(() => setGone(true)); }, [token]);
  if (gone) return <main className="grid min-h-screen place-items-center bg-[#F6F1E8] px-6" data-testid="q-gone">
    <div className="max-w-md space-y-2 text-center"><p className={`font-serif text-3xl ${ink}`}>This link is no longer active</p><p className="text-[#2B2620]/65">Quotation links work for 7 days. Ask the studio for a new one.</p></div></main>;
  if (!d) return <main className="min-h-screen bg-[#F6F1E8]" aria-busy="true" data-testid="q-loading" />;
  const rooms = [...new Set(d.lines.map((x) => x.room))];
  const row = (k, v, t, strong) => <div className={`flex justify-between gap-6 ${strong ? `border-t border-black/10 pt-2 text-lg font-semibold ${ink}` : "text-[#2B2620]/75"}`} data-testid={t}><span>{k}</span><span className="tabular-nums">{v}</span></div>;
  return <main className="min-h-screen bg-[#F6F1E8] px-5 py-10 sm:px-10" data-testid="q-page">
    <header className="mx-auto max-w-4xl space-y-2"><p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#8A6A3B]">{d.studio} · for the {d.family}</p>
      <h1 className={`font-serif text-4xl sm:text-5xl ${ink}`} data-testid="q-title">Quotation {d.number} · v{d.version}</h1>
      <p className="text-[#2B2620]/65" data-testid="q-meta">{[d.flat && `Flat ${d.flat}`, d.design, d.level, d.sent_on && `dated ${new Date(d.sent_on).toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" })}`].filter(Boolean).join(" · ")}</p>
      {d.newer_version && <p className="rounded-2xl bg-amber-100 px-4 py-2 text-sm font-semibold text-amber-900" data-testid="q-newer">The studio has since sent version {d.newer_version} of this quotation. Ask them for its link.</p>}
      <a href={`${BASE}/api/public/q/${token}/pdf`} target="_blank" rel="noopener noreferrer" className="mt-2 inline-flex min-h-[44px] items-center gap-2 rounded-full bg-[#2B2620] px-5 text-sm font-semibold text-white" data-testid="q-pdf"><FileDown className="h-4 w-4" />Open the PDF</a></header>
    <div className="mx-auto mt-8 max-w-4xl space-y-8">{rooms.map((r) => <Room key={r} name={r} lines={d.lines.filter((x) => x.room === r)} />)}
      <div className="ml-auto max-w-sm space-y-1.5 rounded-[22px] bg-white/80 p-5 text-sm shadow-sm" data-testid="q-totals">
        {row("Subtotal", inr(d.subtotal), "q-subtotal")}{d.discount > 0 && row("Discount", `−${inr(d.discount)}`, "q-discount")}
        {row(`GST ${d.gst_pct}%`, inr(d.gst), "q-gst")}{row("Total", inr(d.total), "q-total", true)}</div></div>
    <footer className="mx-auto mt-12 max-w-4xl text-xs text-[#2B2620]/70">Private link · works until {new Date(d.expires_at).toLocaleDateString("en-IN", { day: "numeric", month: "long", timeZone: "Asia/Kolkata" })}{d.phone ? ` · Questions? Call ${d.phone}` : ""}</footer>
  </main>;
}
