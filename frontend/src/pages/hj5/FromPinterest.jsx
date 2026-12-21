import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Loader2 } from "lucide-react";
import { api, errWithRef } from "../../lib/api";
import { Toggle } from "../../components/kit";

// HJ5: Studio → Home Jewels → "From Pinterest" (Owner). Read-only on Pinterest; nothing is approved here.
const BTN = "rounded-full border border-ink/15 px-4 py-1.5 text-xs font-semibold text-ink transition-colors hover:bg-ink/5 disabled:opacity-50";

function BoardRow({ b, cats, onMap }) {
  return <li className="flex flex-wrap items-center gap-3 py-2" data-testid={`pin-board-${b.id}`}>
    <span className="min-w-0 flex-1 truncate text-sm text-ink">{b.name}</span>
    <span className="text-xs text-ink/55" data-testid={`pin-board-count-${b.id}`}>{b.pin_count} pins</span>
    <select value={b.category} onChange={(e) => onMap(b.id, e.target.value)} className="rounded-lg border border-ink/15 bg-transparent px-2 py-1 text-xs" data-testid={`pin-board-cat-${b.id}`}>
      {cats.map((c) => <option key={c.key} value={c.key}>{c.name}</option>)}
    </select>
  </li>;
}

function Last({ last }) {
  if (!last) return null;
  const parts = ["queued", "ready", "rejected"].filter((k) => last[k] !== undefined).map((k) => `${last[k]} ${k}`);
  return <p className="mt-3 text-xs text-ink/55" data-testid="pin-last-run">Last run · Ref {last.ref} · {parts.join(" · ")}{last.stopped ? ` · stopped: ${last.stopped}` : ""}</p>;
}

export function FromPinterest() {
  const [d, setD] = useState(null);
  const [busy, setBusy] = useState("");
  const [rep, setRep] = useState(null);
  const load = () => api.get("/hj5/pinterest").then((r) => setD(r.data), (e) => toast.error(errWithRef(e, "Couldn't load Pinterest")));
  useEffect(() => { load(); }, []);
  if (!d) return null;
  const act = (k, fn) => { setBusy(k); fn().finally(() => setBusy("")); };
  const map = (id, category) => api.put("/hj5/pinterest/map", { board_id: id, category }).then(() => { toast.success("Category saved"); load(); }, (e) => toast.error(errWithRef(e, "Couldn't save")));
  const show = (v) => api.put("/hj5/pinterest/show", { show: v }).then((r) => { setD({ ...d, show: r.data.show }); toast.success(v ? "Pinterest jewels show in meetings" : "Pinterest jewels are hidden from meetings"); }, (e) => toast.error(errWithRef(e, "Couldn't change it")));
  const check = () => act("check", () => api.post("/hj5/pinterest/check").then((r) => setRep(r.data), (e) => toast.error(errWithRef(e, "Couldn't check boards"))));
  const bring = () => act("bring", () => api.post("/hj5/pinterest/bring").then((r) => { toast.success(`${r.data.queued} pins going to review · Ref ${r.data.ref}`); load(); }, (e) => toast.error(errWithRef(e, "Couldn't start"))));
  return <section className="glass mb-4 rounded-2xl px-5 py-4" data-testid="pin-card">
    <div className="flex flex-wrap items-center gap-4">
      <div className="min-w-0"><b className="text-sm text-ink">From Pinterest</b><p className="text-xs text-ink/55">Pins from your “VV ·” boards go through the same checks into review</p></div>
      <div className="ml-auto flex items-center gap-2 text-xs text-ink/70">Show Pinterest jewels<Toggle checked={!!d.show} onChange={show} label="Show Pinterest jewels" testid="pin-show-toggle" /></div>
    </div>
    {!d.connected ? <p className="mt-3 text-sm text-ink/60" data-testid="pin-not-connected">Pinterest isn’t connected yet.</p>
      : d.error ? <p className="mt-3 text-sm text-red-700" data-testid="pin-error">{d.error}</p>
      : d.boards.length === 0 ? <p className="mt-3 text-sm text-ink/60" data-testid="pin-empty">No VV boards yet. On Pinterest, create boards named ‘VV · Lamps’, ‘VV · Vases’… and save pins to them.</p>
      : <>
        <ul className="mt-2 divide-y divide-ink/10" data-testid="pin-boards">{d.boards.map((b) => <BoardRow key={b.id} b={b} cats={d.cats} onMap={map} />)}</ul>
        <div className="mt-3 flex flex-wrap gap-2">
          <button className={BTN} disabled={!!busy} onClick={check} data-testid="pin-check-btn">{busy === "check" && <Loader2 className="mr-1 inline h-3 w-3 animate-spin" />}Check boards</button>
          <button className={BTN} disabled={!!busy} onClick={bring} data-testid="pin-bring-btn">{busy === "bring" && <Loader2 className="mr-1 inline h-3 w-3 animate-spin" />}Bring into review</button>
        </div>
        {rep && <p className="mt-3 text-xs text-ink/70" data-testid="pin-check-result">{rep.new} new · {rep.duplicate} duplicates · {rep.small} too small</p>}
      </>}
    <Last last={d.last} />
  </section>;
}
