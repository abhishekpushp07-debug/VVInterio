import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Archive, Play, Star, Upload } from "lucide-react";
import { TrashButton } from "../../components/TrashButton";
import { api, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { Chip, PageHead, PrimaryButton, QuietButton, Segmented } from "../../components/glass";
import { FlatFinder } from "../../components/meeting/FlatFinder";
import { LgBubbles, StatusPill } from "../../components/kit";
import { SafeImg } from "../../components/SafeImg";

const inp = "glass h-11 rounded-xl px-3 text-sm";

const KINDS = [{ value: "project", label: "Project" }, { value: "tower", label: "Tower" }, { value: "flat_type", label: "Flat type" }, { value: "flat", label: "Flat" }];
const LEVELS = [{ value: "minimal", label: "Minimal" }, { value: "modern", label: "Modern" }, { value: "royal", label: "Luxe" }, { value: "general", label: "General" }];

// PRES1 REQ-746..749: one film → many projects / towers / flat types / single flats, each link with a level
function FilmLinks({ f, reload }) {
  const [d, setD] = useState(null);
  const [kind, setKind] = useState("flat_type");
  const [level, setLevel] = useState("minimal");
  const [projects, setProjects] = useState([]);
  const [pid, setPid] = useState("");
  const [opts, setOpts] = useState([]);
  const [tid, setTid] = useState("");
  const [flat, setFlat] = useState(null);
  const load = useCallback(() => api.get(`/films/${f.id}/links`).then((r) => setD(r.data)), [f.id]);
  useEffect(() => { load(); api.get("/meetings/projects").then((r) => setProjects(r.data.projects)); }, [load]);
  useEffect(() => { setOpts([]); setTid(""); if (pid && kind === "tower") api.get(`/meetings/projects/${pid}/towers`).then((r) => setOpts(r.data.towers)); if (pid && kind === "flat_type") api.get(`/meetings/projects/${pid}/flat-types`).then((r) => setOpts(r.data.flat_types)); }, [pid, kind]);
  const target = kind === "project" ? pid : kind === "flat" ? flat?.unit_id : tid;
  const act = async (fn, msg) => { try { setD((await fn()).data); toast.success(msg); reload(); } catch (e) { toast.error(errMsg(e)); } };
  const selS = "glass w-full rounded-full px-4 py-2 text-sm text-ink";
  if (!d) return <LgBubbles label="Loading links" />;
  return <div className="space-y-3 border-t border-ink/10 pt-3" data-testid={`film-links-${f.video_id}`}>
    <div className="text-sm font-semibold text-ink" data-testid={`film-links-count-${f.video_id}`}>Plays for {d.plays_for.toLocaleString("en-IN")} {d.plays_for === 1 ? "flat" : "flats"}</div>
    <ul className="space-y-1.5">{d.links.map((x) => <li key={x.id} className="flex flex-wrap items-center gap-2 text-xs" data-testid={`film-link-${x.id}`}>
      <span className="min-w-0 flex-1 truncate text-ink/75">{KINDS.find((k) => k.value === x.kind).label}: {x.label}</span>
      <select value={x.level} onChange={(e) => act(() => api.patch(`/films/links/${x.id}`, { level: e.target.value }), "Level changed")} className="glass rounded-full px-2 py-1" data-testid={`film-link-level-${x.id}`}>{LEVELS.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}</select>
      <button type="button" onClick={() => act(() => api.delete(`/films/links/${x.id}`), "Link removed")} className="font-semibold text-ink/60 underline" data-testid={`film-link-remove-${x.id}`}>Remove</button></li>)}</ul>
    <div className="space-y-2 rounded-2xl bg-white/40 p-3">
      <Segmented value={kind} onChange={(k) => { setKind(k); setPid(""); setFlat(null); }} testid={`film-link-kind-${f.video_id}`} options={KINDS} />
      {kind === "flat" ? <FlatFinder value={flat} onPick={setFlat} allowFamilies={false} />
        : <><select value={pid} onChange={(e) => setPid(e.target.value)} className={selS} data-testid={`film-link-project-${f.video_id}`}><option value="">Project</option>{projects.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select>
          {kind !== "project" && pid && <select value={tid} onChange={(e) => setTid(e.target.value)} className={selS} data-testid={`film-link-target-${f.video_id}`}><option value="">{kind === "tower" ? "Tower" : "Flat type"}</option>{opts.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}</select>}</>}
      <Segmented value={level} onChange={setLevel} testid={`film-link-newlevel-${f.video_id}`} options={LEVELS} />
      <QuietButton disabled={!target} onClick={() => act(() => api.post(`/films/${f.id}/links`, { kind, target_id: target, level }), "Linked")} data-testid={`film-link-add-${f.video_id}`}>Link film</QuietButton>
    </div></div>;
}

function Card({ f, admin, reload }) {
  const [on, setOn] = useState(false);
  const [links, setLinks] = useState(false);
  const patch = async (b, msg) => { try { await api.patch(`/films/${f.id}`, b); toast.success(msg); reload(); } catch (e) { toast.error(errMsg(e)); } };
  const play = () => { setOn(true); api.post(`/films/${f.id}/play`).catch(() => {}); };
  return <div className="glass overflow-hidden rounded-[26px]" data-testid={`film-${f.video_id}`}>
    {on ? <iframe title={f.title} src={f.embed} className="aspect-video w-full" allow="autoplay; encrypted-media; picture-in-picture" allowFullScreen data-testid={`film-iframe-${f.video_id}`} />
      : <button type="button" onClick={play} className="relative block aspect-video w-full" data-testid={`film-play-${f.video_id}`}><SafeImg src={f.thumbnail} alt={f.title} title={f.title} className="h-full w-full object-cover" />
        <span className="absolute inset-0 flex items-center justify-center"><span className="glow-primary flex h-14 w-14 items-center justify-center rounded-full"><Play className="h-6 w-6" /></span></span></button>}
    <div className="space-y-2 p-4"><div className="font-semibold text-ink">{f.title}</div>
      <div className="flex flex-wrap gap-1.5">{f.welcome && <StatusPill tone="pink">Welcome film</StatusPill>}{f.featured && <StatusPill tone="sky">Featured</StatusPill>}{f.where_used.map((w) => <Chip key={w}>{w}</Chip>)}</div>
      <div className="text-xs text-ink/55" data-testid={`film-plays-${f.video_id}`}>{f.plays || 0} {f.plays === 1 ? "play" : "plays"} · Plays for {(f.plays_for || 0).toLocaleString("en-IN")} {f.plays_for === 1 ? "flat" : "flats"}</div>
      {admin && <div className="flex flex-wrap gap-2">
        <QuietButton onClick={() => patch({ featured: !f.featured }, f.featured ? "Unfeatured" : "Featured")} data-testid={`film-feature-${f.video_id}`}><Star className="h-4 w-4" />{f.featured ? "Unfeature" : "Feature"}</QuietButton>
        <QuietButton onClick={() => patch({ welcome: !f.welcome }, f.welcome ? "Welcome film cleared" : "Set as welcome film")} data-testid={`film-welcome-${f.video_id}`}>{f.welcome ? "Clear welcome" : "Welcome film"}</QuietButton>
        <QuietButton onClick={() => patch({ archived: !f.archived }, f.archived ? "Restored" : "Archived")} data-testid={`film-archive-${f.video_id}`}><Archive className="h-4 w-4" />{f.archived ? "Restore" : "Archive"}</QuietButton>
        <TrashButton kind="film" id={f.id} label={f.title} onDone={reload} testid={`film-delete-${f.video_id}`} />
        <QuietButton onClick={() => setLinks(!links)} data-testid={`film-links-btn-${f.video_id}`}>{links ? "Hide where it plays" : "Where it plays"}</QuietButton></div>}
      {admin && links && <FilmLinks f={f} reload={reload} />}
    </div></div>;
}

export default function Films() {
  const { user } = useAuth();
  const admin = ["Owner", "Designer"].includes(user?.role);
  const [films, setFilms] = useState(null);
  const [archived, setArchived] = useState(false);
  const [url, setUrl] = useState("");
  const [tags, setTags] = useState({ category: "", area_type: "" });
  const [yt, setYt] = useState(null);
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const load = useCallback(() => api.get("/films", { params: { archived } }).then((r) => setFilms(r.data.films)), [archived]);
  useEffect(() => { load(); api.get("/films/youtube/status").then((r) => setYt(r.data)); }, [load]);
  const add = async () => { setBusy(true); try { const r = await api.post("/films", { url, tags: { category: tags.category || undefined, area_type: tags.area_type || undefined } }); toast.success(`Added “${r.data.title}”`); setUrl(""); load(); } catch (e) { toast.error(errMsg(e)); } setBusy(false); };
  const connect = async () => { try { window.location.href = (await api.get("/films/youtube/connect")).data.url; } catch (e) { toast.error(errMsg(e)); } };
  const upload = async () => { setBusy(true); try { const fd = new FormData(); fd.append("file", file); fd.append("title", file.name.replace(/\.[^.]+$/, "")); await api.post("/films/upload", fd); toast.success("Uploaded to the studio channel (Unlisted)"); setFile(null); load(); } catch (e) { toast.error(errMsg(e)); } setBusy(false); };
  return (
    <div className="space-y-8 pb-24" data-testid="films-page">
      <PageHead eyebrow="Studio" title="Films" testid="films-title"><QuietButton onClick={() => setArchived(!archived)} data-testid="films-archived-toggle">{archived ? "Show library" : "Show archived"}</QuietButton></PageHead>
      {admin && <section className="glass space-y-3 rounded-[26px] p-5" data-testid="film-add">
        <div className="eyebrow">Add by YouTube link</div>
        <div className="grid gap-2 sm:grid-cols-[2fr_1fr_1fr_auto]"><input className={inp} value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://youtu.be/… or watch / shorts / embed link" aria-label="YouTube link" data-testid="film-url-input" />
          <select className={inp} value={tags.category} onChange={(e) => setTags({ ...tags, category: e.target.value })} aria-label="Category" data-testid="film-category-select"><option value="">Any category</option><option value="minimal">Minimal</option><option value="modern">Modern</option><option value="royal">Luxe</option></select>
          <input className={inp} value={tags.area_type} onChange={(e) => setTags({ ...tags, area_type: e.target.value })} placeholder="Area type e.g. kitchen" aria-label="Area type" data-testid="film-area-input" />
          <PrimaryButton onClick={add} loading={busy} disabled={!url} data-testid="film-add-btn">Add film</PrimaryButton></div>
        <div className="flex flex-wrap items-center gap-3 border-t border-sand pt-3" data-testid="youtube-upload">
          <Upload className="h-4 w-4 text-ink/50" />
          {!yt?.configured ? <span className="text-sm text-ink/65" data-testid="youtube-not-configured">{yt?.message}</span>
            : !yt.connected ? <QuietButton onClick={connect} data-testid="youtube-connect-btn">Connect YouTube</QuietButton>
              : <><input type="file" accept="video/*" onChange={(e) => setFile(e.target.files[0])} aria-label="Video file" data-testid="youtube-file-input" /><PrimaryButton onClick={upload} disabled={!file} loading={busy} data-testid="youtube-upload-btn">Upload (Unlisted)</PrimaryButton></>}
        </div>
      </section>}
      {films === null ? <div className="grid gap-4 md:grid-cols-3">{[0, 1, 2].map((i) => <div key={i} className="aspect-video lg-skeleton rounded-[26px]" />)}</div>
        : films.length ? <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">{films.map((f) => <Card key={f.id} f={f} admin={admin} reload={load} />)}</div>
          : <p className="text-sm text-ink/55" data-testid="films-empty">No films yet. Paste a YouTube link to add the first one.</p>}
    </div>
  );
}
