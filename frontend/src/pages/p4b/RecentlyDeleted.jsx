import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { RotateCcw } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { PageHead, QuietButton } from "../../components/glass";
import { canEdit, restoreTrash } from "../../components/TrashButton";
import { useAuth } from "../../lib/auth";

const LABEL = { project: "Project", tower: "Tower", floor: "Floor", flat: "Flat", flat_type: "Flat type", film: "Film", item: "Library item", picture: "Picture", board: "Mood board / poster", family: "Family", person: "Person" };

export default function RecentlyDeleted() {
  const [rows, setRows] = useState(null);
  const [kind, setKind] = useState("");
  const { user } = useAuth();
  const may = (x) => (x.kind === "family" || x.kind === "person" ? user?.role === "Owner" : canEdit(user));
  const load = useCallback(() => api.get("/trash", { params: { kind: kind || undefined } }).then((r) => setRows(r.data.items)).catch((e) => toast.error(errMsg(e))), [kind]);
  useEffect(() => { load(); }, [load]);
  const restore = async (x) => {
    if (x.kind === "family" || x.kind === "person") {
      try { const r = await api.post(x.kind === "family" ? `/families/${x.record_id}/restore` : `/people/${x.record_id}/restore`); toast.success(r.data.message || "Restored"); load(); } catch (e) { toast.error(errMsg(e)); }
    } else restoreTrash(x.id, load);
  };
  return <div className="space-y-6" data-testid="recently-deleted">
    <PageHead eyebrow="Masters" title="Recently deleted" testid="recently-deleted-title">
      <select value={kind} onChange={(e) => setKind(e.target.value)} className="glass h-10 rounded-full px-3 text-sm" aria-label="Kind" data-testid="recently-deleted-kind"><option value="">Everything</option>{Object.entries(LABEL).map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>
    </PageHead>
    {!rows ? <div className="h-40 lg-skeleton rounded-3xl" /> : !rows.length ? <p className="text-sm text-ink/55" data-testid="recently-deleted-empty">Nothing deleted.</p> :
      <div className="glass divide-y divide-sand rounded-[26px] px-5">{rows.map((x) => <div key={`${x.kind}-${x.id}`} className="flex flex-wrap items-center gap-3 py-3 text-sm" data-testid={`deleted-${x.kind}-${x.record_id}`}>
        <span className="w-36 text-xs font-semibold uppercase tracking-[0.14em] text-ink/50">{LABEL[x.kind] || x.kind}</span><span className="min-w-0 flex-1 font-semibold">{x.label}</span>
        <span className="text-xs text-ink/50">{x.by ? `by ${x.by} · ` : ""}{(x.at || "").slice(0, 16).replace("T", " ")}</span>
        {may(x) && <QuietButton onClick={() => restore(x)} data-testid={`restore-${x.kind}-${x.record_id}`}><RotateCcw className="h-4 w-4" />Restore</QuietButton>}</div>)}</div>}
  </div>;
}
