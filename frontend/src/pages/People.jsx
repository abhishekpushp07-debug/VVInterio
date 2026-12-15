import { useCallback, useEffect, useState } from "react";
import { KeyRound, Lock, UserPlus } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../lib/api";
import { useAuth } from "../lib/auth";
import { Chip, PageHead, PrimaryButton, QuietButton } from "../components/glass";
import { Dialog, DialogContent, DialogTitle } from "../components/ui/dialog";
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogTitle } from "../components/ui/alert-dialog";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../components/ui/select";

export const Denied = ({ message, testid }) => (
  <div className="flex max-w-xl items-start gap-4 rounded-3xl glass p-8" data-testid={testid}>
    <Lock className="mt-1 h-5 w-5 shrink-0 text-brass" />
    <div>
      <div className="display text-2xl" data-testid={`${testid}-message`}>{message}</div>
      <p className="mt-2 text-sm text-ink/60">Ask the studio owner if you need this changed.</p>
    </div>
  </div>
);

export const inputCls = "glass h-12 w-full rounded-2xl px-4 ring-1 ring-forest/10 ring-1 ring-forest/10 text-[15px] outline-none focus:shadow-[0_8px_30px_rgba(90,180,229,0.16)]";
export const Label = ({ children, htmlFor }) => <label htmlFor={htmlFor} className="mb-2 block text-[11px] font-semibold uppercase tracking-[0.14em] text-forest/60">{children}</label>;

function AddPerson({ open, onOpenChange, roles, branches, onAdded }) {
  const empty = { name: "", email: "", role: "", branch: branches[0] || "" };
  const [f, setF] = useState(empty);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (open) { setF({ ...empty, branch: branches[0] || "" }); setError(""); } }, [open]); // eslint-disable-line
  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post("/people", f);
      toast.success(`${data.person.name} added`, { description: `Temporary password ${data.temporary_password} — copy also in the test outbox` });
      onAdded();
      onOpenChange(false);
    } catch (er) { setError(errMsg(er)); } finally { setBusy(false); }
  };
  const ok = f.name.trim() && f.email.trim() && f.role && f.branch;
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg border-0 bg-paper p-7" data-testid="add-person-dialog">
        <DialogTitle className="display text-3xl">Add an employee</DialogTitle>
        <form onSubmit={submit} className="mt-4 space-y-4">
          <div><Label htmlFor="p-name">Full name</Label><input id="p-name" className={inputCls} value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} data-testid="person-name-input" /></div>
          <div><Label htmlFor="p-email">Email</Label><input id="p-email" type="email" className={inputCls} value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} data-testid="person-email-input" /></div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div><Label>Role</Label>
              <Select value={f.role} onValueChange={(v) => setF({ ...f, role: v })}>
                <SelectTrigger className="glass h-12 rounded-2xl border-white/80" data-testid="person-role-select"><SelectValue placeholder="Choose role" /></SelectTrigger>
                <SelectContent>{roles.map((r) => <SelectItem key={r} value={r} data-testid={`role-option-${r.toLowerCase().replace(/\s+/g, "-")}`}>{r}</SelectItem>)}</SelectContent>
              </Select>
            </div>
            <div><Label>Branch</Label>
              <Select value={f.branch} onValueChange={(v) => setF({ ...f, branch: v })}>
                <SelectTrigger className="glass h-12 rounded-2xl border-white/80" data-testid="person-branch-select"><SelectValue placeholder="Choose branch" /></SelectTrigger>
                <SelectContent>{branches.map((b) => <SelectItem key={b} value={b} data-testid={`branch-option-${b.toLowerCase().replace(/\s+/g, "-")}`}>{b}</SelectItem>)}</SelectContent>
              </Select>
            </div>
          </div>
          {error && <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800" data-testid="add-person-error">{error}</div>}
          <PrimaryButton type="submit" disabled={!ok} loading={busy} className="w-full" data-testid="add-person-submit-btn">Add employee</PrimaryButton>
          <p className="text-xs text-ink/50">A temporary password is created. Outbound email is off — the welcome note goes to the in-app test outbox.</p>
        </form>
      </DialogContent>
    </Dialog>
  );
}

export default function People() {
  const { user } = useAuth();
  const [d, setD] = useState(null);
  const [denied, setDenied] = useState("");
  const [branches, setBranches] = useState([]);
  const [add, setAdd] = useState(false);
  const [revoke, setRevoke] = useState(null);
  const [reset, setReset] = useState(null);
  const [temp, setTemp] = useState(null);
  const load = useCallback(() => api.get("/people").then((r) => setD(r.data)).catch((e) => setDenied(errMsg(e))), []);
  useEffect(() => { load(); api.get("/studio").then((r) => setBranches(r.data.branches)).catch(() => {}); }, [load]);
  if (denied) return <><PageHead eyebrow="Owner" title="People" testid="people-title" /><Denied message={denied} testid="people-denied" /></>;
  const doRevoke = async () => {
    try { await api.post(`/people/${revoke.id}/revoke`); toast.success(`${revoke.name} can no longer sign in`); load(); } catch (e) { toast.error(errMsg(e)); }
    setRevoke(null);
  };
  const doReset = async () => {
    try { const { data } = await api.post(`/people/${reset.id}/reset-password`); setTemp({ name: data.person.name, password: data.temporary_password }); } catch (e) { toast.error(errMsg(e)); }
    setReset(null);
  };
  return (
    <div>
      <PageHead eyebrow="Owner · staff access" title="People" testid="people-title">
        <PrimaryButton onClick={() => setAdd(true)} data-testid="add-person-btn"><UserPlus className="h-4 w-4" /> Add employee</PrimaryButton>
      </PageHead>
      <div className="overflow-hidden rounded-3xl glass" data-testid="people-list">
        {d?.people.map((p) => (
          <div key={p.id} className="flex flex-col gap-3 border-b border-sand px-5 py-4 last:border-0 md:flex-row md:items-center md:gap-6" data-testid={`person-row-${p.email}`}>
            <div className="min-w-0 flex-1">
              <div className="font-serif text-xl text-forest" data-testid="person-name">{p.name}</div>
              <div className="truncate text-sm text-ink/55">{p.email}</div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Chip tone="line" data-testid="person-role">{p.role_label || p.role}</Chip>
              <Chip tone="soft" data-testid="person-branch">{p.branch}</Chip>
              {p.active ? <Chip tone="ok" data-testid="person-status">Active</Chip> : <Chip tone="danger" data-testid="person-status">Revoked</Chip>}
            </div>
            <div className="flex flex-wrap gap-1 md:justify-end">
              {p.active && p.id !== user.id && (<>
                {p.role === "Consultant" && <QuietButton onClick={() => api.post(`/people/${p.id}/sales-manager`, { on: !p.sales_manager }).then(() => { toast.success(p.sales_manager ? `${p.name} is a Consultant` : `${p.name} is now a Sales Manager`); load(); }).catch((e) => toast.error(errMsg(e)))}
                  data-testid={`sales-manager-btn-${p.email}`} className="whitespace-nowrap">{p.sales_manager ? "Make Consultant" : "Make Sales Manager"}</QuietButton>}
                <QuietButton onClick={() => setReset(p)} data-testid={`reset-password-btn-${p.email}`} className="whitespace-nowrap"><KeyRound className="h-4 w-4" /> Reset password</QuietButton>
                <QuietButton onClick={() => setRevoke(p)} data-testid={`revoke-btn-${p.email}`} className="text-red-800">Revoke</QuietButton>
              </>)}
            </div>
          </div>
        ))}
      </div>
      {d && <AddPerson open={add} onOpenChange={setAdd} roles={d.roles} branches={branches} onAdded={load} />}
      <AlertDialog open={!!reset} onOpenChange={(o) => !o && setReset(null)}>
        <AlertDialogContent className="bg-paper" data-testid="reset-password-dialog">
          <AlertDialogTitle className="display text-2xl">Reset {reset?.name}&apos;s password?</AlertDialogTitle>
          <AlertDialogDescription>Their current password stops working and their open sessions end. A temporary password is shown once.</AlertDialogDescription>
          <AlertDialogFooter>
            <AlertDialogCancel className="min-h-[44px] rounded-2xl" data-testid="reset-password-cancel-btn">Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={doReset} className="min-h-[44px] rounded-2xl" data-testid="reset-password-confirm-btn">Reset password</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
      <Dialog open={!!temp} onOpenChange={(o) => !o && setTemp(null)}>
        <DialogContent className="max-w-md border-0 bg-paper p-7" data-testid="temp-password-dialog">
          <DialogTitle className="display text-2xl">Temporary password for {temp?.name}</DialogTitle>
          <div className="mt-3 select-all rounded-2xl glass px-4 py-3 font-mono text-lg text-ink" data-testid="temp-password-value">{temp?.password}</div>
          <p className="mt-2 text-xs text-ink/55">Shown only once — share it in person. They can change it under Change password after signing in.</p>
          <PrimaryButton onClick={() => setTemp(null)} className="mt-4 w-full" data-testid="temp-password-done-btn">Done</PrimaryButton>
        </DialogContent>
      </Dialog>
      <AlertDialog open={!!revoke} onOpenChange={(o) => !o && setRevoke(null)}>
        <AlertDialogContent className="bg-paper" data-testid="revoke-dialog">
          <AlertDialogTitle className="display text-2xl">Revoke {revoke?.name}?</AlertDialogTitle>
          <AlertDialogDescription>Their open sessions end immediately and they cannot sign in again.</AlertDialogDescription>
          <AlertDialogFooter>
            <AlertDialogCancel className="min-h-[44px] rounded-2xl" data-testid="revoke-cancel-btn">Keep access</AlertDialogCancel>
            <AlertDialogAction onClick={doRevoke} className="min-h-[44px] rounded-2xl bg-red-800 hover:bg-red-900" data-testid="revoke-confirm-btn">Revoke access</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
