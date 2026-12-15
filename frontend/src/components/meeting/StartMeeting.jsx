import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Presentation } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { Dialog, DialogContent, DialogTitle } from "../ui/dialog";
import { PrimaryButton, Segmented } from "../glass";
import { Toggle } from "../kit";
import { FlatFinder } from "./FlatFinder";

// PRES1 REQ-738..742: one primary button → a known flat (≤4 taps) or a guest meeting with nothing required (2 taps)
export function StartMeeting({ className }) {
  const nav = useNavigate();
  const [open, setOpen] = useState(false);
  const [known, setKnown] = useState(false);
  const [place, setPlace] = useState("Home");
  const [pick, setPick] = useState(null);
  const [busy, setBusy] = useState(false);
  const go = async () => {
    setBusy(true);
    try {
      const r = await api.post("/meetings/start", known && pick ? { family_id: pick.family_id, unit_id: pick.unit_id, place } : { place });
      nav(`/present/${r.data.id}`);
    } catch (e) { toast.error(errMsg(e)); setBusy(false); }
  };
  return <>
    <PrimaryButton className={className} onClick={() => { setOpen(true); setBusy(false); }} data-testid="start-meeting-btn"><Presentation className="h-4 w-4" />Start meeting</PrimaryButton>
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogContent className="pearl max-h-[90vh] max-w-lg overflow-y-auto rounded-[30px] border-0 p-7" data-testid="start-meeting-dialog">
        <DialogTitle className="font-serif text-3xl font-medium text-ink">Start a meeting</DialogTitle>
        <label className="flex items-center justify-between gap-3 rounded-2xl px-1 py-2 text-sm font-semibold text-ink">Bring the flat from our records
          <Toggle checked={known} onChange={(x) => { setKnown(x); setPick(null); }} label="Bring the flat from our records" testid="start-known-toggle" /></label>
        {known ? <FlatFinder value={pick} onPick={setPick} />
          : <p className="text-sm text-ink/65">A guest meeting needs nothing. Link the flat any time later and every choice stays.</p>}
        <Segmented value={place} onChange={setPlace} testid="start-place" options={[{ value: "Home", label: "Home" }, { value: "Office", label: "Office" }]} />
        {known && pick && <p className="text-xs text-ink/60" data-testid="start-picked">Starting for {pick.label}</p>}
        <PrimaryButton className="w-full" loading={busy} disabled={known && !pick} onClick={go} data-testid="start-meeting-go">{known ? "Start meeting" : "Start guest meeting"}</PrimaryButton>
      </DialogContent>
    </Dialog>
  </>;
}
