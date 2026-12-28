import { useCallback, useEffect, useState } from "react";
import { Search, Bug } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { BookHealth } from "./BookHealth";

const when = (iso) => new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "medium" });

function ErrorRow({ e }) {
  const [open, setOpen] = useState(false);
  return (
    <li data-testid={`errlog-row-${e.id}`} className="rounded-2xl border border-border bg-card p-5">
      <button type="button" data-testid="errlog-row-toggle" onClick={() => setOpen((o) => !o)} className="w-full text-left">
        <div className="flex flex-wrap items-baseline gap-x-6 gap-y-1">
          <span className="font-mono text-base font-semibold" data-testid="errlog-row-ref">Ref {e.ref}</span>
          <span className="text-sm text-muted-foreground" data-testid="errlog-row-time">{when(e.at)}</span>
          <span className="text-sm" data-testid="errlog-row-type">{e.type}</span>
          <span className="text-sm text-muted-foreground">{e.role || "—"}</span>
        </div>
        <p className="mt-1 text-sm text-muted-foreground" data-testid="errlog-row-endpoint">{e.method} {e.endpoint || e.path || "background task"}</p>
        <p className="mt-1 text-sm">{e.what}</p>
      </button>
      {open && (
        <div className="mt-3 space-y-2 text-sm" data-testid="errlog-row-details">
          {e.refs?.length > 1 && <p className="text-muted-foreground">Also: {e.refs.filter((r) => r !== e.ref).join(" · ")}</p>}
          {Object.keys(e.ids || {}).length > 0 && <p className="font-mono text-xs">{Object.entries(e.ids).map(([k, v]) => `${k}=${v}`).join("  ")}</p>}
          {e.trace && <pre data-testid="errlog-row-trace" className="max-h-96 overflow-auto whitespace-pre-wrap rounded-xl bg-muted p-3 font-mono text-xs leading-relaxed">{e.trace}</pre>}
        </div>
      )}
    </li>
  );
}

export default function ErrorLog() {
  const [q, setQ] = useState(() => new URLSearchParams(window.location.search).get("ref") || "");
  const [d, setD] = useState(null);
  const load = useCallback((term) => {
    api.get("/errlog", { params: { q: term } }).then((r) => setD(r.data)).catch((e) => { setD({ errors: [], total: 0 }); toast.error(errMsg(e, "Could not load the Error log")); });
  }, []);
  useEffect(() => { load(q); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const submit = (ev) => { ev.preventDefault(); load(q.trim()); };
  return (
    <div data-testid="studio-errlog-page" className="mx-auto max-w-4xl px-6 py-10">
      <p className="text-xs uppercase tracking-[0.2em] text-muted-foreground">Studio</p>
      <h1 className="mt-1 font-serif text-4xl inline-flex items-center gap-3"><Bug className="h-7 w-7" /> Error log</h1>
      <p className="mt-2 max-w-2xl text-sm text-muted-foreground">
        Every error that showed a Ref in the last 30 days. Search the Ref from a screenshot, open it, and send a screenshot of the details to support.
      </p>
      <div className="mt-6"><BookHealth /></div>
      <form onSubmit={submit} className="mt-6 flex gap-2">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <input data-testid="errlog-search-input" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ref, e.g. 415F1A50"
            className="w-full rounded-full border border-border bg-background py-2.5 pl-9 pr-4 text-sm focus:outline-none focus:ring-2 focus:ring-ring" />
        </div>
        <button data-testid="errlog-search-btn" className="rounded-full bg-primary px-5 py-2.5 text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90">Search</button>
      </form>
      {d === null ? <p className="mt-6 text-sm text-muted-foreground">Loading…</p> : d.errors.length === 0 ? (
        <p data-testid="errlog-empty" className="mt-6 text-sm text-muted-foreground">{q.trim() ? `No error with "${q.trim()}" in the last 30 days.` : "No errors in the last 30 days."}</p>
      ) : (
        <>
          <p className="mt-6 text-sm text-muted-foreground" data-testid="errlog-count">{d.total} error{d.total === 1 ? "" : "s"}{d.total > d.errors.length ? ` · newest ${d.errors.length} shown` : ""}</p>
          <ul className="mt-3 space-y-3" data-testid="errlog-list">{d.errors.map((e) => <ErrorRow key={e.id} e={e} />)}</ul>
        </>
      )}
    </div>
  );
}
