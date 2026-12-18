import { useEffect, useRef, useState } from "react";
import InDesignChapter from "../pages/p6/InDesignChapter";
import ColoursChapter from "../pages/p7/ColoursChapter";

export const SUBS = [["designs", "Designs"], ["inspiration", "Inspiration"], ["vibe", "Home Vibe"], ["rooms", "Room by Room"], ["colours", "Colours"]];

/* PRE1 InDesign: the existing InDesign views + Colours as sub-tabs (content moved, not rebuilt); the TV follows the sub-tab */
export function InDesignShell({ sub, onSub, fid, unitId, flat, showPrices, onFocus, onFilm }) {
  const [local, setLocal] = useState(sub);
  const want = useRef(null);  // last clicked sub-tab: older saves echoing back must not undo a newer click
  useEffect(() => { if (want.current && sub !== want.current) return; want.current = null; setLocal(sub); }, [sub]);
  const tab = SUBS.some(([k]) => k === local) ? local : "designs";
  const pick = (k) => { want.current = k; setLocal(k); onSub(k); };  // switch at once; the meeting / TV follow when the save lands
  return <main className="mt-8" data-testid="p2-indesign">
    <nav className="mx-auto mb-6 flex max-w-[1500px] gap-6 overflow-x-auto border-b border-ink/10" data-testid="p2-indesign-tabs">{SUBS.map(([k, l]) => <button key={k} onClick={() => pick(k)}
      className={`-mb-px whitespace-nowrap border-b-2 pb-3 text-sm font-semibold transition-colors ${tab === k ? "border-ink text-ink" : "border-transparent text-ink/45 hover:text-ink/80"}`} data-testid={`p2-sub-${k}`}>{l}</button>)}</nav>
    {tab === "colours" && (flat ? <ColoursChapter fid={fid} unitId={unitId} onFocus={onFocus} /> : <p className="text-sm text-ink/55" data-testid="p2-colours-no-flat">Colours builds on the family's flat.</p>)}
    <div hidden={tab === "colours"}><InDesignChapter fid={fid} unitId={unitId} showPrices={showPrices} onFocus={onFocus} onFilm={onFilm} tab={tab === "colours" ? undefined : tab} /></div>
  </main>;
}
