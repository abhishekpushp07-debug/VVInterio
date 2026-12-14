import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { CheckCircle2, Circle } from "lucide-react";
import { api, errMsg } from "../lib/api";
import { useAuth } from "../lib/auth";
import { Chip, QuietButton } from "./glass";

export default function Approvals({ itemKey, onChange }) {
  const { user } = useAuth();
  const [themes, setThemes] = useState([]);
  const [error, setError] = useState("");
  const load = useCallback(() => api.get(`/library/items/${encodeURIComponent(itemKey)}/readiness`).then((r) => setThemes(r.data.themes)).catch(() => {}), [itemKey]);
  useEffect(() => { load(); }, [load]);
  const can = ["Owner", "Publisher"].includes(user.role);
  const act = async (t, on) => {
    setError("");
    try {
      await api.post(`/library/items/${encodeURIComponent(itemKey)}/${on ? "approve" : "unapprove"}`, { theme: t.toLowerCase() });
      toast.success(on ? `Approved for ${t}` : `Approval withdrawn for ${t}`);
      load(); onChange?.();
    } catch (e) { setError(errMsg(e)); }
  };
  return (
    <section className="rounded-3xl border border-sand bg-white/55 p-5" data-testid="readiness-panel">
      <div className="flex items-center justify-between"><h3 className="display text-2xl">Theme review & release</h3>{!can && <Chip tone="soft">Publisher or owner approves</Chip>}</div>
      <div className="mt-4 space-y-3">
        {themes.map((t) => (
          <div key={t.theme} className="rounded-2xl border border-sand bg-paper/60 p-4" data-testid={`readiness-${t.theme.toLowerCase()}`}>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 font-semibold text-forest">
                {t.approved ? <CheckCircle2 className="h-4 w-4 text-sky-deep" /> : <Circle className="h-4 w-4 text-ink/30" />}
                {t.theme} {t.approved && <span className="text-xs font-normal text-ink/50">approved by {t.by}</span>}
              </div>
              {can && <QuietButton onClick={() => act(t.theme, !t.approved)} data-testid={`${t.approved ? "unapprove" : "approve"}-${t.theme.toLowerCase()}-btn`}>{t.approved ? "Withdraw" : `Approve for ${t.theme}`}</QuietButton>}
            </div>
            {t.reasons.length > 0 && <ul className="mt-2 space-y-1 text-[13px] text-ink/65">{t.reasons.map((r) => <li key={r}>· {r}</li>)}</ul>}
          </div>
        ))}
      </div>
      {error && <div role="alert" className="mt-3 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800" data-testid="approve-error">{error}</div>}
    </section>
  );
}
