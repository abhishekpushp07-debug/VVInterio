import { useCallback, useEffect, useState } from "react";
import { headTop } from "../../present2/InspoBrowse";
import { ArrowLeft } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { PoolTab } from "../pool1/PoolTab";
import { SpecificTab } from "./SpecificTab";
import { WoaInMeeting } from "./WoaInMeeting";
import { captionOf } from "./specGroups";

const TABS = [["specific", "Specific"], ["inspirational", "Inspirational"], ["woa", "World of Aesthetics"]];

// INSP2 REQ-1400..1415: the Inspiration chapter — Specific (this flat's pictures), Inspirational (room boards), World of Aesthetics; no prices
export default function InspirationChapter({ fam, flatRooms, role, sid, back, onViewing, forceTab }) {
  const [res, setRes] = useState(null);
  const [tab, setTab] = useState(forceTab || null);  // PRE3: the new Inspiration bar pins one tab
  const [hearts, setHearts] = useState(new Set());
  const load = useCallback(() => (fam.unit_id ? api.get(`/spec/flats/${fam.unit_id}/resolved`).then((r) => r.data) : Promise.resolve({ count: 0, groups: [] }))
    .catch(() => ({ count: 0, groups: [] })).then((d) => { setRes(d); setTab((t) => t || (d.count ? "specific" : "inspirational")); }), [fam.unit_id]);
  const loadHearts = useCallback(() => api.get(`/insp2/families/${fam.id}/hearts`, { params: { unit_id: fam.unit_id } }).then((r) => setHearts(new Set(r.data.keys))).catch(() => {}), [fam.id, fam.unit_id]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { loadHearts(); }, [loadHearts, tab]);  // hearts made in WoA / Inspirational show when coming back
  const heart = async (x, on) => {
    try {
      const h = (await api.get(`/insp2/families/${fam.id}/hearts`, { params: { unit_id: fam.unit_id } })).data;
      if (h.version == null || !h.unit_id) return toast.error("Link a flat to this family to save hearts");  // a new selection starts at version 0
      await api.patch(`/families/${fam.id}/selection`, { unit_id: h.unit_id, version: h.version, op: "insp_heart", note: on ? undefined : "off",
        value: JSON.stringify({ kind: "specific", id: x.id, title: captionOf(x), asset_id: x.asset_id }) });
      setHearts((s) => { const n = new Set(s); if (on) n.add(`specific:${x.id}`); else n.delete(`specific:${x.id}`); return n; });
      toast.success(on ? `Saved to ${fam.name}` : `Removed from ${fam.name}`);
    } catch (e) { toast.error(errMsg(e)); }
  };
  return <div className="space-y-8" data-testid="chapter-inspiration">
    <div className="flex flex-wrap items-end gap-4">
      <div className="min-w-0"><div className="text-[11px] font-semibold uppercase tracking-[0.22em] text-ink/50">Inspiration · {fam.name}</div>
        <h1 className="font-serif text-4xl font-medium tracking-tight text-ink sm:text-5xl">Pictures for your home</h1></div>
      {back && <button type="button" onClick={back.onBack} className="ml-auto flex min-h-[40px] items-center gap-2 rounded-full border border-ink/15 bg-white/60 px-4 text-sm font-semibold text-ink/75 transition-colors duration-200 hover:border-ink/40" data-testid="insp2-back">
        <ArrowLeft className="h-4 w-4" />Back to {back.title}</button>}
    </div>
    <div className={`sticky z-30 -mx-2 flex gap-6 overflow-x-auto border-b border-ink/10 bg-[#F4EFE7]/92 px-2 backdrop-blur-xl ${forceTab ? "hidden" : ""}`} style={{ top: headTop() }} data-sticky-tabs role="tablist" data-testid="insp2-tabs">{TABS.map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={tab === k} onClick={() => setTab(k)} data-testid={`insp2-tab-${k}`}
      className={`-mb-px shrink-0 border-b-2 pb-3 font-serif text-lg transition-colors duration-200 sm:text-xl ${tab === k ? "border-ink text-ink" : "border-transparent text-ink/45 hover:text-ink/75"}`}>
      {l}{k === "specific" && res ? <span className="ml-1.5 font-sans text-xs text-ink/45">{res.count}</span> : null}</button>)}</div>
    {!res || !tab ? <div className="columns-1 gap-4 sm:columns-2 xl:columns-3">{[...Array(6)].map((_, i) => <div key={i} className="lg-skeleton mb-4 h-64 rounded-[22px]" />)}</div>
      : tab === "specific" ? <SpecificTab resolved={res} flatRooms={flatRooms} hearts={hearts} onHeart={heart} onEmpty={() => setTab("inspirational")}
        viewerProps={{ sid, unitId: fam.unit_id, canEdit: ["Owner", "Designer"].includes(role), onChanged: load }} />
        : tab === "inspirational" ? <PoolTab fam={fam} role={role} sid={sid} onViewing={onViewing} />
          : <WoaInMeeting role={role} />}
  </div>;
}
