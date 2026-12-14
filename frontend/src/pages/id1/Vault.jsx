import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Archive, Link2, Lock, ShieldCheck } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { Chip, PageHead, PrimaryButton, QuietButton } from "../../components/glass";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "../../components/ui/dialog";
import { useTaxonomy } from "./common";

const field = "h-10 w-full rounded-full border border-sand bg-white/80 px-3 text-sm";
const KIND = { pinterest_pin: "Pinterest pin", pinterest_board: "Pinterest board", pinterest_profile: "Pinterest profile", google_images: "Google Images", livspace: "Livspace", image_link: "Image link", web_page: "Web page" };
const LIC = [["cc0", "CC0"], ["pdm", "Public domain"], ["by", "CC BY"], ["by-sa", "CC BY-SA"], ["permission", "Written permission"]];

// Pinterest's official widget renders the pin / board itself; we never store the file
function PinEmbed({ v }) {
  const ref = useRef(null);
  useEffect(() => {
    const build = () => window.PinUtils?.build?.();
    if (!document.getElementById("pinterest-pinit")) {
      const s = document.createElement("script");
      s.id = "pinterest-pinit"; s.async = true; s.defer = true; s.src = "https://assets.pinterest.com/js/pinit.js";
      s.onload = build;
      document.body.appendChild(s);
    } else build();
    const t = setTimeout(() => { if (ref.current?.querySelector("a[data-pin-do]")) build(); }, 2500); // retry if the widget missed this anchor
    return () => clearTimeout(t);
  }, [v.url]);
  const board = v.kind !== "pinterest_pin";
  return (
    <div ref={ref} className="min-h-[120px] overflow-hidden" data-testid={`pin-embed-${v.id}`}>
      {board ? <a data-pin-do={v.kind === "pinterest_profile" ? "embedUser" : "embedBoard"} data-pin-board-width="320" data-pin-scale-height="240" data-pin-scale-width="80" href={v.url}>Open on Pinterest</a>
        : <a data-pin-do="embedPin" data-pin-width="medium" href={v.url}>Open on Pinterest</a>}
    </div>
  );
}

function ImportDialog({ v, onClose, done }) {
  const [e, setE] = useState({ licence_code: "", licence_url: "", source_page_url: v.source_page || (v.kind === "web_page" ? v.url : ""), image_url: v.image_url || "", creator: "", evidence_note: "", checked: false });
  const ok = e.licence_code && e.licence_url && e.source_page_url && e.creator && e.evidence_note.length >= 10 && e.checked;
  const go = async () => { try { await api.post(`/pictures/vault/${v.id}/import`, e); toast.success("Imported to the picture queue with licence evidence"); done(); } catch (er) { toast.error(errMsg(er)); } };
  const set = (k) => (ev) => setE({ ...e, [k]: ev.target.value });
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-lg rounded-[26px] border-sand bg-paper" data-testid="vault-import-dialog">
        <DialogTitle className="font-serif text-2xl font-medium">Verify licence & import</DialogTitle>
        <DialogDescription className="text-sm text-ink/70">Only free licences that allow commercial use (CC0, public domain, CC BY, CC BY-SA) or written permission. Record where you saw the licence.</DialogDescription>
        <div className="space-y-2">
          <select className={field} value={e.licence_code} onChange={set("licence_code")} data-testid="import-licence"><option value="">Licence on the source page…</option>{LIC.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>
          <input className={field} placeholder="Licence link (e.g. https://creativecommons.org/licenses/by/4.0/)" value={e.licence_url} onChange={set("licence_url")} data-testid="import-licence-url" />
          <input className={field} placeholder="Source page URL" value={e.source_page_url} onChange={set("source_page_url")} data-testid="import-source-page" />
          <input className={field} placeholder="Direct image URL" value={e.image_url} onChange={set("image_url")} data-testid="import-image-url" />
          <input className={field} placeholder="Creator / photographer" value={e.creator} onChange={set("creator")} data-testid="import-creator" />
          <textarea className="w-full rounded-2xl border border-sand bg-white/80 p-3 text-sm" rows={2} placeholder="Evidence: where the licence is stated on the page" value={e.evidence_note} onChange={set("evidence_note")} data-testid="import-evidence" />
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={e.checked} onChange={(ev) => setE({ ...e, checked: ev.target.checked })} data-testid="import-checked" />I checked the licence on the source page myself</label>
        </div>
        <div className="flex justify-end gap-2"><QuietButton onClick={onClose} data-testid="import-cancel">Cancel</QuietButton><PrimaryButton onClick={go} disabled={!ok} data-testid="import-submit"><ShieldCheck className="h-4 w-4" />Import</PrimaryButton></div>
      </DialogContent>
    </Dialog>
  );
}

function Row({ v, t, reload, onImport }) {
  const pin = v.kind.startsWith("pinterest");
  const archive = async () => { try { await api.delete(`/pictures/vault/${v.id}`); reload(); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="glass flex flex-col gap-3 rounded-[22px] p-4" data-testid={`vault-item-${v.id}`}>
      <div className="flex flex-wrap items-center gap-2"><Chip tone="line" data-testid={`vault-kind-${v.id}`}>{KIND[v.kind]}</Chip><Chip tone="soft"><Lock className="h-3 w-3" />Private reference</Chip>
        {v.imported_picture_id && <Chip tone="ok">Imported with evidence</Chip>}</div>
      {pin ? <PinEmbed v={v} /> : <a href={v.url} target="_blank" rel="noopener noreferrer" className="flex items-center gap-2 break-all text-sm text-[#1F74B3] underline" data-testid={`vault-link-${v.id}`}><Link2 className="h-4 w-4 shrink-0" />{v.url.slice(0, 120)}</a>}
      {v.note && <p className="text-sm text-ink/70">{v.note}</p>}
      <div className="text-xs text-ink/50">{[t.rooms.find((r) => r.id === v.room_class)?.label, t.styles.find((s) => s.id === v.style)?.label, v.by].filter(Boolean).join(" · ")}</div>
      <div className="mt-auto flex flex-wrap gap-2">
        {pin ? <p className="text-xs text-ink/60" data-testid={`vault-pin-note-${v.id}`}>Shown only through Pinterest's own embed — never stored, never in PDFs or the website.</p>
          : !v.imported_picture_id && <PrimaryButton onClick={() => onImport(v)} data-testid={`vault-import-${v.id}`}><ShieldCheck className="h-4 w-4" />Verify licence & import</PrimaryButton>}
        <QuietButton onClick={archive} data-testid={`vault-archive-${v.id}`}><Archive className="h-4 w-4" />Archive</QuietButton>
      </div>
    </div>
  );
}

export default function Vault() {
  const { user } = useAuth();
  const t = useTaxonomy();
  const [items, setItems] = useState(null);
  const [f, setF] = useState({ url: "", note: "", room_class: "", style: "" });
  const [imp, setImp] = useState(null);
  const can = ["Owner", "Designer"].includes(user?.role);
  const load = useCallback(() => (can ? api.get("/pictures/vault").then((r) => setItems(r.data.items)).catch((e) => toast.error(errMsg(e))) : null), [can]);
  useEffect(() => { load(); }, [load]);
  if (t?.denied || !["Owner", "Designer"].includes(user?.role)) return <div className="glass rounded-[26px] p-8" data-testid="vault-no-access"><h1 className="font-serif text-3xl">Inspiration vault</h1><p className="mt-2 text-sm text-ink/70">Only the Owner or a Designer can use the inspiration vault.</p></div>;
  if (!t || !items) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const add = async () => { try { await api.post("/pictures/vault", { ...f, room_class: f.room_class || null, style: f.style || null }); setF({ url: "", note: "", room_class: "", style: "" }); toast.success("Saved to the private vault"); load(); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="space-y-6" data-testid="vault-page">
      <PageHead eyebrow="Design · pictures" title="Inspiration vault" testid="vault-title" />
      <p className="max-w-2xl text-sm text-ink/70">Paste any link — Google Images, Livspace, Pinterest, anywhere. It stays a private staff reference: nothing is downloaded, nothing is shown to families or printed. Only a picture with licence evidence from its source page can be imported.</p>
      <section className="glass grid gap-2 rounded-[26px] p-5 md:grid-cols-[2fr_1fr_1fr_1fr_auto]" data-testid="vault-add">
        <input className={field} placeholder="Paste a link" value={f.url} onChange={(e) => setF({ ...f, url: e.target.value })} data-testid="vault-url" />
        <input className={field} placeholder="Note" value={f.note} onChange={(e) => setF({ ...f, note: e.target.value })} data-testid="vault-note" />
        <select className={field} value={f.room_class} onChange={(e) => setF({ ...f, room_class: e.target.value })} data-testid="vault-room"><option value="">Room</option>{t.rooms.map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}</select>
        <select className={field} value={f.style} onChange={(e) => setF({ ...f, style: e.target.value })} data-testid="vault-style"><option value="">Style</option>{t.styles.map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}</select>
        <PrimaryButton onClick={add} disabled={f.url.length < 8} data-testid="vault-add-btn">Save</PrimaryButton>
      </section>
      {!items.length ? <div className="rounded-[26px] border border-sand bg-white/60 p-10 text-center text-sm text-ink/60" data-testid="vault-empty">No references yet.</div>
        : <div className="grid items-start gap-4 md:grid-cols-2 xl:grid-cols-3" data-testid="vault-list">{items.map((v) => <Row key={v.id} v={v} t={t} reload={load} onImport={setImp} />)}</div>}
      {imp && <ImportDialog v={imp} onClose={() => setImp(null)} done={() => { setImp(null); load(); }} />}
    </div>
  );
}
