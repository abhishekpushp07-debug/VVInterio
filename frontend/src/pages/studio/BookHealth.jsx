import { useState } from "react";
import { Check, AlertTriangle, BookOpen } from "lucide-react";
import { api, errWithRef } from "../../lib/api";

// PDFX REQ-3005: Owner-only Book health — fonts, PDF engine, storage, a test book build, in plain words (runs on tap: the test build takes a few seconds)
export function BookHealth() {
  const [d, setD] = useState(null);
  const [busy, setBusy] = useState(false);
  const run = () => {
    setBusy(true);
    api.get("/meet3/health", { timeout: 120000 }).then((r) => setD(r.data)).catch((e) => setD({ error: errWithRef(e, "Couldn't run Book health") })).finally(() => setBusy(false));
  };
  return (
    <section data-testid="book-health" className="rounded-2xl border border-border bg-card p-5">
      <div className="flex flex-wrap items-center gap-3">
        <BookOpen className="h-5 w-5" />
        <p className="font-semibold">Book health</p>
        {d && !d.error && <span data-testid="book-health-state" className={`text-sm ${d.ok ? "text-[#1E5B2E]" : "text-[#A2384B]"}`}>{d.ok ? "Everything a PDF needs is here" : "Something a PDF needs is missing"}</span>}
        <button type="button" data-testid="book-health-run" onClick={run} disabled={busy}
          className="ml-auto rounded-full bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground transition-opacity hover:opacity-90 disabled:opacity-50">
          {busy ? "Checking… (a test book is being made)" : d ? "Check again" : "Check now"}
        </button>
      </div>
      {d?.error && <p className="mt-3 text-sm text-[#A2384B]">{d.error}</p>}
      {d?.checks && (
        <ul className="mt-4 space-y-2" data-testid="book-health-checks">
          {d.checks.map((c) => (
            <li key={c.name} data-testid={`book-health-${c.name.toLowerCase().replace(/\s+/g, "-")}`} className="flex items-start gap-3 text-sm">
              {c.ok ? <Check className="mt-0.5 h-4 w-4 shrink-0 text-[#1E5B2E]" /> : <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[#A2384B]" />}
              <span><b className="font-semibold">{c.name}:</b> {c.detail}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
