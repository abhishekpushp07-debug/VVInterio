import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { PrimaryButton, QuietButton, Segmented } from "../../components/glass";
import { undoMove } from "./CardActions";

const when = (t) => new Date(t).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const show = (o) => Object.values(o || {}).filter(Boolean).join(", ") || "—";

// INSP1 REQ-1292: the Owner moves or dismisses "Wrong room?" reports
export function ReportedCards() {
  const [st, setSt] = useState("open");
  const [d, setD] = useState(null);
  const [rooms, setRooms] = useState(null);
  const [pick, setPick] = useState({});
  const load = useCallback(() => api.get("/cards/reports", { params: { status: st } }).then((r) => setD(r.data.reports)).catch((e) => toast.error(errMsg(e))), [st]);
  useEffect(() => { load(); api.get("/cards/rooms").then((r) => setRooms(r.data)); }, [load]);
  const close = async (r, action, confirm) => {
    try {
      const room = pick[r.id] || r.suggested_room;
      const res = await api.post(`/cards/reports/${r.id}`, { action, room: r.kind === "picture" ? rooms?.picture_rooms.find((x) => x.label === room || x.id === room)?.id : room, confirm: !!confirm });
      toast.success(res.data.message, res.data.move ? { action: { label: "Undo", onClick: () => undoMove(res.data.move.id, load) } } : undefined); load();
    } catch (e) { if (e?.response?.status === 409 && window.confirm(`${errMsg(e)}\n\nMove anyway?`)) close(r, action, true); else toast.error(errMsg(e)); }
  };
  return <div className="space-y-3" data-testid="reported-cards">
    <Segmented value={st} onChange={setSt} testid="reported-status" options={[{ value: "open", label: "Open" }, { value: "moved", label: "Moved" }, { value: "dismissed", label: "Dismissed" }]} />
    {!d ? <div className="lg-skeleton h-24 rounded-2xl" /> : !d.length ? <p className="text-sm text-ink/55" data-testid="reported-empty">No reports.</p>
      : d.map((r) => <div key={r.id} className="glass flex flex-wrap items-center gap-3 rounded-2xl p-3 text-sm" data-testid={`report-${r.id}`}>
        <div className="min-w-[220px] flex-1"><b>{r.kind === "board" ? r.card_id : "Picture"} · {r.title}</b>
          <div className="text-xs text-ink/60">Now {r.room_now || "—"} · suggested {r.suggested_room || "—"} · by {r.by}, {when(r.at)}{r.closed_by ? ` · ${r.status} by ${r.closed_by}` : ""}</div></div>
        {r.status === "open" && rooms && <><select value={pick[r.id] || r.suggested_room || ""} onChange={(e) => setPick((p) => ({ ...p, [r.id]: e.target.value }))} aria-label="Move to"
          className="glass min-h-[40px] rounded-xl px-2 text-sm" data-testid={`report-pick-${r.id}`}><option value="">Room…</option>
          {(r.kind === "board" ? rooms.board_rooms : rooms.picture_rooms.map((x) => x.label)).map((x) => <option key={x} value={x}>{x}</option>)}</select>
          <PrimaryButton onClick={() => close(r, "move")} disabled={!(pick[r.id] || r.suggested_room)} data-testid={`report-move-${r.id}`}>Move</PrimaryButton>
          <QuietButton onClick={() => close(r, "dismiss")} data-testid={`report-dismiss-${r.id}`}>Dismiss</QuietButton></>}</div>)}
  </div>;
}

// INSP1 REQ-1293: the last 100 moves with Undo
export function RecentlyMoved() {
  const [d, setD] = useState(null);
  const load = useCallback(() => api.get("/cards/moves").then((r) => setD(r.data.moves)).catch((e) => toast.error(errMsg(e))), []);
  useEffect(() => { load(); }, [load]);
  if (!d) return <div className="lg-skeleton h-24 rounded-2xl" />;
  return <div className="space-y-2" data-testid="recently-moved">{!d.length && <p className="text-sm text-ink/55" data-testid="moved-empty">Nothing moved yet.</p>}
    {d.map((m) => <div key={m.id} className="glass flex flex-wrap items-center gap-3 rounded-2xl p-3 text-sm" data-testid={`moved-${m.id}`}>
      <div className="min-w-[220px] flex-1"><b>{m.kind === "board" ? m.card_id : "Picture"} · {m.title}</b>
        <div className="text-xs text-ink/60">{show(m.old)} → {show(m.new)} · {m.by}, {when(m.at)}{m.report_id ? " · from a report" : ""}</div></div>
      {m.undone_at ? <span className="text-xs text-ink/55" data-testid={`moved-undone-${m.id}`}>Undone by {m.undone_by}</span>
        : <QuietButton onClick={() => undoMove(m.id, load)} data-testid={`moved-undo-${m.id}`}>Undo</QuietButton>}</div>)}</div>;
}
