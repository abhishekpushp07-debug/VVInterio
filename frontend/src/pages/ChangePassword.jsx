import { useState } from "react";
import { KeyRound } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../lib/api";
import { PageHead, PrimaryButton } from "../components/glass";
import { Label, inputCls } from "./People";

const FIELDS = [["current_password", "Current password", "current-password"], ["new_password", "New password", "new-password"], ["confirm_password", "Confirm new password", "new-password"]];

export default function ChangePassword() {
  const empty = { current_password: "", new_password: "", confirm_password: "" };
  const [f, setF] = useState(empty);
  const [error, setError] = useState("");
  const [done, setDone] = useState("");
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError(""); setDone("");
    try {
      const { data } = await api.post("/auth/password", f);
      setF(empty); setDone(data.message); toast.success(data.message);
    } catch (er) { setError(errMsg(er)); } finally { setBusy(false); }
  };
  return (
    <div>
      <PageHead eyebrow="Your account" title="Change password" testid="change-password-title" />
      <form onSubmit={submit} className="max-w-lg space-y-5 rounded-3xl border border-sand bg-white/55 p-7" data-testid="change-password-form">
        {FIELDS.map(([k, label, ac]) => (
          <div key={k}><Label htmlFor={`pw-${k}`}>{label}</Label>
            <input id={`pw-${k}`} type="password" autoComplete={ac} className={inputCls} value={f[k]} onChange={(e) => setF({ ...f, [k]: e.target.value })} data-testid={`pw-${k.replace(/_/g, "-")}-input`} />
          </div>
        ))}
        <p className="text-xs text-ink/55">At least 10 characters. Your other signed-in devices are signed out.</p>
        {error && <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800" data-testid="change-password-error">{error}</div>}
        {done && <div role="status" className="rounded-2xl border border-sky/50 bg-sky-tint px-4 py-3 text-sm font-medium text-ink" data-testid="change-password-success">{done}</div>}
        <PrimaryButton type="submit" loading={busy} disabled={!f.current_password || !f.new_password || !f.confirm_password} className="w-full" data-testid="change-password-submit-btn">
          <KeyRound className="h-4 w-4" /> Change password
        </PrimaryButton>
      </form>
    </div>
  );
}
