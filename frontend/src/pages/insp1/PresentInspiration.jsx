import { useEffect, useState } from "react";
import { X } from "lucide-react";
import { api } from "../../lib/api";
import { QuietButton } from "../../components/glass";
import { BoardGallery } from "./BoardGallery";
import { HomeVibeSoon, MOVERS, REPORTERS } from "./InspirationBoards";

// INSP1 REQ-1282..1286: the gallery inside the meeting, starting from this family's rooms and chosen design; hearts save to the family; no prices
export function useInspirationPreset(fid, unitId) {
  const [p, setP] = useState(null);
  useEffect(() => { api.get(`/inspiration/present/${fid}`, { params: { unit_id: unitId } }).then((r) => setP(r.data)).catch(() => setP({ rooms: [] })); }, [fid, unitId]);
  return p && { rooms: p.rooms || [], ...(p.style ? { style: p.style } : p.level ? { level: p.level } : {}) };
}

export function PresentGallery({ fam, role, onViewing, heartSlot }) {
  const preset = useInspirationPreset(fam.id, fam.unit_id);
  if (!preset) return <div className="lg-skeleton h-64 rounded-[26px]" />;
  return <BoardGallery preset={preset} fam={fam.unit_id ? fam : null} onViewing={onViewing} canMove={MOVERS.includes(role)} canReport={REPORTERS.includes(role)} heartSlot={heartSlot} />;
}

export function PresentInspiration({ fam, role, onViewing, onClose }) {
  const [tab, setTab] = useState("rooms");
  return <div className="fixed inset-0 z-[60] overflow-y-auto bg-paper/95 px-5 py-6 backdrop-blur-xl lg:px-10" role="dialog" aria-label="Inspiration" data-testid="present-inspiration">
    <div className="mb-5 flex flex-wrap items-center gap-3"><div><div className="eyebrow">Inspiration · {fam.name}</div><h2 className="font-serif text-4xl text-ink">Inspiration boards</h2></div>
      <span className="ml-4 flex gap-1">{[["rooms", "Room boards"], ["vibe", "Home vibe"]].map(([k, l]) => <QuietButton key={k} onClick={() => setTab(k)} className={tab === k ? "droplet-pill" : ""} data-testid={`present-insp-tab-${k}`}>{l}</QuietButton>)}</span>
      <QuietButton onClick={onClose} className="ml-auto" data-testid="present-insp-close"><X className="h-4 w-4" />Back to the meeting</QuietButton></div>
    {tab === "rooms" ? <PresentGallery fam={fam} role={role} onViewing={onViewing} /> : <HomeVibeSoon />}
  </div>;
}
