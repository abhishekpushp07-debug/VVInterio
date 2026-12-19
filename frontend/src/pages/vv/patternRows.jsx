import { PdfDrop } from "./pdfDrop";
import { useCallback, useEffect, useState } from "react";
import { ChevronDown } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { AddPictures, Archived, Details, Grid } from "./patterns";
import { cx } from "./kit";
import { useItemsChanged } from "./fix1Parts";

/* PAT1 on the model page: one row per space — "2 / 10", Add patterns, image-only cards with ⓘ */
export function ModelPatterns({ mid, onChange, stamp }) {
  const [d, setD] = useState(null);
  const [open, setOpen] = useState(null);
  const load = useCallback(() => api.get(`/vv/models/${mid}/patterns`).then((r) => setD(r.data)).catch(() => {}), [mid]);
  useEffect(() => { load(); }, [load, stamp]);
  useItemsChanged(load);
  const done = () => { load(); onChange(); };
  if (!d || !d.spaces.length) return null;
  const order = (sid) => (ids) => api.put(`/vv/models/${mid}/spaces/${sid}/order`, { ids }).then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e)));
  const space = open && d.spaces.find((s) => s.items.some((c) => c.id === open.id));
  return <section className="glass rounded-[24px] p-6" data-testid="vv-patterns">
    <h2 className="mb-5 text-base font-semibold md:text-lg">Patterns</h2>
    <div className="space-y-7">{d.spaces.map((s) => <div key={s.id} id={`vv-target-space-${s.id}`} data-testid={`vv-pattern-space-${s.name}`}>
      <div className="mb-2.5 flex items-center gap-3">
        <span className="text-sm font-semibold">{s.name}</span>
        <span className={cx("text-xs font-semibold", s.count < s.min ? "vv-text" : "text-ink/45")} data-testid={`vv-pattern-count-${s.name}`}>{s.count} / {s.max}</span>
        {d.can_edit && s.count < s.max && <span className="ml-auto flex gap-1.5"><PdfDrop mid={mid} target="patterns" spaceId={s.id} testid={`vv-pattern-pdf-${s.name}`} /><AddPictures path={`/vv/models/${mid}/spaces/${s.id}/patterns`} onDone={done} testid={`vv-pattern-add-${s.name}`} /></span>}
      </div>
      {s.items.length ? <Grid items={s.items} canEdit={d.can_edit} owner="model" onOrder={order(s.id)} open={setOpen} /> : <p className="text-xs text-ink/40">No patterns yet</p>}
      <Archived items={s.archived} canEdit={d.can_edit} onDone={done} />
    </div>)}</div>
    {open && <Details key={open.id + open.asset_id} c={space?.items.find((c) => c.id === open.id) || open} space={space} flats={d.flats} canEdit={d.can_edit} shared={open.source !== "model"}
      onMark={(iid) => api.put(`/vv/models/${mid}/spaces/${space.id}/default`, { item_id: iid })} onClose={() => setOpen(null)} onDone={done} />}
  </section>;
}

/* Shared patterns on a tower or the project, by space name ("From tower" / "From project" on matching model spaces) */
export function SharedPatterns({ kind, oid, onChange, stamp }) {
  const [d, setD] = useState(null);
  const [show, setShow] = useState(false);
  const [open, setOpen] = useState(null);
  const fetch = useCallback(() => api.get(`/vv/shared/${kind}/${oid}/patterns`).then((r) => setD(r.data)).catch(() => {}), [kind, oid]);
  useEffect(() => { fetch(); }, [fetch, stamp]);
  useItemsChanged(fetch);  // stamp changes after an Undo on the page
  const load = () => { fetch(); onChange && onChange(); };  // Recent changes on the page follow
  if (!d) return null;
  const n = d.spaces.reduce((a, s) => a + s.count, 0);
  const space = open && d.spaces.find((s) => s.items.some((c) => c.id === open.id));
  return <section className="glass mt-10 rounded-[24px] p-6" data-testid={`vv-shared-${kind}`}>
    <button onClick={() => setShow(!show)} className="flex w-full items-center justify-between text-left" data-testid={`vv-shared-${kind}-toggle`}>
      <span className="text-base font-semibold md:text-lg">Shared patterns <span className="text-sm font-normal text-ink/45">{n}</span></span>
      <ChevronDown className={cx("h-5 w-5 text-ink/50 transition-transform", show && "rotate-180")} /></button>
    {show && <div className="mt-5 space-y-6">{d.spaces.map((s) => <div key={s.key} data-testid={`vv-shared-space-${s.name}`}>
      <div className="mb-2 flex items-center gap-3"><span className="text-sm font-semibold">{s.name}</span><span className="text-xs text-ink/45">{s.count} / {s.max}</span>
        {d.can_edit && s.count < s.max && <span className="ml-auto"><AddPictures path={`/vv/shared/${kind}/${oid}/patterns?space=${encodeURIComponent(s.name)}`} onDone={load} testid={`vv-shared-add-${s.name}`} /></span>}</div>
      {!!s.items.length && <Grid items={s.items} canEdit={d.can_edit} owner={kind} onOrder={(ids) => api.put(`/vv/shared/${kind}/${oid}/order?space=${encodeURIComponent(s.name)}`, { ids }).then((r) => setD(r.data))} open={setOpen} />}
      <Archived items={s.archived} canEdit={d.can_edit} onDone={load} />
    </div>)}</div>}
    {open && <Details key={open.id + open.asset_id} c={open} space={{ name: space?.name }} canEdit={d.can_edit} onClose={() => setOpen(null)} onDone={load} />}
  </section>;
}
