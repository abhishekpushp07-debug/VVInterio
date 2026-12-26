import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { Heart } from "lucide-react";
import { toast } from "sonner";
import { api } from "../lib/api";
import { Popover, PopoverContent, PopoverTrigger } from "../components/ui/popover";
import { ItemNote } from "./notes/ItemNote";

/* IND2 — one ♥ on every design, board, vibe and palette: tap → this flat's rooms + Whole home → one tap saves (CARD1 selection).
   The last room is remembered for the meeting; Undo for 10 s; earlier Love shows filled, Maybe as a tag (read, never rewritten). */
const Ctx = createContext(null);
const WHOLE = "whole";
const lastKey = (sid) => `ind2-room:${sid}`;
const roomOf = (h) => (!h ? null : h.rooms?.includes(null) || h.chip === "Whole home" ? WHOLE : h.rooms?.[0] || WHOLE);

export function RoomHearts({ sid, onChip, children }) {
  const [d, setD] = useState({ spaces: [], hearts: {} });
  useEffect(() => { if (sid) api.get(`/card1/${sid}/heart-rooms`).then((r) => setD(r.data)).catch(() => {}); }, [sid]);
  const [last, setLastState] = useState(() => sessionStorage.getItem(lastKey(sid)) || null);
  const setLast = (r) => { sessionStorage.setItem(lastKey(sid), r); setLastState(r); };
  const keep = (r) => { setD((x) => ({ ...x, hearts: r.data.hearts })); return r.data; };
  const post = (body) => api.post(`/card1/${sid}/heart`, body).then(keep);
  const unheart = (key) => api.post(`/card1/${sid}/unheart`, { key }).then(keep);
  const undo = (id) => api.post(`/card1/${sid}/undo`, { undo_id: id }).then(keep);  // restores the exact previous selection
  const body = (c, room) => ({ key: c.key, kind: c.kind, title: (c.title || "").slice(0, 120), asset_id: c.asset_id || undefined, img: c.img || undefined, source: c.source || "InDesign",
    ...(room === WHOLE ? { whole: true } : { rooms: [room] }) });
  const save = useCallback(async (c, room) => {
    try {
      const r = await post(body(c, room));
      setLast(room);
      const chip = r.hearts[c.key]?.chip || "Saved";
      onChip?.({ key: c.key, chip });
      toast.success(`♥ ${chip}`, { duration: 10000, action: { label: "Undo", onClick: () => undo(r.undo_id).then(() => onChip?.(null)).catch(() => toast.error("Couldn't undo — try again")) } });
      return true;
    } catch {
      toast.error("Couldn't save — try again");
      return false;
    }
  }, [d.hearts, sid, onChip]);  // eslint-disable-line react-hooks/exhaustive-deps
  const remove = useCallback(async (c) => {
    try {
      const r = await unheart(c.key);
      onChip?.(null);
      toast(`♥ removed`, { duration: 10000, action: { label: "Undo", onClick: () => undo(r.undo_id).catch(() => toast.error("Couldn't undo — try again")) } });
    } catch { toast.error("Couldn't save — try again"); }
  }, [d.hearts, sid, onChip]);  // eslint-disable-line react-hooks/exhaustive-deps
  return <Ctx.Provider value={{ ...d, last, save, remove }}>{children}</Ctx.Provider>;
}

export const useRoomHearts = () => useContext(Ctx);

// a looks room name → this flat's space (same idea as the GAL1 matcher: exact, shared word, synonym group)
const BATH = ["bath", "bathroom", "toilet", "washroom", "ensuite", "powder", "wc"];
const GROUPS = [["living", "lounge", "hall", "drawing"], ["dining"], ["kitchen"], ["master", "primary"], ["kids", "kid", "child", "children", "guest"],
  ["balcony", "balconies", "terrace", "deck"], ["study", "office"], ["puja", "pooja", "prayer", "mandir"], ["bath", "bathroom", "toilet", "washroom", "ensuite", "powder"]];
const WEAK = new Set(["room", "rooms", "the", "bed", "bedroom", "and", "area", "s"]);
const toks = (n) => new Set((n || "").toLowerCase().replace(/['’]s\b/g, " ").match(/[a-z0-9]+/g) || []);
export function matchSpace(spaces = [], name) {
  const t = toks(name);
  const isBath = (n) => BATH.some((w) => toks(n).has(w));
  if (isBath(name)) spaces = spaces.filter((s) => isBath(s.name));  // a washroom never lands on a bedroom
  const strong = [...t].filter((w) => !WEAK.has(w));
  const exact = spaces.find((s) => (s.name || "").toLowerCase() === (name || "").toLowerCase());
  if (exact) return exact.id;
  const shared = spaces.find((s) => strong.some((w) => toks(s.name).has(w)));
  if (shared) return shared.id;
  const g = GROUPS.filter((ws) => ws.some((w) => t.has(w)));
  return spaces.find((s) => g.some((ws) => ws.some((w) => toks(s.name).has(w))))?.id || null;
}

/* c = {key, kind, title, asset_id}; preset = room id / "whole" to preselect (Home Vibe → whole, Room by Room → the room on screen); legacy = "love" | "maybe" */
export function RoomHeart({ c, preset, presetName, legacy, className = "", testid, fixed }) {  // fixed (IND4 boards): ♥ files under its own room, no picker
  const h = useRoomHearts();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  if (!h) return null;
  const saved = h.hearts[c.key];
  const filled = !!saved || legacy === "love";
  const pre = preset || (presetName && matchSpace(h.spaces, presetName)) || h.last || h.spaces[0]?.id || WHOLE;  // the item's own room, else the last one
  const tid = testid || `heart-${c.key.replace(/[^a-z0-9]+/gi, "-")}`;
  const pick = async (room) => { setBusy(true); const ok = await h.save(c, room); setBusy(false); if (ok) setOpen(false); };
  const opts = [...h.spaces.map((s) => [s.id, s.name]), [WHOLE, "Whole home"]];
  const on = (id) => saved && (roomOf(saved) === WHOLE ? id === WHOLE : saved.rooms?.includes(id));
  const Opt = ({ id, name }) => <button type="button" disabled={busy} onClick={() => pick(id)}
    className={`flex min-h-[44px] w-full items-center justify-between rounded-xl px-3 text-left text-sm font-semibold transition-colors ${id === pre ? "bg-[#A2384B]/10 text-[#A2384B] ring-1 ring-[#A2384B]/40" : "hover:bg-ink/5"}`}
    data-testid={`${tid}-room-${id}`} data-preselected={id === pre ? "true" : "false"}>{name}{on(id) && <Heart className="h-3.5 w-3.5" fill="currentColor" />}</button>;
  return <div className={`flex flex-wrap items-center gap-1.5 ${className}`} onClick={(e) => e.stopPropagation()}>
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <button type="button" onClick={fixed && !saved ? (e) => { e.preventDefault(); pick(pre); } : undefined} aria-label={filled ? `Hearted${saved ? ` · ${saved.chip}` : ""} — change room` : "Heart for a room"} aria-pressed={filled}
          className={`flex min-h-[44px] min-w-[44px] items-center justify-center gap-1.5 rounded-full px-3 text-xs font-semibold transition-colors ${filled ? "bg-[#A2384B] text-white" : "bg-white/85 text-[#A2384B] hover:bg-white"}`} data-testid={tid} data-filled={filled ? "true" : "false"}>
          <Heart className="h-4 w-4" fill={filled ? "currentColor" : "none"} />{saved ? <span className="max-w-[140px] truncate" data-testid={`${tid}-chip`}>{saved.chip}</span> : legacy === "love" ? <span data-testid={`${tid}-earlier`}>Loved earlier</span> : null}
        </button>
      </PopoverTrigger>
      <PopoverContent align="start" sideOffset={6} collisionPadding={12} style={{ maxHeight: "min(var(--radix-popover-content-available-height, 80vh), 560px)" }}
        className="z-[300] flex w-60 flex-col rounded-2xl border border-ink/10 bg-white p-2 text-ink shadow-xl" data-testid={`${tid}-picker`}>
        {!fixed && <p className="shrink-0 px-2 pb-1 pt-1 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/50">♥ for which room?</p>}
        {!fixed && <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain" data-testid={`${tid}-rooms`}>{opts.filter(([id]) => id !== WHOLE).map(([id, name]) => <Opt key={id} id={id} name={name} />)}</div>}
        {fixed && <p className="px-2 pb-1 text-sm text-ink/70" data-testid={`${tid}-fixed`}>Saved for {h.spaces.find((s) => s.id === pre)?.name || "this room"}</p>}
        <div className="shrink-0 border-t border-ink/10 pt-1">{/* IND2: Whole home and Remove always in view; only the room list scrolls */}
          {!fixed && <Opt id={WHOLE} name="Whole home" />}
          {saved && <button type="button" disabled={busy} onClick={async () => { setOpen(false); await h.remove(c); }} className="flex min-h-[44px] w-full items-center rounded-xl px-3 text-sm text-ink/60 hover:bg-ink/5" data-testid={`${tid}-remove`}>Remove ♥</button>}
        </div>
      </PopoverContent>
    </Popover>
    <ItemNote c={{ ...c, hearted: !!saved }} room={saved ? roomOf(saved) : undefined} variant="card" testid={`${tid}-note`} />
    {legacy === "maybe" && !saved && <button type="button" onClick={() => setOpen(true)} className="min-h-[32px] rounded-full bg-amber-100 px-2.5 text-[11px] font-semibold text-amber-900" data-testid={`${tid}-maybe`}>Maybe</button>}
  </div>;
}
