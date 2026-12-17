import { useEffect, useState } from "react";
import { toast } from "sonner";
import { ArrowRightLeft, Flag } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { PrimaryButton, QuietButton } from "../../components/glass";

const MOVERS = ["Owner", "Designer"];
const REPORTERS = ["Consultant", "Front desk", "Estimator"];
let choicesP = null;
const useChoices = (on) => {
  const [c, setC] = useState(null);
  useEffect(() => { if (on) { choicesP = choicesP || api.get("/cards/rooms").then((r) => r.data); choicesP.then(setC).catch(() => { choicesP = null; }); } }, [on]);
  return c;
};
const sel = "glass min-h-[40px] w-full rounded-xl px-2 text-sm text-ink outline-none";

export async function undoMove(id, onMoved) {
  try { const r = await api.post(`/cards/moves/${id}/undo`); toast.success(r.data.message); onMoved?.(); } catch (e) { toast.error(errMsg(e)); }
}

function MoveForm({ kind, id, room, onDone, onMoved }) {
  const c = useChoices(true);
  const [to, setTo] = useState("");
  const [section, setSection] = useState("");
  const [used, setUsed] = useState(null);
  const save = async (confirm) => {
    try {
      if (kind === "picture" && !confirm) { const u = (await api.get(`/cards/used/${id}`)).data.used_in; if (u.length) { setUsed(u); return; } }
      const r = await api.post("/cards/move", { kind, id, room: to || undefined, section: section || undefined, confirm: !!confirm });
      toast.success(`${r.data.message}`, { action: { label: "Undo", onClick: () => undoMove(r.data.move.id, onMoved) }, duration: 10000 });
      onDone(); onMoved?.(r.data.move);
    } catch (e) { toast.error(errMsg(e)); }
  };
  if (!c) return <div className="lg-skeleton h-24 rounded-xl" />;
  const live = c.live?.[kind === "board" ? "board_rooms" : "picture_rooms"];  // CAT1: Owner's order and names
  const rooms = live ? live.map((r) => [r.value, r.name]) : kind === "board" ? c.board_rooms.map((r) => [r, r]) : c.picture_rooms.map((r) => [r.id, r.label]);
  return <div className="space-y-2" data-testid={`move-form-${id}`}>
    <select value={to} onChange={(e) => setTo(e.target.value)} className={sel} aria-label="Move to room" data-testid={`move-room-${id}`}>
      <option value="">Room… (now {room || "—"})</option>{rooms.filter(([v]) => v !== room).map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
    {kind === "picture" && <select value={section} onChange={(e) => setSection(e.target.value)} className={sel} aria-label="Move to section" data-testid={`move-section-${id}`}>
      <option value="">Section… (optional)</option>{Object.keys(c.sections).map((s) => <option key={s} value={s}>{s}</option>)}</select>}
    {kind === "picture" && <CategoryPick id={id} />}
    {used ? <div className="pearl space-y-2 rounded-xl p-3 text-xs" data-testid={`move-used-${id}`}><b>Used in {used.length} place(s):</b>
      <ul className="list-disc pl-4">{used.slice(0, 8).map((u) => <li key={u.where + u.code}>{u.where} {u.code} · {u.as}</li>)}</ul>
      <p>These placements stay as they are. Move anyway?</p>
      <div className="flex gap-2"><PrimaryButton onClick={() => save(true)} data-testid={`move-anyway-${id}`}>Move anyway</PrimaryButton><QuietButton onClick={() => setUsed(null)}>Cancel</QuietButton></div></div>
      : <div className="flex gap-2"><PrimaryButton onClick={() => save(false)} disabled={!to && !section} data-testid={`move-save-${id}`}>Move</PrimaryButton><QuietButton onClick={onDone} data-testid={`move-cancel-${id}`}>Cancel</QuietButton></div>}
  </div>;
}

// CAT1: the picture's category from the Owner's live list (sets only the tag link)
function CategoryPick({ id }) {
  const [cats, setCats] = useState(null); const [cur, setCur] = useState("");
  useEffect(() => {
    api.get("/tags?group=categories").then((r) => setCats(r.data.groups[0].tags)).catch((e) => toast.error(errMsg(e)));
    api.get(`/tags/of/picture/${id}`).then((r) => setCur((r.data.find((x) => x.group === "categories" && x.value === "manual") || r.data.find((x) => x.group === "categories"))?.id || "")).catch(() => setCur(""));
  }, [id]);
  const pick = async (v) => { try { await api.post("/tags/assign", { kind: "picture", ref_id: id, tag_id: v || null }); setCur(v); toast.success(v ? `Category set: ${cats.find((t) => t.id === v)?.name}` : "Category cleared"); } catch (e) { toast.error(errMsg(e)); } };
  if (!cats) return null;
  return <select value={cur} onChange={(e) => pick(e.target.value)} className={sel} aria-label="Category" data-testid={`move-category-${id}`}>
    <option value="">Category… (none)</option>{cats.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}</select>;
}

function ReportForm({ kind, id, onDone }) {
  const c = useChoices(true);
  const [to, setTo] = useState("");
  const send = async () => { try { const r = await api.post("/cards/report", { kind, id, suggested_room: to || undefined }); toast.success(r.data.message); onDone(); } catch (e) { toast.error(errMsg(e)); } };
  const rooms = c ? (c.live ? c.live[kind === "board" ? "board_rooms" : "picture_rooms"].map((r) => r.name) : kind === "board" ? c.board_rooms : c.picture_rooms.map((r) => r.label)) : [];
  return <div className="space-y-2" data-testid={`report-form-${id}`}>
    <select value={to} onChange={(e) => setTo(e.target.value)} className={sel} aria-label="Suggested room" data-testid={`report-room-${id}`}>
      <option value="">Suggest a room (optional)</option>{rooms.map((r) => <option key={r} value={r}>{r}</option>)}</select>
    <div className="flex gap-2"><PrimaryButton onClick={send} data-testid={`report-send-${id}`}>Tell the studio</PrimaryButton><QuietButton onClick={onDone}>Cancel</QuietButton></div></div>;
}

// INSP1 REQ-1287/1291: "Move to…" for Owner / Designer, "Wrong room? Tell the studio" for Consultant / Front desk / Estimator
export function CardActions({ kind, id, room, onMoved, compact }) {
  const { user } = useAuth();
  const [open, setOpen] = useState(null);
  const canMove = MOVERS.includes(user?.role);
  const canReport = REPORTERS.includes(user?.role);
  if (!canMove && !canReport) return null;
  if (open === "move") return <MoveForm kind={kind} id={id} room={room} onDone={() => setOpen(null)} onMoved={onMoved} />;
  if (open === "report") return <ReportForm kind={kind} id={id} onDone={() => setOpen(null)} />;
  return canMove ? <QuietButton onClick={() => setOpen("move")} className={compact ? "!px-2 !py-1 text-xs" : ""} data-testid={`move-to-${id}`}><ArrowRightLeft className="h-3.5 w-3.5" />Move to…</QuietButton>
    : <QuietButton onClick={() => setOpen("report")} className={compact ? "!px-2 !py-1 text-xs" : ""} data-testid={`report-wrong-${id}`}><Flag className="h-3.5 w-3.5" />Wrong room? Tell the studio</QuietButton>;
}
