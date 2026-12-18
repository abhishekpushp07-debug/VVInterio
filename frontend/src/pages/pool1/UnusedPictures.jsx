import { useCallback, useEffect, useState } from "react";
import { MapPin } from "lucide-react";
import { toast } from "sonner";
import { api, BASE, errMsg } from "../../lib/api";
import { PageHead, PrimaryButton, QuietButton } from "../../components/glass";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "../../components/ui/dialog";
import { TagSelects, useSpecTags } from "../../components/spec1/TagSelects";

const src = (u) => (u?.startsWith("/api/") ? `${BASE}${u}` : u);

// "Add to a place…": a society, then (optionally) a tower and a flat — the picture becomes a Specific item there
function PlaceDialog({ pic, tags, onClose, onDone }) {
  const [socs, setSocs] = useState([]);
  const [soc, setSoc] = useState(null);
  const [tower, setTower] = useState(null);
  const [flat, setFlat] = useState("");
  const [t, setT] = useState({ category_id: pic.category_id || "", room_id: pic.room_id || "", level: "any" });
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.get("/sim/societies").then((r) => setSocs(r.data.societies || r.data || [])).catch(() => setSocs([])); }, []);
  const pickSoc = (id) => { setTower(null); setFlat(""); if (id) api.get(`/sim/societies/${id}`).then((r) => setSoc({ ...r.data, sid: id })); else setSoc(null); };
  const pickTower = (id) => { setFlat(""); if (id) api.get(`/sim/towers/${id}`).then((r) => setTower({ ...r.data, tid: id })); else setTower(null); };
  const place = flat ? ["flat", flat] : tower ? ["tower", tower.tid] : soc ? ["project", soc.sid] : null;
  const go = async () => {
    setBusy(true);
    try { await api.post(`/pool/unused/${pic.id}/place`, { kind: place[0], place_id: place[1], ...t }); toast.success("Added as a Specific picture"); onDone(); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  const sel = "glass h-11 w-full rounded-xl px-3 text-sm";
  return <Dialog open onOpenChange={(o) => !o && onClose()}><DialogContent data-testid="unused-place-dialog">
    <DialogHeader><DialogTitle>Add to a place</DialogTitle><DialogDescription>The picture becomes a Specific picture on the society, tower or flat you choose.</DialogDescription></DialogHeader>
    <img src={src(pic.thumb)} alt="" className="max-h-48 w-full rounded-2xl object-cover" />
    <select className={sel} onChange={(e) => pickSoc(e.target.value)} defaultValue="" data-testid="unused-place-society"><option value="">Society…</option>{socs.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select>
    {soc && <select className={sel} onChange={(e) => pickTower(e.target.value)} defaultValue="" data-testid="unused-place-tower"><option value="">Whole society</option>{(soc.towers || []).map((x) => <option key={x.id} value={x.id}>Tower {x.code}</option>)}</select>}
    {tower && <select className={sel} value={flat} onChange={(e) => setFlat(e.target.value)} data-testid="unused-place-flat"><option value="">Whole tower</option>{(tower.flats || []).map((x) => <option key={x.id} value={x.id}>{x.code}</option>)}</select>}
    <TagSelects tags={tags} value={t} onChange={(p) => setT({ ...t, ...p })} testid="unused-place-tags" />
    <div className="flex gap-2"><PrimaryButton onClick={go} loading={busy} disabled={!place || !t.category_id} data-testid="unused-place-save">Add here</PrimaryButton><QuietButton onClick={onClose} data-testid="unused-place-cancel">Cancel</QuietButton></div>
  </DialogContent></Dialog>;
}

// POOL1 REQ-1431: approved stored pictures that no board, design slot or Specific item uses
export default function UnusedPictures() {
  const [d, setD] = useState(null);
  const [page, setPage] = useState(0);
  const [pick, setPick] = useState(null);
  const tags = useSpecTags(true);
  const load = useCallback(() => api.get("/pool/unused", { params: { page, per: 48 } }).then((r) => setD(r.data)).catch((e) => setD({ error: errMsg(e) })), [page]);
  useEffect(() => { load(); }, [load]);
  return <div className="space-y-6" data-testid="unused-page">
    <PageHead eyebrow="Studio" title="Unused pictures" testid="unused-head"><p className="text-sm text-ink/60" data-testid="unused-count">{d && !d.error ? `${d.total} approved pictures not on any board, design or Specific place yet` : ""}</p></PageHead>
    {d?.error && <p className="text-sm text-ink/60" data-testid="unused-error">Unused pictures are for the owner and designers.</p>}
    {d && !d.error && <ul className="grid grid-cols-2 gap-4 sm:grid-cols-3 xl:grid-cols-5">{d.items.map((x) => <li key={x.id} className="glass overflow-hidden rounded-[20px]" data-testid={`unused-${x.id}`}>
      <img src={src(x.thumb)} alt={x.title} loading="lazy" className="aspect-[4/3] w-full object-cover" />
      <div className="space-y-1 p-3"><div className="line-clamp-2 text-sm text-ink">{x.title}</div>
        <div className="text-xs text-ink/55" data-testid={`unused-${x.id}-meta`}>{[x.categories.map((c) => c.name).join(", ") || "No category", x.room || "No room", x.label].join(" · ")}</div>
        <QuietButton onClick={() => setPick(x)} className="whitespace-nowrap text-xs" data-testid={`unused-${x.id}-add`}><MapPin className="h-4 w-4" />Add to place…</QuietButton></div></li>)}</ul>}
    {d && !d.error && d.total > 48 && <div className="flex justify-center gap-2"><QuietButton disabled={!page} onClick={() => setPage(page - 1)} data-testid="unused-prev">Previous</QuietButton>
      <span className="self-center text-sm text-ink/60">Page {page + 1} of {Math.ceil(d.total / 48)}</span><QuietButton disabled={(page + 1) * 48 >= d.total} onClick={() => setPage(page + 1)} data-testid="unused-next">Next</QuietButton></div>}
    {pick && <PlaceDialog pic={pick} tags={tags} onClose={() => setPick(null)} onDone={() => { setPick(null); load(); }} />}
  </div>;
}
