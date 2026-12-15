import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Check, Film, Footprints, Link2 } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { PrimaryButton } from "../glass";
import { imgUrl } from "../viewer/Viewer";

const LV = [["minimal", "Minimal"], ["modern", "Modern"], ["royal", "Luxe"], ["general", "General"]];
const flats = (n) => `Plays for ${n} ${n === 1 ? "flat" : "flats"}`;

function Row({ it, busy, onTick, testid }) {
  const Icon = it.media === "tour" ? Footprints : Film;
  return (
    <li className="flex flex-wrap items-center gap-3 rounded-2xl bg-white/60 p-2.5" data-testid={testid}>
      <div className="relative h-12 w-20 shrink-0 overflow-hidden rounded-xl bg-paper-2">
        {it.cover_asset || it.cover ? <img src={it.cover_asset ? imgUrl(it.cover_asset, "thumb") : it.cover} alt="" loading="lazy" className="h-full w-full object-cover" /> : <Icon className="absolute inset-0 m-auto h-5 w-5 text-ink/40" />}
      </div>
      <div className="min-w-[160px] flex-1">
        <div className="text-sm font-semibold text-ink">{it.title}</div>
        <div className="text-xs text-ink/60">{it.type} · {it.provider} · <span data-testid={`${testid}-plays`}>{flats(it.plays_for)}</span>
          {it.media === "tour" && !it.embed?.ok && <span className="text-red-800"> · opens full screen</span>}</div>
      </div>
      <div className="flex flex-wrap gap-1.5" role="group" aria-label={`Levels for ${it.title}`}>
        {LV.map(([k, l]) => {
          const on = !!it.ticks?.[k];
          return <button key={k} type="button" disabled={busy} onClick={() => onTick(it, k, !on)} aria-pressed={on} data-testid={`${testid}-tick-${k}`}
            className={`inline-flex min-h-[36px] items-center gap-1 rounded-full px-3 text-xs font-semibold transition-colors ${on ? "droplet-pill text-ink" : "glass text-ink/65 hover:text-ink"}`}>
            {on && <Check className="h-3.5 w-3.5" />}{l}</button>;
        })}
      </div>
    </li>
  );
}

// FM1 REQ-890..893: every library video + walkthrough, tick per level at this target; paste a new link → added + linked in one step
export function MediaPanel({ kind, targetId, title = "Films & walkthroughs", hint, testid = "media-panel" }) {
  const [d, setD] = useState(null);
  const [url, setUrl] = useState("");
  const [level, setLevel] = useState("general");
  const [busy, setBusy] = useState(false);
  const load = useCallback(() => api.get(`/fm1/panel/${kind}/${targetId}`).then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))), [kind, targetId]);
  useEffect(() => { if (targetId) load(); }, [load, targetId]);
  const run = async (fn) => { setBusy(true); try { const r = await fn(); setD(r.data); return r.data; } catch (e) { toast.error(errMsg(e)); return null; } finally { setBusy(false); } };
  const tick = (it, lv, on) => run(() => api.post(`/fm1/panel/${kind}/${targetId}/toggle`, { media: it.media, id: it.id, level: lv, on }));
  const paste = async () => {
    const r = await run(() => api.post(`/fm1/panel/${kind}/${targetId}/paste`, { url, level }));
    if (r) { setUrl(""); toast.success(r.added.embed.ok ? "Added and linked — plays inside VV" : "Added and linked — this site blocks playing inside other apps, it will open full screen"); }
  };
  if (!targetId) return null;
  return (
    <section className="glass space-y-4 rounded-[26px] p-5" data-testid={testid}>
      <div><div className="eyebrow">{title}</div>{hint && <p className="mt-1 text-xs text-ink/60">{hint}</p>}</div>
      <div className="flex flex-wrap items-center gap-2">
        <div className="glass-well flex min-h-[44px] min-w-[220px] flex-1 items-center gap-2 rounded-full px-4">
          <Link2 className="h-4 w-4 text-ink/50" />
          <input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="Paste a walkthrough, 360 tour or video link (https://…)" aria-label="Paste new link"
            className="min-w-0 flex-1 bg-transparent text-sm outline-none" data-testid={`${testid}-paste-url`} />
        </div>
        <select value={level} onChange={(e) => setLevel(e.target.value)} aria-label="Level for the new link" className="glass-well min-h-[44px] rounded-full px-4 text-sm" data-testid={`${testid}-paste-level`}>
          {LV.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>
        <PrimaryButton disabled={!url.trim() || busy} loading={busy} onClick={paste} data-testid={`${testid}-paste-save`}>Save</PrimaryButton>
      </div>
      {!d ? <div className="h-24 lg-skeleton rounded-2xl" /> : d.items.length === 0 ? <p className="text-sm text-ink/60" data-testid={`${testid}-empty`}>The library is empty — paste the first link above.</p> : (
        <ul className="max-h-[420px] space-y-2 overflow-y-auto pr-1" data-testid={`${testid}-list`}>
          {d.items.map((it) => <Row key={`${it.media}-${it.id}`} it={it} busy={busy} onTick={tick} testid={`${testid}-item-${it.id}`} />)}
        </ul>
      )}
    </section>
  );
}
