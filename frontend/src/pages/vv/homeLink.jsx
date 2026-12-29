import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Copy, ExternalLink, Heart, Home, Loader2, RefreshCw } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { ItemActions } from "../../components/edit1/ItemActions";
import { VvButton, VvQuiet } from "./kit";
import { TestMySite } from "./homeTest";
import { HOME_ALLOW, HOME_BLOCKED, HOME_SANDBOX, VV_CONNECT_INSTRUCTION, VV_CONNECT_UPDATE, copyText, readMsg } from "../../home/vvConnect";

const NOT_YET = "Shows in the meeting, not connected yet — hearts will ask for a screenshot";

// HOME H1 REQ-3036/3037: a hidden frame opens the site and waits 10 s for its VV Connect `ready`
function HiddenCheck({ link, onDone }) {
  const ref = useRef(null);
  useEffect(() => {
    let done = false;
    const finish = (r) => { if (!done) { done = true; onDone(r); } };
    const on = (e) => { const m = readMsg(e, link.origin, ref.current); if (m?.type === "ready") finish({ connected: true, spaces: m.spaces, features: m.features || [] }); };
    window.addEventListener("message", on);
    const t = setTimeout(() => finish({ connected: false, spaces: [] }), 10000);
    return () => { window.removeEventListener("message", on); clearTimeout(t); };
  }, [link, onDone]);
  return <iframe ref={ref} src={link.url} title="Home link check" sandbox={HOME_SANDBOX} allow={HOME_ALLOW} aria-hidden="true" tabIndex={-1}
    style={{ position: "fixed", left: -12000, top: 0, width: 1024, height: 720, opacity: 0, pointerEvents: "none", border: 0 }} data-testid="vv-home-check-frame" />;
}

function Matches({ mid, d, setD }) {
  const pick = async (site, model) => { try { setD((await api.put(`/vv/models/${mid}/home-link/match`, { site_space: site, model_space: model || null })).data); toast.success("Space match saved"); } catch (e) { toast.error(errMsg(e)); } };
  return <ul className="mt-4 space-y-2" data-testid="vv-home-spaces">{d.link.check.spaces.map((s) => <li key={s.id} className="flex flex-wrap items-center gap-3 rounded-2xl bg-white/60 px-4 py-2" data-testid={`vv-home-space-${s.id}`}>
    <span className="min-w-0 flex-1 text-sm font-semibold text-ink">{s.name}</span>
    {!s.match && <span className="text-xs font-semibold text-[#A2384B]" data-testid={`vv-home-space-${s.id}-unmatched`}>Pick a space</span>}
    <select value={s.match || ""} disabled={!d.can_edit} onChange={(e) => pick(s.id, e.target.value)} className="glass min-h-[40px] rounded-full px-3 text-sm text-ink" aria-label={`Model space for ${s.name}`} data-testid={`vv-home-space-${s.id}-select`}>
      <option value="">Pick a space</option>{d.model_spaces.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}</select></li>)}</ul>;
}

// HOME H4 REQ-3101: a small live preview of the site (not clickable) + Open site in a new tab
function Preview({ link }) {
  return <div className="mt-4 flex flex-wrap items-end gap-4" data-testid="vv-home-preview">
    <div className="relative h-[150px] w-[240px] shrink-0 overflow-hidden rounded-2xl bg-[#F4EFE6] ring-1 ring-ink/10" aria-hidden="true">
      <iframe src={link.url} title="Home site preview" sandbox={HOME_SANDBOX} loading="lazy" tabIndex={-1} className="pointer-events-none origin-top-left border-0" style={{ width: 1280, height: 800, transform: "scale(0.1875)" }} data-testid="vv-home-preview-frame" /></div>
    <a href={link.url} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-[44px] items-center gap-2 rounded-full bg-white/70 px-4 text-sm font-semibold text-ink ring-1 ring-ink/10 transition-colors duration-150 hover:bg-white" data-testid="vv-home-open-site"><ExternalLink className="h-4 w-4" />Open site</a>
  </div>;
}

// HOME H4 REQ-3100: Owner / Designer — the looks families heart most on this model / tower (counts only, never family names)
function TopLooks({ kind, id }) {
  const [d, setD] = useState(null);
  useEffect(() => { api.get(`/home4/${kind}/${id}/top-looks`).then((r) => setD(r.data)).catch(() => setD(null)); }, [kind, id]);
  if (!d?.looks?.length) return null;
  return <div className="mt-4 border-t border-ink/10 pt-4" data-testid="vv-home-top-looks"><div className="mb-2 flex items-center gap-2 text-sm font-semibold text-ink"><Heart className="h-4 w-4 text-[#A2384B]" />Most hearted looks
    {d.test_only && <span className="rounded-full bg-ink/5 px-2 py-0.5 text-[11px] font-medium text-ink/55">test data</span>}</div>
    <ol className="space-y-1">{d.looks.map((x, i) => <li key={x.title} className="flex items-center gap-3 text-sm" data-testid={`vv-home-top-look-${i + 1}`}><span className="w-5 text-right tabular-nums text-ink/45">{i + 1}</span>
      <span className="min-w-0 flex-1 truncate text-ink">{x.title}</span><span className="tabular-nums font-semibold text-[#A2384B]">{x.hearts} ♥</span></li>)}</ol></div>;
}

function Status({ d, checking, onCheck }) {
  const c = d.link.check;
  return <div className="mt-4 flex flex-wrap items-center gap-3" data-testid="vv-home-status">
    {c?.framable === false && !checking && <span className="w-full rounded-2xl bg-[#F6E3E6] px-4 py-2.5 text-sm font-semibold text-[#8A2335]" role="alert" data-testid="vv-home-blocked">{HOME_BLOCKED}</span>}
    {checking ? <span className="inline-flex items-center gap-2 text-sm text-ink/70" data-testid="vv-home-checking"><Loader2 className="h-4 w-4 animate-spin" />Checking the site…</span>
      : c?.connected ? <span className="rounded-full bg-[#E3EFE3] px-3 py-1.5 text-sm font-semibold text-[#1E5B2E]" data-testid="vv-home-connected">Connected · {c.spaces.length} space{c.spaces.length === 1 ? "" : "s"}</span>
        : c ? <span className="text-sm text-ink/70" data-testid="vv-home-not-connected">{NOT_YET}</span> : <span className="text-sm text-ink/55" data-testid="vv-home-unchecked">Not checked yet</span>}
    {c?.connected && !checking && ["open-space", "theme", "no-chrome"].some((f) => !(c.features || []).includes(f)) && <span className="inline-flex flex-wrap items-center gap-2" data-testid="vv-home-update">
      <span className="rounded-full bg-[#FBEDEB] px-3 py-1.5 text-sm font-semibold text-[#8C1D18]">Update available — tabs &amp; theme</span>
      {d.can_edit && <VvQuiet onClick={async () => { if (await copyText(VV_CONNECT_UPDATE)) toast.success("Update copied — paste it into ChatGPT for this site"); else toast.error("Couldn't copy — select the text instead"); }} className="min-h-[40px]" data-testid="vv-home-copy-update"><Copy className="h-4 w-4" />Copy update</VvQuiet>}</span>}  {/* REQ-3127 */}
    {d.can_edit && !checking && <VvQuiet onClick={onCheck} className="min-h-[40px]" data-testid="vv-home-check-again"><RefreshCw className="h-4 w-4" />Check again</VvQuiet>}
  </div>;
}

export function HomeLinkBox({ m, tower }) {  // REQ-3082: the same box on a model (own link, else its tower's) and on a tower
  const kind = tower ? "towers" : "models";
  const x = tower || m;
  const base = `/vv/${kind}/${x.id}/home-link`;
  const [own, setOwn] = useState(false);
  const [d, setD] = useState(null);
  const [url, setUrl] = useState("");
  const [err, setErr] = useState("");
  const [checking, setChecking] = useState(null);
  const load = useCallback(() => api.get(base).then((r) => { setD({ ...r.data, can_edit: x.can_edit }); setUrl(r.data.link && !r.data.link.inherited ? r.data.link.url : ""); }).catch((e) => setErr(errMsg(e))), [base, x.can_edit]);
  useEffect(() => { load(); }, [load]);
  const done = useCallback(async (r) => { const link = checking; setChecking(null);
    try { const res = await api.put(`${base}/check`, { url: link.url, ...r }); setD({ ...res.data, can_edit: x.can_edit }); } catch (e) { toast.error(errMsg(e)); } }, [checking, base, x.can_edit]);
  const save = async (e) => { e.preventDefault(); setErr("");
    try { const r = await api.put(base, { url }); setOwn(false); setD({ ...r.data, can_edit: x.can_edit }); setUrl(r.data.link.url); toast.success("Home link saved"); setChecking(r.data.link); } catch (er) { setErr(errMsg(er)); } };
  const copy = async () => { if (await copyText(VV_CONNECT_INSTRUCTION)) toast.success("Instruction copied"); else toast.error("Couldn't copy — select the text instead"); };
  if (!d) return err ? <p className="text-sm text-[#A2384B]">{err}</p> : null;
  return <section id="vv-target-home" className="glass rounded-[24px] p-6" data-testid={tower ? "vv-tower-home-link" : "vv-model-home-link"}>
    <h2 className="mb-1 flex items-center gap-2 text-base font-semibold md:text-lg"><Home className="h-4 w-4 vv-text" />Home link
      {d.link && !d.link.inherited && <ItemActions name="Home link" canEdit={d.can_edit} className="ml-auto" testid="vv-home-link" onEdit={() => document.querySelector('[data-testid="vv-home-link-input"]')?.focus()}
        onDelete={async () => { const r = await api.delete(base); setUrl(""); load(); return r; }}
        onUndo={(r) => api.post(`/vv/changes/${r.data.undo_id}/undo`).then(load)} />}</h2>
    <p className="mb-4 text-sm text-ink/60">{tower ? "Every model in this tower without its own Home link uses this one." : "The model's own Home design site (else its tower's)."} The meeting shows it exactly as published, in the Home chapter.</p>
    {d.link?.inherited && <div className="mb-3 flex flex-wrap items-center gap-2 rounded-2xl bg-white/60 px-4 py-2.5 text-sm" data-testid="vv-home-inherited">
      <span className="min-w-0 flex-1">Using <b>{d.link.tower_name}</b> tower's Home link</span>
      {d.can_edit && !own && <VvQuiet onClick={() => setOwn(true)} className="min-h-[40px]" data-testid="vv-home-set-own">Set its own link</VvQuiet>}</div>}
    {d.can_edit && (!d.link?.inherited || own) ? <form onSubmit={save} className="flex gap-2">
      <input value={url} onChange={(e) => { setUrl(e.target.value); setErr(""); }} placeholder="https://… Home site link" inputMode="url" className="glass min-h-[44px] min-w-0 flex-1 rounded-2xl px-4 text-sm text-ink" data-testid="vv-home-link-input" />
      <VvButton type="submit" disabled={!url.trim() || !!checking} data-testid="vv-home-link-save">Save</VvButton></form>
      : d.link ? <a href={d.link.url} target="_blank" rel="noreferrer" className="break-all text-sm vv-text underline" data-testid="vv-home-link-url">{d.link.url}</a> : <p className="text-sm text-ink/50" data-testid="vv-home-link-none">No Home link yet.</p>}
    {err && <p className="mt-2 text-sm font-semibold text-[#A2384B]" role="alert" data-testid="vv-home-link-error">{err}</p>}
    {d.link && <Status d={d} checking={!!checking} onCheck={() => setChecking(d.link)} />}
    {d.link && d.link.check?.framable !== false && <Preview link={d.link} />}
    {d.link?.check?.spaces?.length > 0 && !tower && <Matches mid={m.id} d={d} setD={(v) => setD({ ...v, can_edit: x.can_edit })} />}
    <div className="mt-4 flex flex-wrap items-center gap-3 border-t border-ink/10 pt-4"><VvQuiet onClick={copy} className="min-h-[44px]" data-testid="vv-home-copy-instruction"><Copy className="h-4 w-4" />Copy instruction</VvQuiet>
      <span className="text-xs text-ink/55">Paste it into ChatGPT with the site, so its ♥ can save designs here.</span></div>
    {d.can_edit && d.link && <TestMySite link={d.link} />}
    {d.can_edit && <TopLooks kind={kind} id={x.id} />}
    {checking && <HiddenCheck link={checking} onDone={done} />}
  </section>;
}
