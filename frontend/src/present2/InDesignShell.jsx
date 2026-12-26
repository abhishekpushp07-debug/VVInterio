import { useEffect, useRef, useState } from "react";
import { MadeSection } from "./MadeForFlat";
import InDesignChapter from "../pages/p6/InDesignChapter";
import ColoursChapter from "../pages/p7/ColoursChapter";
import { CardGrid } from "./cards/CardGrid";
import { api } from "../lib/api";
import { RoomHearts } from "./RoomHeart";
import VibeBoard from "./vibe/VibeBoard";

export const SUBS = [["designs", "Designs"], ["inspiration", "Inspiration"], ["vibe", "Home Vibe"], ["rooms", "Room by Room"], ["colours", "Colours"]];
const VB = ["vibeboard", "Vibe Board"];  // VB1: the only InDesign sub-tab; the Owner can bring the old ones back (hidden, never deleted)

/* PRE1 InDesign: the existing InDesign views + Colours as sub-tabs (content moved, not rebuilt); the TV follows the sub-tab */
export function InDesignShell({ sub, onSub, fid, unitId, flat, showPrices, onFocus, onFilm, sid, patch }) {
  const [local, setLocal] = useState(sub);
  const [view, setView] = useState(null);  // IND2: classic mood boards (default) or the card grid (Owner setting in Studio → Settings)
  const [chip, setChip] = useState(null);  // the ♥ just saved, mirrored on the TV
  const [legacy, setLegacy] = useState(false);
  useEffect(() => { api.get("/studio/settings/indesign-view").then((r) => setView(r.data.view)).catch(() => setView("classic")); }, []);
  useEffect(() => { api.get("/vb1/settings").then((r) => { setLegacy(r.data.legacy_tabs); setLegacyKnown(true); }).catch(() => {}); }, []);
  const subs = legacy ? [VB, ...SUBS] : [VB];
  const classic = view === "classic";
  const [seen, setSeen] = useState(new Set());
  const want = useRef(null);  // last clicked sub-tab: older saves echoing back must not undo a newer click
  useEffect(() => { if (want.current && sub !== want.current) return; want.current = null; setLocal(sub); }, [sub]);
  const tab = subs.some(([k]) => k === local) ? local : "vibeboard";
  const pick = (k) => { want.current = k; setLocal(k); onSub(k); };  // switch at once; the meeting / TV follow when the save lands
  const [legacyKnown, setLegacyKnown] = useState(false);
  useEffect(() => { if (legacyKnown && local !== tab) pick(tab); }, [legacyKnown, local, tab]);  // eslint-disable-line react-hooks/exhaustive-deps -- VB1: a stale old sub-tab → the meeting / TV move to Vibe Board
  return <main className="mt-8" data-testid="p2-indesign">
    <nav className="mx-auto mb-6 flex max-w-[1500px] gap-6 overflow-x-auto border-b border-ink/10" data-testid="p2-indesign-tabs">{subs.map(([k, l]) => <button key={k} onClick={() => pick(k)}
      className={`-mb-px whitespace-nowrap border-b-2 pb-3 text-sm font-semibold transition-colors ${tab === k ? "border-ink text-ink" : "border-transparent text-ink/45 hover:text-ink/80"}`} data-testid={`p2-sub-${k}`}>{l}</button>)}</nav>
    {tab === "vibeboard" && <><MadeSection fid={fid} unitId={unitId} sid={sid} patch={patch} /><div data-testid="p2-vibeboard"><VibeBoard sid={sid} patch={patch} /></div></>}
    {tab !== "vibeboard" && view === "cards" && sid && SUBS.map(([k]) => (k === tab || seen.has(k)) && <div key={k} hidden={k !== tab}><Seen k={k} on={setSeen} /><CardGrid sid={sid} tab={k} staff patch={patch} /></div>)}
    {tab !== "vibeboard" && classic && <RoomHearts sid={sid} onChip={setChip}><div data-testid="p2-indesign-classic">{tab === "colours" && (flat ? <ColoursChapter fid={fid} unitId={unitId} onFocus={(x) => onFocus({ ...x, heart: chip })} hearts /> : <p className="text-sm text-ink/55" data-testid="p2-colours-no-flat">Colours builds on the family's flat.</p>)}
    <div hidden={tab === "colours"}><InDesignChapter fid={fid} unitId={unitId} showPrices={false} onFocus={onFocus} onFilm={onFilm} tab={tab === "colours" ? undefined : tab} chip={chip} hearts /></div></div></RoomHearts>}
  </main>;
}

function Seen({ k, on }) {  // keeps visited sub-tabs mounted so switching back is instant
  useEffect(() => { on((x) => (x.has(k) ? x : new Set([...x, k]))); }, [k, on]);
  return null;
}
