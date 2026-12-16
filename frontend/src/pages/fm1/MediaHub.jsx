import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Play, Plus, RefreshCw, Trash2, X } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { Chip, PageHead, PrimaryButton, QuietButton, Segmented } from "../../components/glass";
import { imgUrl } from "../../components/viewer/Viewer";
import { downloadTourFile, isFilm, Player } from "../../components/fm1/Walkthrough";

const inp = "glass-well min-h-[44px] rounded-full px-4 text-sm";
const when = (s) => (s ? new Date(s).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "never");

function Rooms({ t, onSaved }) {
  const [rows, setRows] = useState(t.rooms.map((r) => ({ name: r.name, url: r.url })));
  const save = async () => { try { const r = await api.patch(`/fm1/tours/${t.id}`, { rooms: rows.filter((x) => x.name.trim() && x.url.trim()) }); toast.success("Room links saved"); setRows(r.data.rooms.map((x) => ({ name: x.name, url: x.url }))); onSaved(r.data); } catch (e) { toast.error(errMsg(e)); } };
  return <div className="space-y-2" data-testid={`hub-rooms-${t.id}`}>
    <div className="text-xs font-semibold text-ink/60">Room links (optional) — e.g. Living → ?room=1</div>
    {rows.map((r, i) => <div key={i} className="flex flex-wrap gap-2">
      <input className={`${inp} w-40`} value={r.name} placeholder="Room" aria-label="Room name" onChange={(e) => setRows(rows.map((x, j) => (j === i ? { ...x, name: e.target.value } : x)))} data-testid={`hub-room-name-${t.id}-${i}`} />
      <input className={`${inp} min-w-0 flex-1`} value={r.url} placeholder="?room=1 or a full https link" aria-label="Room link" onChange={(e) => setRows(rows.map((x, j) => (j === i ? { ...x, url: e.target.value } : x)))} data-testid={`hub-room-url-${t.id}-${i}`} />
      <button type="button" onClick={() => setRows(rows.filter((_, j) => j !== i))} aria-label="Remove room link" className="rounded-full p-2 hover:bg-paper-2" data-testid={`hub-room-remove-${t.id}-${i}`}><Trash2 className="h-4 w-4" /></button></div>)}
    <div className="flex gap-2"><QuietButton onClick={() => setRows([...rows, { name: "", url: "" }])} data-testid={`hub-room-add-${t.id}`}><Plus className="h-4 w-4" />Add room</QuietButton>
      <PrimaryButton onClick={save} data-testid={`hub-room-save-${t.id}`}>Save room links</PrimaryButton></div>
  </div>;
}

function Files({ t }) {
  const [lay, setLay] = useState(t.flat_types?.[0]?.id || "");
  const use = async (f) => {
    try {
      const r = await api.post(`/fm1/tours/${t.id}/files/${f.id}/use-as-plan`, { layout_id: lay });
      const undo = async () => { try { if (r.data.previous_id) await api.post(`/plans/${r.data.previous_id}/restore`); else await api.delete(`/plans/${r.data.id}`); toast.success("Undone — the earlier plan is back"); } catch (e) { toast.error(errMsg(e)); } };
      toast.success(`${f.name} is now the 2D plan of ${t.flat_types.find((x) => x.id === lay)?.code}`, { duration: 10000, action: { label: "Undo", onClick: undo } });
    } catch (e) { toast.error(errMsg(e)); }
  };
  return <div className="space-y-2" data-testid={`hub-files-${t.id}`}>
    <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-ink/60">Files in this tour (our copies)
      {t.flat_types?.length > 1 && <select value={lay} onChange={(e) => setLay(e.target.value)} className="glass-well min-h-[36px] rounded-full px-3 text-xs" aria-label="Flat type for Use as 2D plan" data-testid={`hub-files-type-${t.id}`}>
        {t.flat_types.map((x) => <option key={x.id} value={x.id}>{x.code}</option>)}</select>}</div>
    {t.files.map((f) => <div key={f.id} className="flex flex-wrap items-center gap-2 rounded-2xl bg-white/60 p-2 text-sm" data-testid={`hub-file-${f.id}`}>
      <span className="min-w-0 flex-1 truncate font-semibold">{f.name}</span><span className="text-xs text-ink/60">{Math.round(f.bytes / 1024)} KB</span>
      <QuietButton onClick={() => downloadTourFile(t.id, f)} data-testid={`hub-file-download-${f.id}`}>Download</QuietButton>
      {t.flat_types?.length ? <QuietButton onClick={() => use(f)} data-testid={`hub-file-use-plan-${f.id}`}>Use as 2D plan{t.flat_types.length === 1 ? ` · ${t.flat_types[0].code}` : ""}</QuietButton>
        : <span className="text-xs text-ink/55">Link the tour to a flat type to use this as its plan</span>}
    </div>)}
  </div>;
}

function Item({ it, reload }) {
  const [t, setT] = useState(it);
  const check = async () => { try { const r = await api.post(`/fm1/tours/${t.id}/check`); setT({ ...t, ...r.data }); toast.success(r.data.embed.message); } catch (e) { toast.error(errMsg(e)); } };
  const [title, setTitle] = useState(it.title);
  const rename = async () => { try { const r = await api.patch(`/fm1/tours/${t.id}`, { title }); setT({ ...t, ...r.data }); toast.success("Title saved"); } catch (e) { toast.error(errMsg(e)); } };
  const [play, setPlay] = useState(false);
  const archive = async () => { try { await api.patch(`/fm1/tours/${t.id}`, { archived: true }); toast.success("Archived — flats stop getting it"); reload(); } catch (e) { toast.error(errMsg(e)); } };
  return <article className="glass space-y-3 rounded-[26px] p-4" data-testid={`hub-item-${t.id}`}>
    <div className="flex flex-wrap items-start gap-3">
      {t.cover_asset || t.cover ? <img src={t.cover_asset ? imgUrl(t.cover_asset, "thumb") : t.cover} alt="" className="h-16 w-28 rounded-xl object-cover" /> : <div className="h-16 w-28 rounded-xl bg-paper-2" />}
      <div className="min-w-0 flex-1">{t.media === "tour" ? <div className="flex flex-wrap gap-2"><input className={`${inp} min-w-0 flex-1 font-semibold`} value={title} onChange={(e) => setTitle(e.target.value)} aria-label="Title" data-testid={`hub-title-${t.id}`} />
          {title.trim() && title !== t.title && <QuietButton onClick={rename} data-testid={`hub-title-save-${t.id}`}>Save title</QuietButton>}</div> : <div className="font-semibold text-ink">{t.title}</div>}
        <div className="text-xs text-ink/60">{t.type} · {t.provider} · Plays for {t.plays_for} {t.plays_for === 1 ? "flat" : "flats"}</div>
        <div className="truncate text-xs text-ink/50">{t.url}</div></div>
      <div className="flex flex-wrap gap-1.5">
        <Chip tone={t.embed?.ok ? "ok" : "pink"} data-testid={`hub-embed-${t.id}`}>{t.embed?.message}</Chip>
        {t.health && t.health.ok === false && <Chip tone="danger" data-testid={`hub-broken-${t.id}`}>Broken · {t.health.status || "no answer"}</Chip>}</div>
    </div>
    {t.media === "tour" && <div className="flex flex-wrap items-center gap-2">
      <QuietButton onClick={() => setPlay(!play)} data-testid={`hub-play-${t.id}`}>{play ? <><X className="h-4 w-4" />Close player</> : <><Play className="h-4 w-4" />{t.type === "Video" ? "Play film" : "Open walkthrough"}</>}</QuietButton>
      {t.rooms?.length > 0 && <span className="text-xs text-ink/60" data-testid={`hub-views-count-${t.id}`}>{t.rooms.length} view links</span>}</div>}
    {play && <div data-testid={`hub-player-${t.id}`}><Player t={t} /></div>}
    {t.media === "tour" && t.files?.length > 0 && <Files t={t} />}
    {t.media === "tour" && <>{!isFilm(t.url) && <Rooms t={t} onSaved={(x) => setT({ ...t, ...x })} />}
      <div className="flex flex-wrap gap-2"><QuietButton onClick={check} data-testid={`hub-check-${t.id}`}><RefreshCw className="h-4 w-4" />Check link</QuietButton>
        <QuietButton onClick={archive} data-testid={`hub-archive-${t.id}`}>Archive</QuietButton></div></>}
  </article>;
}

function Library() {
  const [d, setD] = useState(null);
  const [url, setUrl] = useState("");
  const load = useCallback(() => api.get("/fm1/library").then((r) => setD(r.data.items)), []);
  useEffect(() => { load(); }, [load]);
  const add = async () => { try { const r = await api.post("/fm1/tours", { url }); toast.success(`${r.data.title} — ${r.data.embed.message}`); setUrl(""); load(); } catch (e) { toast.error(errMsg(e)); } };
  if (!d) return <div className="h-64 lg-skeleton rounded-3xl" />;
  return <div className="space-y-4">
    <div className="flex flex-wrap gap-2"><input className={`${inp} min-w-[240px] flex-1`} value={url} onChange={(e) => setUrl(e.target.value)} placeholder="Paste a walkthrough / 360 tour / Vimeo / Drive link (YouTube films stay on the Films page)" aria-label="New link" data-testid="hub-add-url" />
      <PrimaryButton disabled={!url.trim()} onClick={add} data-testid="hub-add-save">Add to library</PrimaryButton></div>
    <div className="space-y-3" data-testid="hub-library">{d.map((it) => <Item key={`${it.media}-${it.id}`} it={it} reload={load} />)}</div>
  </div>;
}

function Broken() {
  const [d, setD] = useState(null);
  const load = () => api.get("/fm1/broken").then((r) => setD(r.data));
  useEffect(() => { load(); }, []);
  const now = async () => { setD(null); try { setD((await api.post("/fm1/broken/check")).data); } catch (e) { toast.error(errMsg(e)); load(); } };
  if (!d) return <div className="h-40 lg-skeleton rounded-3xl" />;
  return <div className="space-y-3" data-testid="hub-broken">
    <div className="flex flex-wrap items-center gap-3 text-sm text-ink/70">Checked daily · last check <b data-testid="hub-last-check">{when(d.last_check)}</b>
      <QuietButton onClick={now} data-testid="hub-check-all"><RefreshCw className="h-4 w-4" />Check all now</QuietButton></div>
    {d.broken.length === 0 ? <p className="glass rounded-3xl p-5 text-sm" data-testid="hub-broken-none">No broken links.</p> :
      d.broken.map((x) => <div key={x.id} className="glass flex flex-wrap items-center gap-3 rounded-2xl p-3 text-sm" data-testid={`hub-broken-row-${x.id}`}>
        <b className="flex-1">{x.title}</b><span className="text-ink/60">{x.type} · {x.provider}</span><Chip tone="danger">{x.health.status ? `HTTP ${x.health.status}` : "No answer"}</Chip>
        <span className="text-xs text-ink/60">Plays for {x.plays_for} flats</span></div>)}
  </div>;
}

function Analytics() {
  const [rows, setRows] = useState(null);
  useEffect(() => { api.get("/fm1/analytics").then((r) => setRows(r.data.rows)); }, []);
  if (!rows) return <div className="h-40 lg-skeleton rounded-3xl" />;
  return <div className="glass overflow-x-auto rounded-3xl" data-testid="hub-analytics"><table className="w-full min-w-[520px] text-sm">
    <thead><tr className="text-left text-[11px] uppercase tracking-[0.14em] text-ink/60"><th className="p-3">Title</th><th className="p-3">Type</th><th className="p-3 text-right">Opens</th><th className="p-3 text-right">Minutes watched</th></tr></thead>
    <tbody>{rows.map((r) => <tr key={`${r.media}-${r.id}`} className="border-t border-ink/5" data-testid={`hub-analytics-row-${r.id}`}><td className="p-3 font-semibold">{r.title}</td><td className="p-3">{r.type}</td>
      <td className="p-3 text-right tabular-nums">{r.opens}</td><td className="p-3 text-right tabular-nums">{r.minutes}</td></tr>)}</tbody></table></div>;
}

export default function MediaHub() {
  const { user } = useAuth();
  const [tab, setTab] = useState("library");
  if (!["Owner", "Designer"].includes(user?.role)) return <div className="glass rounded-[26px] p-8" data-testid="hub-no-access">Only the Owner or a Designer can manage films and walkthroughs.</div>;
  return <div className="space-y-6" data-testid="media-hub">
    <PageHead eyebrow="Present · media" title="Films & walkthroughs" testid="hub-title" />
    <Segmented testid="hub-tabs" value={tab} onChange={setTab} options={[{ value: "library", label: "Library" }, { value: "broken", label: "Broken links" }, { value: "analytics", label: "Opens & minutes" }]} />
    {tab === "library" && <Library />}{tab === "broken" && <Broken />}{tab === "analytics" && <Analytics />}
  </div>;
}
