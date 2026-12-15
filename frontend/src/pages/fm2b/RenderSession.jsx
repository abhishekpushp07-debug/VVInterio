import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import { api, BASE, errMsg } from "../../lib/api";
import { LgBubbles } from "../../components/kit";
import { PageHead, QuietButton } from "../../components/glass";

// FM2b way A: one empty option at a time — prompt, Copy prompt, sketch + grey-box, drop → Approve; the next option opens by itself
export default function RenderSession() {
  const { lid } = useParams();
  const [d, setD] = useState(null);
  const [busy, setBusy] = useState(false);
  const load = useCallback((after) => api.get(`/fm2b/session/${lid}`, { params: { after } }).then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))), [lid]);
  useEffect(() => { load(); }, [load]);
  const o = d?.option;
  const drop = async (files) => {
    if (!files?.length || !o) return;
    const fd = new FormData();
    [...files].forEach((f) => fd.append("files", f));
    setBusy(true);
    try { await api.post(`/fit/options/${o.id}/drop`, fd); toast.success("Stored — it waits in Approve. Next option"); await load(o.id); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  if (!d) return <div className="p-8"><LgBubbles label="Loading render session" /></div>;
  return <div className="space-y-6" data-testid="fm2b-session-page">
    <PageHead eyebrow="Render session" title={d.done ? "Every option has a picture" : `${o.room} · ${o.category}`} testid="fm2b-session-head">
      <Link to={`/studio/fit/${lid}`} className="text-sm font-semibold text-ink/60 underline" data-testid="fm2b-session-back">Back to fitted options</Link>
    </PageHead>
    {!d.done && <>
      <p className="-mt-6 text-sm text-ink/65" data-testid="fm2b-session-left">{d.left} empty option(s) left · {o.size} · {o.level} · {o.caption}</p>
      <div className="grid gap-4 lg:grid-cols-2">
        <img src={`${BASE}${o.sketch}`} alt="To-scale sketch" className="glass aspect-[4/3] w-full rounded-[22px] object-contain p-3" data-testid="fm2b-session-sketch" />
        <img src={`${BASE}${o.greybox}`} alt="Labelled grey-box reference" className="glass aspect-[4/3] w-full rounded-[22px] object-contain" data-testid="fm2b-session-greybox" />
      </div>
      <div className="glass space-y-3 rounded-[22px] p-5">
        <p className="whitespace-pre-wrap text-sm text-ink/80" data-testid="fm2b-session-prompt">{o.prompt}</p>
        <div className="flex flex-wrap gap-2">
          <QuietButton onClick={() => navigator.clipboard?.writeText(o.prompt).then(() => toast.success("Prompt copied — paste it in ChatGPT with the grey-box"))} data-testid="fm2b-session-copy">Copy prompt</QuietButton>
          <QuietButton onClick={() => load(o.id)} data-testid="fm2b-session-skip">Skip</QuietButton>
        </div>
        <label className="glass-well flex min-h-[90px] cursor-pointer items-center justify-center rounded-xl border border-dashed border-ink/20 p-3 text-sm text-ink/60"
          onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); drop(e.dataTransfer.files); }} data-testid="fm2b-session-drop">
          {busy ? <LgBubbles label="Storing" /> : "Drop the ChatGPT picture here (PNG, JPG, WebP) — it goes to Approve, then the next option opens"}
          <input type="file" className="hidden" onChange={(e) => drop(e.target.files)} data-testid="fm2b-session-input" />
        </label>
      </div>
    </>}
  </div>;
}
