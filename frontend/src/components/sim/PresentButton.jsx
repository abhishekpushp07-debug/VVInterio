import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Presentation } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { PrimaryButton, QuietButton } from "../glass";
import { Dialog, DialogContent, DialogTitle } from "../ui/dialog";

// SIM2: "Present" on a flat → Choose family / New family (name optional) → the meeting opens on this flat
export function PresentButton({ unitId, code, small }) {
  const [open, setOpen] = useState(false);
  const [tab, setTab] = useState("new");
  const [name, setName] = useState("");
  const [q, setQ] = useState("");
  const [fams, setFams] = useState([]);
  const [busy, setBusy] = useState(false);
  const nav = useNavigate();
  useEffect(() => {
    if (!open || tab !== "pick") return undefined;
    const t = setTimeout(() => api.get("/families", { params: { q } }).then((r) => setFams((r.data.families || r.data.items || []).slice(0, 12))).catch((e) => { setFams([]); toast.error(errMsg(e)); }), 250);
    return () => clearTimeout(t);
  }, [open, tab, q]);
  const go = async (body) => {
    setBusy(true);
    try { const r = await api.post("/meetings/start", { unit_id: unitId, place: "Home", ...body }); nav(`/present/${r.data.id}`); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return <>
    <PrimaryButton className={small ? "min-h-[44px] px-4 text-sm" : "min-h-[48px]"} onClick={(e) => { e.preventDefault(); e.stopPropagation(); setOpen(true); }} data-testid={`sim-present-${code}`}>
      <Presentation className="h-4 w-4" />Present</PrimaryButton>
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogContent className="max-w-lg bg-[#FBF7F0] p-6" data-testid="sim-present-dialog">
        <DialogTitle className="font-serif text-3xl text-ink">Present flat {code}</DialogTitle>
        <div className="flex gap-2">{[["new", "New family"], ["pick", "Choose family"]].map(([k, l]) => <button key={k} type="button" onClick={() => setTab(k)} data-testid={`sim-present-tab-${k}`}
          className={`min-h-[44px] rounded-full px-4 text-sm font-semibold ${tab === k ? "bg-ink text-white" : "glass text-ink"}`}>{l}</button>)}</div>
        {tab === "new" ? <div className="space-y-3">
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Family name (optional)" className="glass min-h-[48px] w-full rounded-2xl px-4 text-base" data-testid="sim-present-name" />
          <PrimaryButton loading={busy} onClick={() => go({ new_family: true, name })} className="min-h-[48px] w-full" data-testid="sim-present-go">Start presenting</PrimaryButton>
        </div> : <div className="space-y-2">
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search families" className="glass min-h-[48px] w-full rounded-2xl px-4 text-base" data-testid="sim-present-search" />
          <div className="max-h-72 space-y-2 overflow-y-auto">{fams.map((f) => <QuietButton key={f.id} disabled={busy} onClick={() => go({ family_id: f.id })} className="min-h-[48px] w-full justify-start" data-testid={`sim-present-family-${f.id}`}>{f.name}</QuietButton>)}
            {!fams.length && <p className="text-sm text-ink/55">No family found.</p>}</div>
        </div>}
      </DialogContent>
    </Dialog>
  </>;
}
