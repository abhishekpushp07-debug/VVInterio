import { useCallback, useEffect, useState } from "react";
import { ChevronDown } from "lucide-react";
import { toast } from "sonner";
import { useItemsChanged } from "./fix1Parts";
import { api, errMsg } from "../../lib/api";
import { AddCategories, CategoryBlock, saveOrder } from "./categories";
import { PdfDrop } from "./pdfDrop";
import { cx } from "./kit";

/* PROD1 on the model page: space chips → that space's product categories (loaded per space) */
export function ModelProducts({ mid, onChange, stamp }) {
  const [sum, setSum] = useState(null);
  const [sid, setSid] = useState(null);
  const [d, setD] = useState(null);
  const loadSum = useCallback(() => api.get(`/vv/models/${mid}/products`).then((r) => { setSum(r.data); setSid((x) => x || r.data.spaces[0]?.id); }).catch(() => {}), [mid]);
  const loadSpace = useCallback(() => sid && api.get(`/vv/models/${mid}/spaces/${sid}/products`).then((r) => setD(r.data)).catch(() => {}), [mid, sid]);
  useItemsChanged(useCallback(() => { loadSum(); loadSpace(); }, [loadSum, loadSpace]));
  useEffect(() => { loadSum(); }, [loadSum, stamp]);
  useEffect(() => { loadSpace(); }, [loadSpace, stamp]);
  if (!sum || !sum.spaces.length) return null;
  const reload = () => { loadSum(); loadSpace(); onChange && onChange(); };
  const add = async (names) => { try { setD((await api.post(`/vv/models/${mid}/spaces/${sid}/categories`, { names })).data); toast.success("Categories added"); loadSum(); onChange && onChange(); return true; } catch (e) { toast.error(errMsg(e)); return false; } };
  const cats = d?.space.id === sid ? d.categories : [];
  return <section className="glass rounded-[24px] p-6" data-testid="vv-products">
    <h2 className="mb-4 text-base font-semibold md:text-lg">Products</h2>
    <div className="mb-5 flex flex-wrap gap-1.5">{sum.spaces.map((s) => {
      const short = s.categories.filter((c) => c.count < c.min).length;
      return <button key={s.id} onClick={() => setSid(s.id)} className={cx("vv-quiet rounded-full px-3 py-1.5 text-xs font-semibold", s.id === sid && "vv-tab-on")} data-testid={`vv-prod-space-${s.name}`}>
        {s.name}<span className="ml-1.5 opacity-60">{s.categories.length}</span>{short > 0 && <span className={cx("ml-1", s.id === sid ? "opacity-80" : "vv-text")} data-testid={`vv-prod-space-short-${s.name}`}>·{short}</span>}</button>;
    })}</div>
    {d && d.space.id === sid && <div className="space-y-4">
      {d.can_edit && <div className="flex flex-wrap items-start gap-2"><AddCategories key={sid + cats.length} suggestions={d.space.suggestions} existing={cats.map((c) => c.name)} onAdd={add} testid="vv-prod-add-cats" />
        <PdfDrop mid={mid} target="sort" spaceId={sid} label="Sort a PDF into categories" testid="vv-prod-pdf-sort" /></div>}
      {!cats.length && <p className="text-xs text-ink/45" data-testid="vv-prod-none">No product categories in {d.space.name} — that's fine if it needs none.</p>}
      {cats.map((c, i) => <CategoryBlock key={c.id} c={c} i={i} n={cats.length} canEdit={d.can_edit} space={d.space} flats={d.flats} pdf={d.can_edit ? { mid, spaceId: sid } : null} onMove={(dd) => saveOrder(cats, i, dd, reload)} reload={reload} />)}
    </div>}
  </section>;
}

/* Shared categories + products on a tower or the project, by space name ("From tower" / "From project" on matching model categories) */
export function SharedProducts({ kind, oid, onChange, stamp }) {
  const [d, setD] = useState(null);
  const [show, setShow] = useState(false);
  const fetch = useCallback(() => api.get(`/vv/shared/${kind}/${oid}/products`).then((r) => setD(r.data)).catch(() => {}), [kind, oid]);
  useEffect(() => { fetch(); }, [fetch, stamp]);
  if (!d) return null;
  const reload = () => { fetch(); onChange && onChange(); };
  const n = d.spaces.reduce((a, s) => a + s.categories.reduce((b, c) => b + c.count, 0), 0);
  const add = (space) => async (names) => { try { setD((await api.post(`/vv/shared/${kind}/${oid}/categories`, { space, names })).data); toast.success("Categories added"); onChange && onChange(); return true; } catch (e) { toast.error(errMsg(e)); return false; } };
  return <section className="glass mt-6 rounded-[24px] p-6" data-testid={`vv-shared-products-${kind}`}>
    <button onClick={() => setShow(!show)} className="flex w-full items-center justify-between text-left" data-testid={`vv-shared-products-${kind}-toggle`}>
      <span className="text-base font-semibold md:text-lg">Shared products <span className="text-sm font-normal text-ink/45">{n}</span></span>
      <ChevronDown className={cx("h-5 w-5 text-ink/50 transition-transform", show && "rotate-180")} /></button>
    {show && <div className="mt-5 space-y-6">{d.spaces.map((s) => <div key={s.key} className="space-y-3" data-testid={`vv-shared-prod-space-${s.name}`}>
      <div className="flex flex-wrap items-center gap-3"><span className="text-sm font-semibold">{s.name}</span>
        {d.can_edit && <AddCategories key={s.key + s.categories.length} suggestions={s.suggestions} existing={s.categories.map((c) => c.name)} onAdd={add(s.name)} testid={`vv-shared-add-cats-${s.name}`} />}</div>
      {s.categories.map((c, i) => <CategoryBlock key={c.id} c={c} i={i} n={s.categories.length} canEdit={d.can_edit} owner={kind} space={{ name: s.name }} onMove={(dd) => saveOrder(s.categories, i, dd, reload)} reload={reload} />)}
    </div>)}</div>}
  </section>;
}
