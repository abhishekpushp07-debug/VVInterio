import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "../ui/dialog";
import { PrimaryButton, QuietButton } from "../glass";

// FM5 F5.2: private 7-day share link (no prices), sent by a WhatsApp tap — no API
const wa = (flat, url) => `https://wa.me/?text=${encodeURIComponent(`Your saved designs for ${flat} from VV Interio (private link, valid 7 days): ${url}`)}`;

export function ShareDialog({ open, onOpenChange, fid, unitId }) {
  const [rows, setRows] = useState([]);
  const [made, setMade] = useState(null);
  const [busy, setBusy] = useState(false);
  const load = () => api.get(`/families/${fid}/shares`).then((r) => setRows(r.data.shares)).catch(() => {});
  useEffect(() => { if (open) { setMade(null); load(); } }, [open]); // eslint-disable-line react-hooks/exhaustive-deps
  const create = () => {
    setBusy(true);
    api.post(`/families/${fid}/shares`, { unit_id: unitId || null }).then((r) => { setMade({ ...r.data, url: `${window.location.origin}${r.data.path}` }); load(); })
      .catch((e) => toast.error(errMsg(e))).finally(() => setBusy(false));
  };
  const revoke = (id) => api.post(`/families/${fid}/shares/${id}/revoke`).then(() => { toast.success("Link revoked"); if (made?.id === id) setMade(null); load(); }).catch((e) => toast.error(errMsg(e)));
  return <Dialog open={open} onOpenChange={onOpenChange}>
    <DialogContent className="max-w-lg rounded-3xl" data-testid="share-dialog">
      <DialogHeader><DialogTitle>Share with the family</DialogTitle>
        <DialogDescription>A private page with their loved designs and hearted pictures. No prices. It stops working after 7 days, or as soon as you revoke it.</DialogDescription></DialogHeader>
      {made ? <div className="space-y-3" data-testid="share-made">
        <input readOnly value={made.url} onFocus={(e) => e.target.select()} className="w-full rounded-xl border border-ink/15 bg-white px-3 py-2 text-sm" data-testid="share-url" />
        <div className="flex flex-wrap gap-2">
          <a href={wa(made.flat, made.url)} target="_blank" rel="noreferrer" className="inline-flex min-h-[44px] items-center rounded-full bg-[#1F7A4D] px-5 text-sm font-semibold text-white" data-testid="share-whatsapp">Send on WhatsApp</a>
          <QuietButton onClick={() => navigator.clipboard?.writeText(made.url).then(() => toast.success("Link copied"))} data-testid="share-copy">Copy link</QuietButton>
        </div></div>
        : <PrimaryButton onClick={create} disabled={busy} className="min-h-[44px]" data-testid="share-create">{busy ? "Making the link…" : "Make a private link"}</PrimaryButton>}
      {rows.length > 0 && <ul className="max-h-48 space-y-1.5 overflow-auto text-sm" data-testid="share-list">{rows.map((r) => <li key={r.id} className="flex items-center gap-2" data-testid={`share-row-${r.id}`}>
        <span className="flex-1 text-ink/70">{r.flat} · {r.status}{r.status === "Active" ? ` until ${new Date(r.expires_at).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}` : ""} · opened {r.opens}×</span>
        {r.status === "Active" && <button type="button" className="min-h-[36px] text-xs font-semibold text-[#9B2C22]" onClick={() => revoke(r.id)} data-testid={`share-revoke-${r.id}`}>Revoke</button>}</li>)}</ul>}
    </DialogContent>
  </Dialog>;
}

// FM5 F5.3: staff-only meeting note → family Timeline (never on the TV, share page or PDF)
export function NoteDialog({ open, onOpenChange, fid, unitId }) {
  const [text, setText] = useState("");
  const save = () => api.post(`/families/${fid}/notes`, { text, unit_id: unitId || null }).then((r) => { toast.success(r.data.message); setText(""); onOpenChange(false); }).catch((e) => toast.error(errMsg(e)));
  return <Dialog open={open} onOpenChange={onOpenChange}>
    <DialogContent className="max-w-lg rounded-3xl" data-testid="note-dialog">
      <DialogHeader><DialogTitle>Meeting note</DialogTitle><DialogDescription>Only staff see this. It is saved to the family's Timeline.</DialogDescription></DialogHeader>
      <textarea value={text} onChange={(e) => setText(e.target.value)} rows={5} maxLength={2000} className="w-full rounded-xl border border-ink/15 bg-white px-3 py-2 text-sm" placeholder="e.g. Wants more storage in the kids' room" data-testid="note-text" />
      <PrimaryButton onClick={save} disabled={!text.trim()} className="min-h-[44px]" data-testid="note-save">Save to Timeline</PrimaryButton>
    </DialogContent>
  </Dialog>;
}
