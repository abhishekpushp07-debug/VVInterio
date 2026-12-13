import { useEffect, useState } from "react";
import { Download, Film, Pause, Play, SkipBack, SkipForward } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../lib/api";
import { useAuth } from "../lib/auth";
import { FilmStage, idxAt, timeline, useFilmClock } from "./FilmStage";

const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const btn = "inline-flex min-h-[44px] items-center gap-1.5 rounded-full px-4 text-sm font-semibold transition-colors";

function DownloadFilm({ pid }) {
  const [st, setSt] = useState(null);
  const go = async () => {
    try {
      let j = (await api.post(`/looks/${pid}/film/render`)).data;
      for (let k = 0; j.status !== "ready" && j.status !== "failed" && k < 120; k += 1) { setSt(j); await new Promise((r) => setTimeout(r, 1500)); j = (await api.get(`/looks/${pid}/film`)).data.mp4; }
      if (j.status !== "ready") throw new Error(j.error || "The film could not be prepared");
      const r = await api.get(`/looks/${pid}/film/mp4`, { responseType: "blob" });
      const a = document.createElement("a"); a.href = URL.createObjectURL(r.data);
      a.download = (r.headers["content-disposition"] || "").match(/filename="(.+)"/)?.[1] || "VV-Interio-film.mp4"; a.click(); URL.revokeObjectURL(a.href);
      toast.success(`Film downloaded · ${(j.bytes / 1048576).toFixed(1)} MB`);
    } catch (e) { toast.error(errMsg(e)); } finally { setSt(null); }
  };
  return <button type="button" onClick={go} disabled={!!st} className={`${btn} glass`} data-testid="film-download-btn"><Download className="h-4 w-4" />
    {st ? `Preparing film… ${st.progress || 0}%` : "Download film"}</button>;
}

function AttachStudioFilm({ m, onChange }) {
  const [films, setFilms] = useState(null);
  const load = () => api.get("/films").then((r) => setFilms((r.data.films || r.data.items || r.data || []).filter((f) => !f.archived))).catch((e) => toast.error(errMsg(e)));
  const save = (id) => api.patch(`/looks/${m.package_id}/studio-film`, { film_id: id || null }).then((r) => { onChange(r.data.detached ? null : r.data); toast.success(id ? "Studio film attached" : "Studio film detached"); setFilms(null); })
    .catch((e) => toast.error(errMsg(e)));
  if (!films) return <button type="button" onClick={load} className={`${btn} glass`} data-testid="film-attach-btn">{m.studio_film ? "Change studio film" : "Attach studio film"}</button>;
  return <select className="h-11 max-w-[260px] rounded-full border border-sand bg-white/80 px-3 text-sm" defaultValue={m.studio_film?.id || ""} onChange={(e) => save(e.target.value)} data-testid="film-attach-select">
    <option value="">No studio film</option>{films.map((f) => <option key={f.id} value={f.id}>{f.title}</option>)}</select>;
}

export default function LookFilm({ m: m0, src, onState, sync, tv = false }) {
  const [sf, setSf] = useState(m0.studio_film);
  const m = { ...m0, studio_film: sf };
  const { user } = useAuth() || {};
  const { t, playing, setPlaying, seek, still } = useFilmClock(m0, { sync });
  const [studio, setStudio] = useState(false);
  const { starts } = timeline(m);
  const i = idxAt(starts, t);
  const emit = (p, pos) => onState && onState({ package_id: m.package_id, playing: p, pos: Math.round(pos * 100) / 100 });
  const toggle = () => { const p = !playing; if (p && t >= m.total_s) seek(0); setPlaying(p); emit(p, p && t >= m.total_s ? 0 : t); };
  const jump = (k) => { const v = starts[Math.max(0, Math.min(m.slides.length - 1, k))]; seek(v); emit(playing, v); };
  useEffect(() => { if (!playing && t >= m.total_s && t > 0) emit(false, m.total_s); }, [playing]); // eslint-disable-line react-hooks/exhaustive-deps
  if (studio && m.studio_film) return <div className="space-y-3" data-testid="studio-film">
    <div className="aspect-video overflow-hidden rounded-[22px]"><iframe title={m.studio_film.title} className="h-full w-full" allow="autoplay; encrypted-media; picture-in-picture" allowFullScreen
      src={`https://www.youtube-nocookie.com/embed/${m.studio_film.video_id}?rel=0`} /></div>
    <button type="button" onClick={() => setStudio(false)} className={`${btn} glass`} data-testid="film-auto-btn"><Film className="h-4 w-4" />Auto film</button></div>;
  return <div className="space-y-3" data-testid={`look-film-${m.package_id}`}>
    <div className="relative"><FilmStage m={m} src={src} t={still ? starts[i] : t} still={still} />
      {tv && !playing && t > 0 && t < m.total_s && <div className="pointer-events-none absolute right-[2%] top-[3%] z-50 inline-flex items-center gap-2 rounded-full bg-white/85 px-4 py-2 text-sm font-semibold text-[#6B1F2A] shadow-sm backdrop-blur" role="status" data-testid="tv-film-paused"><Pause className="h-4 w-4" />Paused</div>}</div>
    {!tv && <div className="flex flex-wrap items-center gap-2">
      {still ? <>
        <button type="button" onClick={() => jump(i - 1)} disabled={i === 0} className={`${btn} glass`} data-testid="film-prev-btn"><SkipBack className="h-4 w-4" />Previous</button>
        <button type="button" onClick={() => jump(i + 1)} disabled={i >= m.slides.length - 1} className={`${btn} droplet-pill`} data-testid="film-next-btn">Next<SkipForward className="h-4 w-4" /></button>
        <span className="text-sm text-ink/65" data-testid="film-still-pos">Still slideshow · {i + 1} of {m.slides.length}</span>
      </> : <>
        <button type="button" onClick={toggle} className={`${btn} droplet-pill`} aria-label={playing ? "Pause film" : "Play film"} data-testid="film-play-btn">{playing ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}{playing ? "Pause" : "Play"}</button>
        <input type="range" min={0} max={m.total_s} step={0.1} value={t} onChange={(e) => { seek(Number(e.target.value)); emit(playing, Number(e.target.value)); }}
          className="min-w-[140px] flex-1 accent-[#6B1F2A]" aria-label="Film position" data-testid="film-seek" />
        <span className="w-[86px] text-right text-sm tabular-nums text-ink/65" data-testid="film-time">{mmss(t)} / {mmss(m.total_s)}</span>
      </>}
      <DownloadFilm pid={m.package_id} />
      {["Owner", "Designer"].includes(user?.role) && <AttachStudioFilm m={m} onChange={setSf} />}
      {m.studio_film && <button type="button" onClick={() => { setPlaying(false); setStudio(true); }} className={`${btn} glass`} data-testid="film-studio-btn"><Film className="h-4 w-4" />Studio film</button>}
    </div>}
  </div>;
}

export function LookFilmLoader({ pid, onState }) {
  const [m, setM] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api.get(`/looks/${pid}/film`).then((r) => setM(r.data)).catch((e) => setErr(errMsg(e))); }, [pid]);
  useEffect(() => () => onState && onState({ package_id: null, playing: false, pos: 0 }), []); // eslint-disable-line react-hooks/exhaustive-deps
  if (err) return <p className="text-sm text-red-700" data-testid="film-error">{err}</p>;
  if (!m) return <div className="aspect-video w-full animate-pulse rounded-[22px] bg-white/60" data-testid="film-loading" />;
  return <LookFilm m={m} onState={onState} />;
}
