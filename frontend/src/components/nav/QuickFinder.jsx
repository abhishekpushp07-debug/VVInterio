import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Building2, Home, Layers, HeartHandshake, Inbox, Sparkles, LayoutGrid, FileText, Search } from "lucide-react";
import { Dialog, DialogContent, DialogTitle } from "../ui/dialog";
import { api } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { visibleGroups } from "./config";
import { DemoChip } from "./DemoChip";

const ICON = { society: Building2, tower: Layers, flat: Home, family: HeartHandshake, lead: Inbox, look: Sparkles, item: LayoutGrid, page: FileText };
const KIND = { society: "Society", tower: "Tower", flat: "Flat", family: "Family", lead: "Lead", look: "Look", item: "Item", page: "Page" };

export function QuickFinder({ open, onOpenChange }) {
  const { user } = useAuth();
  const nav = useNavigate();
  const [q, setQ] = useState("");
  const [res, setRes] = useState([]);
  const [i, setI] = useState(0);
  const seq = useRef(0);
  const pages = useMemo(() => visibleGroups(user?.role, user).flatMap((g) => g.items.map((l) => ({ kind: "page", id: l.id, title: l.label, sub: g.label, to: l.to }))), [user?.role]);
  useEffect(() => { if (!open) { setQ(""); setRes([]); } }, [open]);
  useEffect(() => {
    const t = q.trim();
    const n = ++seq.current;
    if (t.length < 2) { setRes([]); return undefined; }
    const h = setTimeout(() => api.get("/nav/find", { params: { q: t } }).then((r) => { if (n === seq.current) { setRes(r.data.results); setI(0); } }).catch(() => {}), 120);
    return () => clearTimeout(h);
  }, [q]);
  const t = q.trim().toLowerCase();
  const rows = [...res, ...(t.length >= 2 ? pages.filter((p) => p.title.toLowerCase().includes(t)).slice(0, 6) : [])];
  const go = (r) => { onOpenChange(false); nav(r.to); };
  const key = (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); setI((x) => Math.min(rows.length - 1, x + 1)); }
    if (e.key === "ArrowUp") { e.preventDefault(); setI((x) => Math.max(0, x - 1)); }
    if (e.key === "Enter" && rows[i]) { e.preventDefault(); go(rows[i]); }
  };
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-[640px] gap-0 overflow-hidden rounded-[26px] border-sand bg-paper p-0" data-testid="finder">
        <DialogTitle className="sr-only">Quick finder</DialogTitle>
        <div className="flex items-center gap-3 border-b border-sand px-5">
          <Search className="h-5 w-5 text-ink/40" />
          <input autoFocus value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={key} placeholder="Find a society, tower, flat (C-1102), family, lead, look, item or page"
            className="h-14 flex-1 bg-transparent text-[15px] outline-none" aria-label="Quick finder" data-testid="finder-input" />
        </div>
        <div className="max-h-[60vh] overflow-y-auto p-2" data-testid="finder-results" role="listbox">
          {t.length < 2 && <p className="px-3 py-6 text-sm text-ink/55">Type at least 2 letters. ↑ ↓ to move, Enter to open.</p>}
          {t.length >= 2 && !rows.length && <p className="px-3 py-6 text-sm text-ink/55" data-testid="finder-empty">Nothing matches “{q}”.</p>}
          {rows.map((r, n) => { const I = ICON[r.kind]; return (
            <button type="button" key={`${r.kind}-${r.id}`} onMouseEnter={() => setI(n)} onClick={() => go(r)} role="option" aria-selected={n === i}
              className={`flex w-full items-center gap-3 rounded-2xl px-3 py-2.5 text-left ${n === i ? "bg-[#EAF5FB]" : "hover:bg-white"}`} data-testid={`finder-result-${r.kind}-${r.id}`}>
              <I className="h-4 w-4 shrink-0 text-[#17628D]" />
              <span className="min-w-0 flex-1"><span className="block truncate text-sm font-semibold text-ink">{r.title}</span><span className="block truncate text-xs text-ink/55">{r.sub}</span></span>
              {r.demo && <DemoChip />}
              <span className="text-[10px] font-semibold uppercase tracking-[0.16em] text-ink/40">{KIND[r.kind]}</span>
            </button>); })}
        </div>
      </DialogContent>
    </Dialog>
  );
}
