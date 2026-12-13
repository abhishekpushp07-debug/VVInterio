import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Plus } from "lucide-react";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "../ui/dropdown-menu";
import { Dialog, DialogContent, DialogTitle } from "../ui/dialog";
import { api } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { DemoChip } from "./DemoChip";

const OPTS = [
  { id: "society", label: "New society", to: "/masters?new=1", roles: ["Owner", "Designer"] },
  { id: "tower", label: "New tower", pick: "towers", roles: ["Owner", "Designer"] },
  { id: "flat-type", label: "New flat type", pick: "types", roles: ["Owner", "Designer"] },
  { id: "family", label: "New family", to: "/families?new=1", roles: ["Owner", "Consultant", "Front desk", "Designer"] },
  { id: "lead", label: "New lead", to: "/leads?new=1", roles: ["Owner", "Consultant", "Front desk"] },
  { id: "visit", label: "New visit", to: "/visits/book", roles: ["Owner", "Consultant", "Front desk"] },
];

function PickSociety({ tab, onClose }) {
  const nav = useNavigate();
  const [rows, setRows] = useState(null);
  useEffect(() => { if (tab) api.get("/masters/projects").then((r) => setRows(r.data.projects)); }, [tab]);
  return (
    <Dialog open={!!tab} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-md rounded-[26px] border-sand bg-paper" data-testid="pick-society">
        <DialogTitle className="font-serif text-2xl font-medium">{tab === "towers" ? "Add a tower to…" : "Add a flat type to…"}</DialogTitle>
        <div className="max-h-[50vh] space-y-1 overflow-y-auto">{(rows || []).map((s) => (
          <button type="button" key={s.id} onClick={() => { onClose(); nav(`/masters/${s.id}?tab=${tab}`); }} data-testid={`pick-society-${s.id}`}
            className="flex min-h-[44px] w-full items-center justify-between gap-2 rounded-2xl px-3 text-left text-sm hover:bg-white">
            <span><b className="text-ink">{s.name}</b> <span className="text-ink/55">· {s.city}</span></span>{s.demo && <DemoChip />}</button>))}
          {rows && !rows.length && <p className="text-sm text-ink/60">No societies yet — add one first.</p>}
        </div>
      </DialogContent>
    </Dialog>
  );
}

export function NewMenu({ compact }) {
  const nav = useNavigate();
  const { user } = useAuth();
  const [pick, setPick] = useState(null);
  const opts = OPTS.filter((o) => !o.roles || o.roles.includes(user?.role));
  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <button type="button" data-testid={compact ? "new-menu-btn-mobile" : "new-menu-btn"} aria-label="New"
            className={`flex h-11 items-center justify-center gap-1.5 rounded-full bg-[#1C6E9E] text-sm font-semibold text-white transition-colors hover:bg-[#155a82] ${compact ? "w-11" : "px-5"}`}>
            <Plus className="h-4 w-4" />{!compact && "New"}
          </button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end" className="w-56 rounded-2xl border-sand bg-paper p-1.5" data-testid="new-menu">
          {opts.map((o) => <DropdownMenuItem key={o.id} onSelect={() => (o.pick ? setPick(o.pick) : nav(o.to))} className="min-h-[40px] cursor-pointer rounded-xl text-sm" data-testid={`new-${o.id}`}>{o.label}</DropdownMenuItem>)}
        </DropdownMenuContent>
      </DropdownMenu>
      <PickSociety tab={pick} onClose={() => setPick(null)} />
    </>
  );
}
