import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { api, BASE, errMsg } from "../../lib/api";
import { dark, pill } from "./parts";

// HJ2 — Studio → Home Jewels curation pieces: banner, facets, bulk tag editor, coverage, near-duplicates.
export const TAGS = ["room", "style", "material", "placement", "size"];
export const sel = "glass min-h-[40px] rounded-full px-4 text-xs font-semibold";

export function undoToast(d, after) {
  toast.success(d.message, { action: { label: "Undo", onClick: () => api.post(`/hj2/undo/${d.undo}`).then(() => { after(); toast.success("Undone"); }).catch((e) => toast.error(errMsg(e))) } });
}

export function Banner({ sum }) {
  if (!sum?.banner) return null;
  return <div className="mb-5 flex flex-wrap items-center gap-3 rounded-2xl bg-amber-50 px-5 py-3 text-sm text-amber-950 ring-1 ring-amber-200" data-testid="hj-cto-banner">
    <span className="font-semibold">{sum.banner}</span>
    <span className="text-amber-900/70" data-testid="hj-cto-count">{sum.cto_approved} pictures</span>
  </div>;
}

export function Facets({ facets, f, setF }) {
  return <div className="mb-4 flex flex-wrap items-center gap-2" data-testid="hj-facets">
    {[...TAGS, "colour"].map((k) => <select key={k} value={f[k] || ""} onChange={(e) => setF({ ...f, [k]: e.target.value || undefined })} className={sel} data-testid={`hj-facet-${k}`}>
      <option value="">Any {k}</option>
      {Object.entries(facets?.[k] || {}).sort((a, b) => b[1] - a[1]).map(([v, n]) => <option key={v} value={v}>{v} ({n})</option>)}
    </select>)}
  </div>;
}

export function BulkTags({ ids, vocab, after }) {
  const [tag, setTag] = useState("placement");
  const [val, setVal] = useState("");
  const apply = async () => {
    try {
      const { data } = await api.post("/hj2/tags", { ids, set: { [tag]: ["room", "material"].includes(tag) ? [val] : val } });
      after(); setVal(""); undoToast(data, after);
    } catch (e) { toast.error(errMsg(e)); }
  };
  return <span className="inline-flex flex-wrap items-center gap-2" data-testid="hj-bulk-tags">
    <select value={tag} onChange={(e) => { setTag(e.target.value); setVal(""); }} className={sel} data-testid="hj-bulk-tag-key">{TAGS.map((t) => <option key={t}>{t}</option>)}</select>
    <select value={val} onChange={(e) => setVal(e.target.value)} className={sel} data-testid="hj-bulk-tag-value"><option value="">Set to…</option>{(vocab?.[tag] || []).map((v) => <option key={v}>{v}</option>)}</select>
    <button disabled={!ids.length || !val} onClick={apply} className={pill} data-testid="hj-bulk-tag-apply">Set tag {ids.length || ""}</button>
  </span>;
}

export function Coverage() {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/hj2/coverage").then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))); }, []);
  if (!d) return <p className="text-sm text-ink/50">Loading…</p>;
  const g = (k) => d.gaps.filter((x) => x.kind === k);
  return <div className="grid gap-6" data-testid="hj-coverage">
    <div className="glass overflow-x-auto rounded-2xl p-4">
      <table className="text-xs tabular-nums" data-testid="hj-coverage-table"><thead><tr><th className="p-1.5 text-left">Room \ category</th>{d.categories.map((c) => <th key={c} className="p-1.5 font-medium [writing-mode:vertical-rl]">{c}</th>)}<th className="p-1.5">All</th></tr></thead>
        <tbody>{d.rooms.map((r) => <tr key={r} className="border-t border-ink/5"><td className="whitespace-nowrap p-1.5 font-medium">{r}</td>
          {d.categories.map((c) => { const n = d.cells[`${r}|${c}`] || 0; return <td key={c} className={`p-1.5 text-center ${n ? "" : "text-ink/25"}`} data-testid={`hj-cell-${r}-${c}`}>{n || "·"}</td>; })}
          <td className="p-1.5 text-center font-semibold">{d.per_room[r] || 0}</td></tr>)}</tbody></table>
      {d.untagged > 0 && <p className="mt-2 text-xs text-ink/50">{d.untagged} pictures have no room tag yet.</p>}
    </div>
    <div className="glass rounded-2xl p-5" data-testid="hj-gap-report"><div className="eyebrow mb-3">Gap report</div>
      {[["category", "Categories below 25"], ["room", "Rooms below 20"]].map(([k, l]) => <p key={k} className="mb-2 text-sm" data-testid={`hj-gaps-${k}`}><b>{l}:</b> {g(k).length ? g(k).map((x) => `${x.key} ${x.have}`).join(" · ") : "none"}</p>)}
      <p className="text-sm" data-testid="hj-gaps-cell"><b>Empty room × category cells:</b> {g("cell").length}</p>
      <p className="mt-1 text-xs text-ink/50">{g("cell").slice(0, 60).map((x) => x.key).join(" · ")}</p>
    </div>
  </div>;
}

export function Dupes({ act }) {
  const [d, setD] = useState(null);
  const load = useCallback(() => api.get("/hj2/dupes").then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))), []);
  useEffect(() => { load(); }, [load]);
  if (!d) return <p className="text-sm text-ink/50">Loading…</p>;
  const keep = (p) => api.post("/hj2/dupes/keep", { a: p.a.id, b: p.b.id }).then(() => { load(); toast.success("Kept both"); });
  return <div className="grid gap-4" data-testid="hj-dupes">
    <p className="text-sm text-ink/60" data-testid="hj-dupes-count">{d.pairs.length} pairs with pHash ≤ 10 · {d.approved_le6} approved pairs ≤ 6</p>
    {d.pairs.map((p) => <div key={`${p.a.id}-${p.b.id}`} className="glass grid grid-cols-[1fr_1fr_auto] items-center gap-3 rounded-2xl p-3" data-testid={`hj-pair-${p.a.id}-${p.b.id}`}>
      {[p.a, p.b].map((i) => <figure key={i.id}><img src={`${BASE}${i.card}`} alt={i.jewel_title || i.category} className="aspect-[4/3] w-full rounded-xl object-cover" />
        <figcaption className="mt-1 flex items-center justify-between text-[11px] text-ink/60">{i.category} · {i.status}<button className={pill} onClick={() => act([i.id], "reject", load)} data-testid={`hj-pair-reject-${i.id}`}>Reject this</button></figcaption></figure>)}
      <div className="grid gap-2 text-center text-xs"><span className="font-semibold">distance {p.distance}</span><button className={dark} onClick={() => keep(p)} data-testid={`hj-pair-keep-${p.a.id}`}>Keep both</button></div>
    </div>)}
  </div>;
}

export async function exportCsv() {
  try {
    const { data } = await api.get("/hj2/export.csv", { responseType: "blob" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(data); a.download = "home-jewels.csv"; a.click();
    URL.revokeObjectURL(a.href);
  } catch (e) { toast.error(errMsg(e)); }
}

export function Hj3Settings() {  // HJ3: Owner settings — the Present chapter and the TV Room complete moment (default on)
  const [s, setS] = useState(null);
  useEffect(() => { api.get("/hj3/settings").then((r) => setS(r.data)).catch(() => {}); }, []);
  if (!s) return null;
  const flip = (k) => api.put("/hj3/settings", { [k]: !s[k] }).then((r) => { setS(r.data); toast.success("Saved"); }).catch((e) => toast.error(errMsg(e)));
  return <div className="mb-5 flex flex-wrap items-center gap-2" data-testid="hj3-settings">
    {[["chapter", "Home Jewels chapter"], ["moment", "Room complete moment"]].map(([k, l]) => <button key={k} onClick={() => flip(k)} className={s[k] ? dark : pill} aria-pressed={s[k]} data-testid={`hj3-setting-${k}`}>{l}: {s[k] ? "On" : "Off"}</button>)}
    <span className="text-xs text-ink/50" data-testid="hj3-setting-shows">{s.show_chapter ? "Families see the chapter" : "Hidden from families until a jewel is approved and the chapter is on"}</span>
  </div>;
}
