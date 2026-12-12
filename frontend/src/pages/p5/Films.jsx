import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Archive, Play, Star, Upload } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { Chip, PageHead, PrimaryButton, QuietButton } from "../../components/glass";
import { StatusPill } from "../../components/kit";

const inp = "glass h-11 rounded-xl px-3 text-sm";

function Card({ f, admin, reload }) {
  const [on, setOn] = useState(false);
  const patch = async (b, msg) => { try { await api.patch(`/films/${f.id}`, b); toast.success(msg); reload(); } catch (e) { toast.error(errMsg(e)); } };
  const play = () => { setOn(true); api.post(`/films/${f.id}/play`).catch(() => {}); };
  return <div className="glass overflow-hidden rounded-[26px]" data-testid={`film-${f.video_id}`}>
    {on ? <iframe title={f.title} src={f.embed} className="aspect-video w-full" allow="autoplay; encrypted-media; picture-in-picture" allowFullScreen data-testid={`film-iframe-${f.video_id}`} />
      : <button type="button" onClick={play} className="relative block aspect-video w-full" data-testid={`film-play-${f.video_id}`}><img src={f.thumbnail} alt={f.title} loading="lazy" className="h-full w-full object-cover" />
        <span className="absolute inset-0 flex items-center justify-center"><span className="glow-primary flex h-14 w-14 items-center justify-center rounded-full"><Play className="h-6 w-6" /></span></span></button>}
    <div className="space-y-2 p-4"><div className="font-semibold text-ink">{f.title}</div>
      <div className="flex flex-wrap gap-1.5">{f.welcome && <StatusPill tone="pink">Welcome film</StatusPill>}{f.featured && <StatusPill tone="sky">Featured</StatusPill>}{f.where_used.map((w) => <Chip key={w}>{w}</Chip>)}</div>
      <div className="text-xs text-ink/55" data-testid={`film-plays-${f.video_id}`}>{f.plays || 0} {f.plays === 1 ? "play" : "plays"}</div>
      {admin && <div className="flex flex-wrap gap-2">
        <QuietButton onClick={() => patch({ featured: !f.featured }, f.featured ? "Unfeatured" : "Featured")} data-testid={`film-feature-${f.video_id}`}><Star className="h-4 w-4" />{f.featured ? "Unfeature" : "Feature"}</QuietButton>
        <QuietButton onClick={() => patch({ welcome: !f.welcome }, f.welcome ? "Welcome film cleared" : "Set as welcome film")} data-testid={`film-welcome-${f.video_id}`}>{f.welcome ? "Clear welcome" : "Welcome film"}</QuietButton>
        <QuietButton onClick={() => patch({ archived: !f.archived }, f.archived ? "Restored" : "Archived")} data-testid={`film-archive-${f.video_id}`}><Archive className="h-4 w-4" />{f.archived ? "Restore" : "Archive"}</QuietButton></div>}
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
      {films === null ? <div className="grid gap-4 md:grid-cols-3">{[0, 1, 2].map((i) => <div key={i} className="aspect-video animate-pulse rounded-[26px] bg-paper-2" />)}</div>
        : films.length ? <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">{films.map((f) => <Card key={f.id} f={f} admin={admin} reload={load} />)}</div>
          : <p className="text-sm text-ink/55" data-testid="films-empty">No films yet. Paste a YouTube link to add the first one.</p>}
    </div>
  );
}
