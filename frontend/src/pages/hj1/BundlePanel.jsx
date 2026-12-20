import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { PackageOpen } from "lucide-react";
import { api, errMsg } from "../../lib/api";

// HJ2 bundle (Owner): export on preview → ship with the next release → import once on production → verify → undo.
const btn = "min-h-[40px] rounded-full bg-ink px-4 text-xs font-semibold text-white disabled:opacity-40";

export function BundlePanel() {
  const [d, setD] = useState(null);
  const load = useCallback(() => api.get("/hj2/bundle").then((r) => setD(r.data)).catch(() => {}), []);
  useEffect(() => { load(); }, [load]);
  const running = d?.job?.state === "running";
  useEffect(() => { if (!running) return undefined; const t = setInterval(load, 2000); return () => clearInterval(t); }, [running, load]);
  if (!d) return null;
  const call = (path, ok) => api.post(path).then(() => { toast.success(ok); load(); }).catch((e) => toast.error(errMsg(e)));
  const s = d.shipped;
  const active = d.imports.find((b) => !b.reverted_at);
  return <section className="glass mb-6 rounded-2xl px-5 py-4 text-sm" data-testid="hj-bundle">
    <p className="mb-1 flex items-center gap-2 font-semibold"><PackageOpen className="h-4 w-4" /> Library bundle (one-time move to production)</p>
    <p className="text-xs text-ink/60" data-testid="hj-bundle-shipped">{s ? `Shipped with this release: ${s.items} jewels (${s.approved} approved) · ${s.assets} pictures${s.exported_at ? ` · exported ${s.exported_at.slice(0, 10)}` : ""} · ${d.shipped_present_here} already here` : "No bundle shipped with this release yet."}</p>
    {d.job && <p className="text-xs text-ink/60" data-testid="hj-bundle-job">Last job: {d.job.kind} · {d.job.state}{d.job.result ? ` · ${JSON.stringify(d.job.result)}` : ""}{d.job.error ? ` · ${d.job.error}` : ""}</p>}
    <div className="mt-2 flex flex-wrap gap-2">
      <button type="button" className={btn} disabled={running} onClick={() => call("/hj2/bundle/export", "Exporting…")} data-testid="hj-bundle-export">Export bundle</button>
      <button type="button" className={btn} disabled={running || !s} onClick={() => call("/hj2/bundle/import", "Importing…")} data-testid="hj-bundle-import">Import bundle</button>
      {active && <button type="button" className={btn} disabled={running} onClick={() => call(`/hj2/bundle/revert/${active.id}`, "Import undone")} data-testid="hj-bundle-undo">Undo import ({active.items} jewels)</button>}
    </div>
  </section>;
}
