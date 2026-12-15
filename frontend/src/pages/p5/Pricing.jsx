import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { toast } from "sonner";
import { ArrowLeft, Copy, Lock } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { range } from "../../lib/calc";
import { PageHead, PrimaryButton, QuietButton } from "../../components/glass";
import { StatusPill } from "../../components/kit";
import { PriceAnalysis } from "../p7/ReviewChapter";

function Row({ x }) {
  return <div className={`flex items-center gap-3 border-t border-sand py-2 text-sm ${x.state === "off" ? "text-ink/45" : ""}`} data-testid="pricing-item" data-state={x.state}>
    <div className="min-w-0 flex-1"><div className={`truncate font-semibold ${x.state === "off" ? "line-through" : ""}`}>{x.title}</div><div className="truncate text-xs text-ink/55">{x.category}{x.remarks ? ` · ${x.remarks}` : ""}</div></div>
    {x.state === "in" && <span className="shrink-0 font-semibold tabular-nums">{range(x.amount)}</span>}
    {x.state === "custom" && <StatusPill tone="amber">Rate to be added</StatusPill>}
    {x.state === "off" && <StatusPill tone="ink">Not taking · not in total</StatusPill>}</div>;
}

export default function Pricing() {
  const { id } = useParams();
  const [d, setD] = useState(null);
  const [denied, setDenied] = useState(null);
  useEffect(() => { api.get(`/families/${id}/pricing`).then((r) => setD(r.data)).catch((e) => (e.response?.status === 403 ? setDenied(errMsg(e)) : toast.error(errMsg(e)))); }, [id]);
  const copy = async () => {
    try { await navigator.clipboard.writeText(d.message); toast.success("Price message copied — paste it in WhatsApp"); } catch { toast.message("Select the message below and copy it"); }
  };
  const back = <QuietButton onClick={() => window.history.back()} data-testid="pricing-back"><ArrowLeft className="h-4 w-4" />Back</QuietButton>;
  if (denied) return <div className="space-y-6"><PageHead eyebrow="Private" title="Pricing" testid="pricing-title">{back}</PageHead>
    <div className="glass flex items-center gap-3 rounded-[26px] p-6" data-testid="pricing-denied"><Lock className="h-5 w-5 text-ink/50" /><p className="font-semibold">{denied}</p></div></div>;
  if (!d) return <div className="h-60 lg-skeleton rounded-[26px]" />;
  return <div className="space-y-6" data-testid="pricing-page">
    <PageHead eyebrow="Private · sales staff only · never in the meeting" title={`Pricing · ${d.family}`} testid="pricing-title">{back}</PageHead>
    {!d.chosen ? <p className="text-sm text-ink/60" data-testid="pricing-empty">{d.message}</p> : <>
      <section className="glass space-y-4 rounded-[26px] p-6">
        <div className="flex flex-wrap items-baseline gap-3"><span className="text-sm text-ink/60" data-testid="pricing-context">{d.flat} · {d.style}</span>
          <span className="text-xs text-ink/45">{d.lines} priced items{d.custom_count ? ` · ${d.custom_count} custom (rate to be added)` : ""}</span></div>
        <PriceAnalysis fid={d.family_id} unitId={d.unit_id} detail />
      </section>
      <section className="glass space-y-3 rounded-[26px] p-6" data-testid="pricing-message-box">
        <div className="flex flex-wrap items-center gap-3"><div className="eyebrow">Price message for the 2nd / 3rd meeting</div>
          <PrimaryButton className="ml-auto" onClick={copy} data-testid="pricing-copy-btn"><Copy className="h-4 w-4" />Copy price message</PrimaryButton></div>
        <p className="pearl select-all rounded-2xl p-4 text-sm leading-relaxed" data-testid="pricing-message">{d.message}</p>
      </section>
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-2" data-testid="pricing-rooms">{d.rooms.map((r) => <div key={r.room_id} className="glass min-w-0 rounded-[22px] p-4" data-testid={`pricing-room-${r.room_id}`}>
        <div className="flex items-baseline justify-between gap-2"><h3 className="font-serif text-2xl">{r.room}</h3>{r.total && <span className="text-sm font-semibold tabular-nums" data-testid={`pricing-room-total-${r.room_id}`}>{range(r.total)}</span>}</div>
        {r.items.map((x, i) => <Row key={`${x.title}-${i}`} x={x} />)}</div>)}</section>
    </>}
  </div>;
}
