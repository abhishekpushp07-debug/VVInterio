import { BASE as API_BASE } from "../../lib/api";
import { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { FileText, Image as ImageIcon, Play, Save } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { Chip, PageHead, PrimaryButton, QuietButton } from "../../components/glass";
import { imgUrl, useViewer } from "../../components/viewer/Viewer";

const BASE = API_BASE;
const field = "h-10 w-full rounded-full glass px-4 text-sm";
const tone = (s) => (s === "Ready" || s === "done" ? "ok" : s === "Needs images" || s === "failed" || s === "blocked" ? "pink" : "soft");

function Preview({ code, template, stamp }) {
  const box = useRef(null);
  const [scale, setScale] = useState(0.4);
  useEffect(() => {
    const ro = new ResizeObserver(([e]) => setScale(e.contentRect.width / 1080));
    if (box.current) ro.observe(box.current);
    return () => ro.disconnect();
  }, []);
  return (
    <div ref={box} className="relative w-full overflow-hidden rounded-[18px] glass shadow-sm" style={{ aspectRatio: "4 / 5" }} data-testid="poster-preview">
      <iframe key={`${code}-${template}-${stamp}`} title="Poster preview" src={`${BASE}/api/posters/boards/${code}/preview?template=${template}`} data-testid="poster-preview-frame"
        style={{ width: 1080, height: 1350, transform: `scale(${scale})`, transformOrigin: "0 0", border: 0, position: "absolute", left: 0, top: 0 }} />
    </div>
  );
}

function Versions({ d }) {
  const { open } = useViewer();
  if (!d.renders.length) return <p className="text-sm text-ink/60" data-testid="poster-no-versions">Not rendered yet.</p>;
  const items = d.renders.map((r) => ({ src: imgUrl(r.asset_id, "large"), thumb: imgUrl(r.asset_id, "thumb"), caption: `${r.title} · v${r.version} · ${r.template}`, credit: r.credits }));
  return (
    <div className="space-y-2" data-testid="poster-versions">
      {d.renders.map((r, i) => (
        <div key={r.id} className="flex items-center gap-3 rounded-2xl glass p-2 text-sm" data-testid={`poster-version-${r.version}`}>
          <button type="button" onClick={() => open(items, i)} className="h-16 w-[52px] shrink-0 overflow-hidden rounded-lg border border-sand" data-testid={`poster-version-open-${r.version}`}>
            <img src={imgUrl(r.asset_id, "thumb")} alt={`Version ${r.version}`} className="h-full w-full object-cover" loading="lazy" />
          </button>
          <div className="min-w-0 flex-1"><b>v{r.version}</b> · {r.template} · {r.width}×{r.height}<div className="text-xs text-ink/60">{r.rendered_at?.slice(0, 16).replace("T", " ")} · {r.timings?.total_s}s</div></div>
          <a href={`${BASE}/api/posters/renders/${r.id}/pdf`} target="_blank" rel="noopener noreferrer" data-testid={`poster-version-pdf-${r.version}`}><QuietButton><FileText className="h-4 w-4" />PDF</QuietButton></a>
        </div>
      ))}
    </div>
  );
}

function Editor({ code, templates, onSaved, onReady }) {
  const [d, setD] = useState(null);
  const [t, setT] = useState(null);
  const [f, setF] = useState({ title: "", subtitle: "" });
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const [stamp, setStamp] = useState(0);
  const timer = useRef(null);
  const tRef = useRef(null);
  tRef.current = t;
  useEffect(() => () => clearInterval(timer.current), []);
  const seq = useRef(0);
  const load = useCallback((tpl) => { const n = ++seq.current; return api.get(`/posters/boards/${code}`, { params: tpl ? { template: tpl } : {} }).then((r) => { if (n === seq.current) setD(r.data); return r.data; }); }, [code]);
  useEffect(() => { setT(null); setNote(""); load().then((x) => { setT(x.poster.template); setF({ title: x.poster.title, subtitle: x.poster.subtitle }); onReady?.(); }).catch((e) => toast.error(errMsg(e))); }, [load]); // eslint-disable-line react-hooks/exhaustive-deps
  const pick = (id) => { setT(id); load(id); };
  const poll = (jid) => {
    clearInterval(timer.current);
    timer.current = setInterval(async () => {
      try {
        const j = (await api.get(`/posters/jobs/${jid}`)).data;
        setNote(`Render ${j.state}${j.timings ? ` in ${j.timings.total_s}s` : ""}${j.reason ? ` — ${j.reason}` : ""}`);
        if (!["queued", "running"].includes(j.state)) { clearInterval(timer.current); setBusy(false); load(tRef.current); onSaved(); setStamp((s) => s + 1); }
      } catch (e) { clearInterval(timer.current); setBusy(false); setNote(errMsg(e)); }
    }, 1500);
  };
  const save = async () => {
    setBusy(true);
    try {
      const r = (await api.put(`/posters/boards/${code}`, { template: t, title: f.title, subtitle: f.subtitle })).data;
      setStamp((s) => s + 1);
      if (r.job) { setNote("Render queued"); poll(r.job); } else { setBusy(false); setNote(r.missing.length ? "Saved — needs images before it can render" : "Saved — rendering runs in the studio workspace"); load(t); onSaved(); }
    } catch (e) { setBusy(false); toast.error(errMsg(e)); }
  };
  const render = async () => {
    setBusy(true);
    try { const r = (await api.post(`/posters/boards/${code}/render`)).data; setNote("Render queued"); poll(r.job); } catch (e) { setBusy(false); setNote(errMsg(e)); }
  };
  if (!d || !t) return <div className="h-96 lg-skeleton rounded-3xl" />;
  return (
    <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_380px]" data-testid="poster-editor">
      <div className="space-y-3">
        <div className="flex flex-wrap gap-2" data-testid="template-picker">
          {templates.map((x) => <button key={x.id} type="button" onClick={() => pick(x.id)} title={x.about} data-testid={`template-${x.id}`}
            className={`rounded-full border px-4 py-2 text-sm transition-colors ${x.id === t ? "border-[#1F74B3] bg-[#E3F3FC] text-ink" : "border-sand bg-white/70 text-ink/75 hover:bg-white"}`}>{x.label}</button>)}
        </div>
        <Preview code={code} template={t} stamp={stamp} />
        <p className="text-xs text-ink/60" data-testid="poster-credit-line">{d.credit_line}</p>
      </div>
      <aside className="min-w-0 space-y-5 pb-24">
        <section className="glass space-y-3 rounded-[24px] p-5">
          <div className="flex items-center justify-between"><h2 className="font-serif text-2xl">MB-{code}</h2><Chip tone="line" data-testid="poster-version">v{d.poster.version}</Chip></div>
          <input className={field} value={f.title} maxLength={60} onChange={(e) => setF({ ...f, title: e.target.value })} data-testid="poster-title" aria-label="Title" />
          <input className={field} value={f.subtitle} maxLength={90} onChange={(e) => setF({ ...f, subtitle: e.target.value })} data-testid="poster-subtitle" aria-label="Subtitle" />
          <div className="flex gap-1" data-testid="poster-palette">{d.poster.palette.map((p) => <span key={p.hex + p.name} title={p.name} className="h-7 flex-1 rounded-md border border-white" style={{ background: p.hex }} />)}</div>
          <div className="flex flex-wrap gap-2">
            <PrimaryButton onClick={save} loading={busy} data-testid="poster-save"><Save className="h-4 w-4" />Save & render</PrimaryButton>
            <QuietButton onClick={render} disabled={busy || d.missing.length > 0 || t !== d.saved_template} data-testid="poster-render"><Play className="h-4 w-4" />Render</QuietButton>
          </div>
          {t !== d.saved_template && <p className="text-xs text-ink/70" data-testid="poster-save-hint">Save to render this template (saved: {templates.find((x) => x.id === d.saved_template)?.label}).</p>}
          <p className="text-xs text-ink/50">Render re-renders the current version; Save creates a new version and keeps the old ones.</p>
          {!d.renderer && <p className="text-xs text-ink/70" data-testid="poster-renderer-note">Rendering runs in the studio workspace.</p>}
          {note && <p className="text-sm" data-testid="poster-job-note">{note}</p>}
        </section>
        <section className="glass space-y-2 rounded-[24px] p-5" data-testid="poster-needs-images">
          <h3 className="font-semibold">Needs images</h3>
          {d.missing.length ? d.missing.map((m) => <div key={m.slot} className="text-sm text-[#B42318]" data-testid={`missing-${m.slot}`}>{m.slot} · {m.kind} · needs ≥ {m.need}</div>)
            : <p className="text-sm text-ink/60" data-testid="poster-all-filled">Every slot has a sharp picture.</p>}
        </section>
        <section className="glass space-y-2 rounded-[24px] p-5"><h3 className="flex items-center gap-2 font-semibold"><ImageIcon className="h-4 w-4" />Versions</h3><Versions d={d} /></section>
      </aside>
    </div>
  );
}

export default function PosterStudio() {
  const { user } = useAuth();
  const can = ["Owner", "Designer"].includes(user?.role);
  const [list, setList] = useState(null);
  const [tpls, setTpls] = useState([]);
  const [code, setCode] = useState(null);
  const ed = useRef(null);
  const wantScroll = useRef(false);
  const choose = (c) => { wantScroll.current = window.innerWidth < 1024; setCode(c); };
  const ready = useCallback(() => { if (wantScroll.current) { wantScroll.current = false; [60, 700].forEach((ms) => setTimeout(() => ed.current?.scrollIntoView({ block: "start" }), ms)); } }, []);
  const load = useCallback(() => (can ? api.get("/posters/boards").then((r) => { setList(r.data.boards); setCode((c) => c || "E02"); }).catch((e) => toast.error(errMsg(e))) : null), [can]);
  useEffect(() => { load(); if (can) api.get("/posters/templates").then((r) => setTpls(r.data.templates)); }, [load, can]);
  if (!can) return <div className="glass rounded-[26px] p-8" data-testid="poster-no-access"><h1 className="font-serif text-3xl">Poster studio</h1><p className="mt-2 text-sm text-ink/70">Only the Owner or a Designer can use the poster studio.</p></div>;
  if (!list || !tpls.length) return <div className="h-96 lg-skeleton rounded-3xl" />;
  return (
    <div className="space-y-6" data-testid="poster-studio">
      <PageHead eyebrow="Design · boards" title="Poster studio" testid="poster-studio-title"><Link to="/studio/board-library" data-testid="poster-open-board-library"><QuietButton>Board library</QuietButton></Link></PageHead>
      <div className="grid gap-6 lg:grid-cols-[240px_minmax(0,1fr)]">
        <nav className="max-h-[70vh] space-y-1 overflow-y-auto pr-1" data-testid="poster-board-list">
          {list.map((b) => (
            <button key={b.code} type="button" onClick={() => choose(b.code)} data-testid={`poster-board-${b.code}`}
              className={`flex w-full items-center justify-between gap-2 rounded-2xl px-3 py-2 text-left text-sm transition-colors ${b.code === code ? "bg-white shadow-sm" : "hover:bg-white/60"}`}>
              <span className="min-w-0 truncate"><b>{b.code}</b> {b.name}</span><Chip tone={tone(b.status)}>{b.status}</Chip>
            </button>
          ))}
        </nav>
        <div ref={ed} className="min-w-0 scroll-mt-20">{code && <Editor key={code} code={code} templates={tpls} onSaved={load} onReady={ready} />}</div>
      </div>
    </div>
  );
}
