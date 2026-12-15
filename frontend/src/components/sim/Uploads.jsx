import { useRef, useState } from "react";
import { EyeOff, Eye, Link2, Trash2, Upload } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { QuietButton } from "../glass";

// SIM1: uploads on a society / tower / flat — videos (YouTube), walkthrough links, 2D plan, 3D views
export function Uploads({ kind, id, items, inherited = [], flatId, onChange, note, testid = "sim-uploads" }) {
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const file = useRef(null);
  const [pk, setPk] = useState("2d");
  const paste = async () => {
    if (!url.trim()) return;
    setBusy(true);
    try { await api.post(`/fm1/panel/${kind}/${id}/paste`, { url: url.trim(), level: "general" }); setUrl(""); toast.success("Added"); onChange(); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  const upload = async (f) => {
    if (!f) return;
    const fd = new FormData();
    fd.append("kind", pk);
    fd.append(kind === "tower" ? "tower_id" : kind === "project" ? "site_id" : "unit_id", id);
    fd.append("file", f);
    setBusy(true);
    try { await api.post("/plans", fd); toast.success(pk === "2d" ? "2D plan added" : "3D view added"); onChange(); } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  const remove = async (m) => {
    try { if (m.media === "plan") await api.delete(`/plans/${m.plan_id}`); else await api.delete(`/sim/links/${m.media}/${m.link_id}`); onChange(); } catch (e) { toast.error(errMsg(e)); }
  };
  const hide = async (m) => { try { await api.post(`/sim/flats/${flatId}/hide`, { key: m.key, hidden: !m.hidden }); onChange(); } catch (e) { toast.error(errMsg(e)); } };
  return <section className="glass space-y-3 rounded-[24px] p-5" data-testid={testid}>
    <div className="eyebrow">Videos, walkthroughs and plans</div>
    {note && <p className="text-xs text-ink/60" data-testid={`${testid}-note`}>{note}</p>}
    <ul className="space-y-2">
      {inherited.map((m) => <li key={m.key} className={`flex items-center gap-3 rounded-2xl bg-white/60 px-3 py-2 text-sm ${m.hidden ? "opacity-50" : ""}`} data-testid={`${testid}-inherited-${m.key}`}>
        <span className="w-24 shrink-0 text-xs font-semibold text-ink/55">{m.type}</span><span className="flex-1 truncate text-ink">{m.title}</span>
        <span className="text-xs text-ink/55">from {m.from}</span>
        <button type="button" onClick={() => hide(m)} className="rounded-full p-2 text-ink/60 hover:bg-white" aria-label={m.hidden ? "Show for this flat" : "Hide for this flat"} data-testid={`${testid}-hide-${m.key}`}>
          {m.hidden ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}</button></li>)}
      {items.map((m) => <li key={m.key} className="flex items-center gap-3 rounded-2xl bg-white/80 px-3 py-2 text-sm" data-testid={`${testid}-own-${m.key}`}>
        <span className="w-24 shrink-0 text-xs font-semibold text-ink/55">{m.type}</span><span className="flex-1 truncate text-ink">{m.title}</span>
        <button type="button" onClick={() => remove(m)} className="rounded-full p-2 text-ink/60 hover:bg-white" aria-label="Remove" data-testid={`${testid}-remove-${m.key}`}><Trash2 className="h-4 w-4" /></button></li>)}
      {!items.length && !inherited.length && <li className="text-sm text-ink/55">Nothing yet.</li>}
    </ul>
    <div className="flex flex-wrap items-center gap-2">
      <input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="Paste a YouTube or walkthrough link" className="glass min-h-[44px] min-w-[220px] flex-1 rounded-full px-4 text-sm" data-testid={`${testid}-url`} />
      <QuietButton onClick={paste} disabled={busy} className="min-h-[44px]" data-testid={`${testid}-add-link`}><Link2 className="h-4 w-4" />Add link</QuietButton>
      <select value={pk} onChange={(e) => setPk(e.target.value)} className="glass min-h-[44px] rounded-full px-3 text-sm" data-testid={`${testid}-plan-kind`}><option value="2d">2D plan</option><option value="3d">3D view</option></select>
      <QuietButton onClick={() => file.current?.click()} disabled={busy} className="min-h-[44px]" data-testid={`${testid}-add-file`}><Upload className="h-4 w-4" />Upload</QuietButton>
      <input ref={file} type="file" accept=".jpg,.jpeg,.png,.webp,.pdf" className="hidden" onChange={(e) => upload(e.target.files?.[0])} data-testid={`${testid}-file`} />
    </div>
  </section>;
}

// Delete = archive with Undo (refused with the reason, e.g. the family's name)
export async function archive(kind, id, label, onDone) {
  try {
    const r = await api.post(`/trash/delete/${kind}/${id}`);
    toast.success(`${label} deleted`, { action: { label: "Undo", onClick: async () => { try { await api.post(`/trash/restore/${r.data.trash_id}`); window.location.reload(); } catch (e) { toast.error(errMsg(e)); } } }, duration: 8000 });
    onDone(true);
  } catch (e) { toast.error(errMsg(e)); }
}
