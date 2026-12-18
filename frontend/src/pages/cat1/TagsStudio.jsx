import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { ArrowDown, ArrowUp } from "lucide-react";
import { api, BASE, errMsg, media } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { PrimaryButton, QuietButton, Segmented } from "../../components/glass";

// CAT1: the Owner's categories and tags — one live list; the Designer reads it
const when = (t) => new Date(t).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const inp = "rounded-lg border border-ink/15 bg-white/70 px-2 py-1 text-sm";
const run = async (p, ok) => { try { const r = await p; if (ok) toast.success(ok); return r.data; } catch (e) { toast.error(errMsg(e)); return null; } };

function RoomPicks({ rooms, value, onChange, id }) {
  return <div className="flex flex-wrap gap-1" data-testid={`tag-rooms-${id}`}>{rooms.map((r) => (
    <label key={r.id} className={`cursor-pointer rounded-full border px-2 py-0.5 text-xs ${value.includes(r.id) ? "border-forest bg-forest/10" : "border-ink/15"}`}>
      <input type="checkbox" className="mr-1 align-middle" checked={value.includes(r.id)} data-testid={`tag-room-${id}-${r.id}`}
        onChange={() => onChange(value.includes(r.id) ? value.filter((x) => x !== r.id) : [...value, r.id])} />{r.name}</label>))}</div>;
}

function DeletePanel({ t, peers, done }) {
  const [u, setU] = useState(null); const [to, setTo] = useState("");
  useEffect(() => { api.get(`/tags/${t.id}/usage`).then((r) => setU(r.data.count)); }, [t.id]);
  const go = async (body) => { if (await run(api.post(`/tags/${t.id}/delete`, body), `“${t.name}” deleted — Undo is in Tag history`)) done(); };
  if (u === null) return null;
  return <div className="mt-2 rounded-lg bg-paper-2 p-2 text-sm" data-testid={`tag-delete-panel-${t.id}`}>
    {u ? <>{u} pictures use “{t.name}”. Move them to <select className={inp} value={to} onChange={(e) => setTo(e.target.value)} data-testid={`tag-move-to-${t.id}`}>
      <option value="">pick a tag</option>{peers.filter((p) => p.id !== t.id).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select>{" "}
      <QuietButton disabled={!to} onClick={() => go({ move_to: to })} data-testid={`tag-move-confirm-${t.id}`}>Move and delete</QuietButton>{" "}
      <QuietButton onClick={() => go({ untag: true })} data-testid={`tag-untag-confirm-${t.id}`}>Leave untagged</QuietButton></>
      : <>No pictures use it. <QuietButton onClick={() => go({})} data-testid={`tag-delete-confirm-${t.id}`}>Delete</QuietButton></>}
  </div>;
}

function UsagePanel({ t }) {
  const [u, setU] = useState(null);
  useEffect(() => { api.get(`/tags/${t.id}/usage?limit=60`).then((r) => setU(r.data)).catch((e) => { toast.error(errMsg(e)); setU({ count: 0, examples: [] }); }); }, [t.id]);
  if (!u) return <div className="lg-skeleton mt-2 h-16 rounded-lg" />;
  const pics = u.examples.filter((x) => x.thumb_url); const rest = u.examples.filter((x) => !x.thumb_url);
  return <div className="mt-2 rounded-lg bg-paper-2 p-2" data-testid={`tag-usage-panel-${t.id}`}>
    <div className="mb-1 text-xs text-ink/60">{u.count} uses of “{t.name}”{u.count > u.examples.length && ` · first ${u.examples.length} shown`}</div>
    <div className="grid grid-cols-6 gap-1 sm:grid-cols-10">{pics.map((x) => <img key={x.kind + x.ref_id + x.field} src={x.asset_id ? media(x.asset_id, "card") : x.thumb_url.startsWith("/") ? `${BASE}${x.thumb_url}` : x.thumb_url} alt={x.title || x.ref_id} title={`${x.title || x.ref_id} · ${x.field}`}
      loading="lazy" onError={(e) => { e.currentTarget.style.display = "none"; }} className="aspect-square w-full rounded bg-ink/5 object-cover" data-testid={`tag-usage-pic-${x.ref_id}`} />)}</div>
    {rest.length > 0 && <div className="mt-1 text-xs text-ink/55">{rest.map((x) => `${x.kind.replace("_", " ")} ${x.ref_id}`).slice(0, 12).join(" · ")}</div>}
  </div>;
}

function TagRow({ t, i, list, rooms, owner, reload, n }) {
  const [ed, setEd] = useState(null); const [panel, setPanel] = useState("");
  const move = async (d) => { const ids = list.map((x) => x.id); [ids[i], ids[i + d]] = [ids[i + d], ids[i]]; if (await run(api.post("/tags/reorder", { group: t.group, ids }))) reload(); };
  const save = async () => { if (await run(api.patch(`/tags/${t.id}`, ed), "Saved")) { setEd(null); reload(); } };
  const merge = async (into) => { if (into && window.confirm(`Merge “${t.name}” into “${list.find((p) => p.id === into)?.name}”? Its pictures move; Undo is in Tag history.`) && await run(api.post(`/tags/${t.id}/merge`, { into }), "Merged — the old name now finds the kept tag")) reload(); };
  const roomName = (id) => rooms.find((r) => r.id === id)?.name || id;
  return <li className="border-b border-ink/10 py-2" data-testid={`tag-row-${t.id}`}>
    <div className="flex flex-wrap items-center gap-2">
      {owner && <span className="flex"><button disabled={i === 0} onClick={() => move(-1)} data-testid={`tag-up-${t.id}`}><ArrowUp className="h-4 w-4" /></button>
        <button disabled={i === list.length - 1} onClick={() => move(1)} data-testid={`tag-down-${t.id}`}><ArrowDown className="h-4 w-4" /></button></span>}
      {ed ? <><input className={inp} value={ed.name} onChange={(e) => setEd({ ...ed, name: e.target.value })} data-testid={`tag-name-input-${t.id}`} />
        <input className={inp} placeholder="Hindi name" value={ed.name_hi || ""} onChange={(e) => setEd({ ...ed, name_hi: e.target.value })} data-testid={`tag-hindi-input-${t.id}`} /></>
        : <span className="font-medium" data-testid={`tag-name-${t.id}`}>{t.name}{t.name_hi && <span className="ml-2 text-ink/55">{t.name_hi}</span>}</span>}
      <button className="rounded-full bg-ink/5 px-2 text-xs hover:bg-ink/10" onClick={() => setPanel(panel === "use" ? "" : "use")} data-testid={`tag-count-${t.id}`}>{n || 0} uses</button>
      {t.fit_room && <span className="rounded-full bg-sky/20 px-2 text-xs" data-testid={`tag-fit-${t.id}`}>used for fitting designs</span>}
      {t.aliases?.length > 0 && <span className="text-xs text-ink/45">also: {t.aliases.join(", ")}</span>}
      {owner && <span className="ml-auto flex gap-1">
        {ed ? <><PrimaryButton onClick={save} data-testid={`tag-save-${t.id}`}>Save</PrimaryButton><QuietButton onClick={() => setEd(null)}>Cancel</QuietButton></>
          : <QuietButton onClick={() => setEd({ name: t.name, name_hi: t.name_hi, ...(t.rooms ? { rooms: t.rooms } : {}) })} data-testid={`tag-edit-${t.id}`}>Rename</QuietButton>}
        <select className={inp} value="" onChange={(e) => merge(e.target.value)} data-testid={`tag-merge-${t.id}`}><option value="">Merge into…</option>
          {list.filter((p) => p.id !== t.id).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select>
        <QuietButton onClick={() => (t.fit_room ? toast.error("This room is used for fitting designs. Rename it instead.") : setPanel(panel ? "" : "del"))} data-testid={`tag-delete-${t.id}`}>Delete</QuietButton></span>}
    </div>
    {t.rooms && (ed?.rooms ? <RoomPicks rooms={rooms} value={ed.rooms} onChange={(v) => setEd({ ...ed, rooms: v })} id={t.id} />
      : <div className="mt-1 text-xs text-ink/55" data-testid={`tag-room-list-${t.id}`}>{t.rooms.map(roomName).join(" · ")}</div>)}
    {panel === "use" && <UsagePanel t={t} />}
    {panel === "del" && <DeletePanel t={t} peers={list} done={() => { setPanel(""); reload(); }} />}
  </li>;
}

function AddTag({ group, rooms, reload }) {
  const [name, setName] = useState(""); const [rs, setRs] = useState([]);
  const add = async () => { if (await run(api.post("/tags", { group, name, ...(group === "categories" ? { rooms: rs } : {}) }), `“${name}” added`)) { setName(""); setRs([]); reload(); } };
  return <div className="mb-4 space-y-2 rounded-xl bg-white/60 p-3" data-testid="tag-add-form">
    <div className="flex gap-2"><input className={`${inp} flex-1`} placeholder="New tag name" value={name} onChange={(e) => setName(e.target.value)} data-testid="tag-add-name" />
      <PrimaryButton disabled={!name.trim()} onClick={add} data-testid="tag-add-submit">Add</PrimaryButton></div>
    {group === "categories" && <RoomPicks rooms={rooms} value={rs} onChange={setRs} id="new" />}
  </div>;
}

function History({ owner, reload, tick }) {
  const [h, setH] = useState([]); const [n, setN] = useState(100);
  useEffect(() => { api.get(`/tags/history?limit=${n}`).then((r) => setH(r.data)); }, [tick, n]);
  const undo = async (x) => { if (await run(api.post(`/tags/history/${x.id}/undo`), "Undone")) reload(); };
  const say = (x) => x.action === "rename" ? `${x.before?.name} → ${x.after?.name}` : x.action === "merge" ? `${x.before?.name} merged` : x.action === "delete" ? `${x.before?.name} deleted${x.moved ? ` (${x.moved} moved)` : ""}` : x.action === "add" ? `${x.after?.name} added`
    : x.action === "reorder" ? `${x.group} reordered` : x.action === "undo" ? `undid ${x.after?.action}${x.after?.name ? ` of ${x.after.name}` : x.after?.group ? ` of ${x.after.group}` : ""}` : x.action === "edit" ? `${Object.keys(x.after || {}).join(", ")} changed` : x.action;
  return <ul className="space-y-1 text-sm" data-testid="tag-history">{h.map((x) => <li key={x.id} className="flex items-center gap-2" data-testid={`tag-history-${x.id}`}>
    <span className="w-28 text-xs text-ink/50">{when(x.at)}</span><span className="text-ink/60">{x.by}</span><span className="flex-1">{say(x)}{x.undone_at && " · undone"}</span>
    {owner && x.can_undo && <QuietButton onClick={() => undo(x)} data-testid={`tag-undo-${x.id}`}>Undo</QuietButton>}</li>)}
    {h.length >= n && <li><QuietButton onClick={() => setN(n + 100)} data-testid="tag-history-more">Show older</QuietButton></li>}</ul>;
}

export default function TagsStudio() {
  const { user } = useAuth(); const owner = user?.role === "Owner";
  const [d, setD] = useState(null); const [g, setG] = useState("categories"); const [view, setView] = useState("tags"); const [tick, setTick] = useState(0); const [un, setUn] = useState([]); const [ig, setIg] = useState([]); const [cnt, setCnt] = useState({});
  const reload = useCallback(() => { api.get("/tags").then((r) => setD(r.data)); api.get("/tags/counts").then((r) => setCnt(r.data)); setTick((x) => x + 1); }, []);
  useEffect(() => { reload(); api.get("/tags/unmapped").then((r) => setUn(r.data)); api.get("/tags/ignored").then((r) => setIg(r.data)); }, [reload]);
  if (!d) return <div className="p-8 text-ink/60" data-testid="tags-loading">Loading…</div>;
  const grp = d.groups.find((x) => x.id === g); const rooms = d.groups.find((x) => x.id === "rooms").tags;
  return <div className="mx-auto max-w-5xl p-6" data-testid="tags-studio">
    <h1 className="font-display text-4xl">Categories &amp; tags</h1>
    <p className="mb-4 text-sm text-ink/60">One live list for pictures, filters and Move to…. {owner ? "Rename, reorder, merge or delete — Undo works for 30 days." : "Read only — only the Owner changes tags."}</p>
    <Segmented value={view} onChange={setView} options={[{ value: "tags", label: "Tags" }, { value: "history", label: "Tag history" }, { value: "unmapped", label: `Unmapped (${un.length})` }, { value: "ignored", label: `Ignored (${ig.length})` }]} testid="tags-view" />
    {view === "tags" && <>
      <div className="my-4"><Segmented value={g} onChange={setG} options={d.groups.map((x) => ({ value: x.id, label: `${x.name} (${x.tags.length})` }))} testid="tags-group" /></div>
      {owner && <AddTag group={g} rooms={rooms} reload={reload} />}
      <ul data-testid={`tag-list-${g}`}>{grp.tags.map((t, i) => <TagRow key={t.id} t={t} i={i} list={grp.tags} rooms={rooms} owner={owner} reload={reload} n={cnt[t.id]} />)}</ul></>}
    {view === "history" && <div className="mt-4"><History owner={owner} reload={reload} tick={tick} /></div>}
    {view === "unmapped" && <ul className="mt-4 space-y-1 text-sm" data-testid="tags-unmapped">{un.map((u) => <li key={`${u.group}|${u.value}`} data-testid={`tags-unmapped-${u.value}`}>
      <b>{u.value}</b> <span className="text-ink/55">({u.group}, {u.count} uses in {u.fields.join(", ")})</span></li>)}
      {!un.length && <li className="text-ink/55" data-testid="tags-unmapped-none">Every existing value is mapped.</li>}
      <li className="pt-2 text-xs text-ink/50">Add a tag or merge the value into one as an alias, then the next migration run maps it.</li></ul>}
    {view === "ignored" && <ul className="mt-4 space-y-1 text-sm" data-testid="tags-ignored">
      {[...new Set(ig.map((u) => u.reason))].map((why) => [<li key={why} className="pt-2 font-medium" data-testid={`tags-ignored-list-${why.includes("media") ? "media" : "design"}`}>{why}</li>,
        ...ig.filter((u) => u.reason === why).map((u) => <li key={`${u.group}|${u.value}`} data-testid={`tags-ignored-${u.value}`}><b>{u.value}</b> <span className="text-ink/55">({u.count} uses in {u.fields.join(", ")})</span></li>)])}
      <li className="pt-2 text-xs text-ink/50">Fit design ids such as modern-1 or royal-3 name designs, and media types such as picture or pano say what a file is, not what is in it, so neither is mapped.</li></ul>}
  </div>;
}
