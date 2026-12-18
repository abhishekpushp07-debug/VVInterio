import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { VvShell } from "./kit";
import { Progress } from "./copy1";
import { plural } from "../../components/TrashButton";

// COPY1 REQ-1966 — Copy history: who, when, source → targets, counts, mode; Undo (30 days) / Retry.
export default function VvCopyHistory() {
  const [d, setD] = useState(null);
  const [err, setErr] = useState(null);
  const load = useCallback(() => api.get("/vv/copy/history").then((r) => setD(r.data)).catch((e) => setErr(errMsg(e))), []);
  useEffect(() => { load(); }, [load]);
  const act = (id, what) => api.post(`/vv/copy/batches/${id}/${what}`).then(load).catch((e) => toast.error(errMsg(e)));
  if (err) return <p className="glass rounded-[22px] p-6 text-ink/70" data-testid="copy-history-denied">{err}</p>;
  return <VvShell title="Copy history" sub="Every copy, who did it, and Undo for 30 days" back="/vv" testid="copy-history">
    {!d ? <div className="h-40 animate-pulse rounded-3xl bg-white/40" /> : !d.batches.length ? <p className="glass rounded-[22px] p-6 text-ink/60" data-testid="copy-history-empty">Nothing copied yet</p>
      : <div className="space-y-3">{d.batches.map((b) => <div key={b.id} className="glass space-y-2 rounded-[22px] p-5" data-testid={`copy-batch-${b.id}`}>
        <div className="flex flex-wrap items-baseline justify-between gap-2"><p className="font-semibold">{b.source_label} → {b.targets.map((t) => t.label).join(", ")}</p>
          <span className="text-xs text-ink/50">{b.by} · {new Date(b.at).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })} · {b.mode === "copy" ? "Copy" : "Link"}</span></div>
        <p className="text-xs text-ink/60" data-testid={`copy-batch-counts-${b.id}`}>{plural(b.totals.patterns, "pattern")} · {plural(b.totals.products, "product")} · {b.totals.categories === 1 ? "1 category" : `${b.totals.categories} categories`} · {plural(b.totals.spaces, "space")} · {b.totals.replace} replaced · {b.totals.skip} skipped</p>
        <Progress b={b} onRetry={() => act(b.id, "retry")} onUndo={() => act(b.id, "undo")} /></div>)}</div>}
  </VvShell>;
}
