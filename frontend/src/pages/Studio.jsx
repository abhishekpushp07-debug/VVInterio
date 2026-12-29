import { Link } from "react-router-dom";
import { useEffect, useState } from "react";
import { Plus, X } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../lib/api";
import { useAuth } from "../lib/auth";
import { PageHead, PrimaryButton, QuietButton } from "../components/glass";
import { WhereBanner } from "./studio/Sto3Panel";
import { Denied, Label, inputCls } from "./People";
import { Toggle } from "../components/kit";
import { InDesignInMeeting } from "./studio/InDesignInMeeting";

function MeetingPrices() {
  const [on, setOn] = useState(null);
  useEffect(() => { api.get("/settings/meeting-prices").then((r) => setOn(r.data.allowed)).catch(() => {}); }, []);
  const set = async (v) => { try { const r = await api.patch("/settings/meeting-prices", { allowed: v }); setOn(r.data.allowed); toast.success(r.data.message); } catch (e) { toast.error(errMsg(e)); } };
  if (on === null) return null;
  return <section className="glass flex flex-wrap items-center gap-4 rounded-[22px] p-5" data-testid="meeting-prices-setting">
    <Toggle checked={on} onChange={set} label="Allow prices in meetings" testid="meeting-prices-toggle" />
    <div className="min-w-0 flex-1"><div className="font-semibold">Allow prices in meetings</div>
      <p className="text-sm text-ink/60">Off: no price, range or price explanation anywhere in a meeting or on the TV. On: the Owner and Sales Managers get the “Show prices” switch, off at the start of every meeting. Prices always stay on each family’s private Pricing page; new Selection PDFs never carry prices.</p></div>
  </section>;
}

function PdfInMeeting() {  // MEET3: Owner switch, default OFF — no PDF made / downloaded / shared inside a meeting or on the TV
  const [on, setOn] = useState(null);
  useEffect(() => { api.get("/meet3/settings").then((r) => setOn(r.data.pdf_in_meeting)).catch(() => {}); }, []);
  const set = async (v) => { try { const r = await api.patch("/meet3/settings", { pdf_in_meeting: v }); setOn(r.data.pdf_in_meeting); toast.success(v ? "PDF in meeting is on" : "PDF in meeting is off"); } catch (e) { toast.error(errMsg(e)); } };
  if (on === null) return null;
  return <section className="glass flex flex-wrap items-center gap-4 rounded-[22px] p-5" data-testid="pdf-in-meeting-setting">
    <Toggle checked={on} onChange={set} label="PDF in meeting" testid="pdf-in-meeting-toggle" />
    <div className="min-w-0 flex-1"><div className="font-semibold">PDF in meeting</div>
      <p className="text-sm text-ink/60">Off: Confirm only freezes the version — PDFs are made from each family's profile (Confirmed selections). On: Heart, Summary and the versions list offer the book PDF again.</p></div>
  </section>;
}

function NewDesignBook() {  // BOOK3: Owner switch, default ON (Owner approved) — PDFs made from now on use the New design book; older copies never change
  const [on, setOn] = useState(null);
  useEffect(() => { api.get("/design3/settings").then((r) => setOn(r.data.new_design)).catch(() => {}); }, []);
  const set = async (v) => { try { const r = await api.patch("/design3/settings", { new_design: v }); setOn(r.data.new_design); toast.success(v ? "New design book is on" : "New design book is off"); } catch (e) { toast.error(errMsg(e)); } };
  if (on === null) return null;
  return <section className="glass flex flex-wrap items-center gap-4 rounded-[22px] p-5" data-testid="new-design-book-setting">
    <Toggle checked={on} onChange={set} label="New design book" testid="new-design-book-toggle" />
    <div className="min-w-0 flex-1"><div className="font-semibold">New design book</div>
      <p className="text-sm text-ink/60">On: Create PDF and Make again in each family's Confirmed selections make the new, more detailed design book (one section per room, palettes, materials, notes, Home Jewels, contact page). Off: the classic book. Books already made never change.</p></div>
  </section>;
}

function FcSwap() {  // INSP6: Owner switch, default ON — the Inspiration chapter's Inspirational and WoA "False ceiling" trade places
  const [on, setOn] = useState(null);
  useEffect(() => { api.get("/insp6/settings").then((r) => setOn(r.data.fc_swap)).catch(() => {}); }, []);
  const set = async (v) => { try { const r = await api.patch("/insp6/settings", { fc_swap: v }); setOn(r.data.fc_swap); toast.success(v ? "False ceiling swap is on" : "False ceiling swap is off"); } catch (e) { toast.error(errMsg(e)); } };
  if (on === null) return null;
  return <section className="glass flex flex-wrap items-center gap-4 rounded-[22px] p-5" data-testid="fc-swap-setting">
    <Toggle checked={on} onChange={set} label="False ceiling swap" testid="fc-swap-toggle" />
    <div className="min-w-0 flex-1"><div className="font-semibold">False ceiling swap</div>
      <p className="text-sm text-ink/60">On: in the meeting's Inspiration chapter, Inspirational → False ceiling shows the World of Aesthetics false ceilings, and World of Aesthetics shows the former Inspirational pictures. Off: as before. Nothing is moved; hearts stay linked.</p></div>
  </section>;
}

const ISSUER = [["legal_name", "Legal name"], ["gstin", "GSTIN"], ["address", "Registered address"], ["email", "Billing email"], ["phone", "Phone"]];

function useIstClock() {
  const fmt = () => new Intl.DateTimeFormat("en-IN", { timeZone: "Asia/Kolkata", dateStyle: "medium", timeStyle: "short", hourCycle: "h23" }).format(new Date());
  const [t, setT] = useState(fmt());
  useEffect(() => { const i = setInterval(() => setT(fmt()), 30000); return () => clearInterval(i); }, []);
  return t;
}

export default function Studio() {
  const { user, refresh } = useAuth();
  const [s, setS] = useState(null);
  const [f, setF] = useState(null);
  const [branch, setBranch] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const clock = useIstClock();
  useEffect(() => { api.get("/studio").then((r) => { setS(r.data); setF((cur) => cur || r.data); }).catch((e) => setError(errMsg(e))); }, []);
  if (user.role !== "Owner") return <><PageHead eyebrow="Owner" title="Studio profile" /><Denied message="Only the owner can edit the studio profile" testid="studio-denied" /></>;
  if (!f) return <div className="h-96 lg-skeleton rounded-3xl" />;
  const addBranch = () => { if (branch.trim()) { setF({ ...f, branches: [...f.branches, branch.trim()] }); setBranch(""); } };
  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const { data } = await api.put("/studio", { name: f.name, branches: f.branches, business_hours: f.business_hours, issuer: f.issuer });
      setS(data); setF(data); refresh(); toast.success("Studio profile saved");
    } catch (er) { setError(errMsg(er)); } finally { setBusy(false); }
  };
  return (
    <form onSubmit={save} className="max-w-4xl" data-testid="studio-form">
      <PageHead eyebrow="Owner · studio profile" title={s.name} testid="studio-title">
        <div className="text-right text-sm text-ink/60">
          <div data-testid="studio-ist-clock">Now {clock} IST</div>
          <div data-testid="studio-updated-label">{s.updated_label ? `Last saved ${s.updated_label}${s.updated_by ? ` by ${s.updated_by}` : ""}` : ""}</div>
        </div>
      </PageHead>
      <div className="space-y-10">
        <WhereBanner testid="studio-sto3-where" />
        <MeetingPrices />
        <PdfInMeeting />
        <InDesignInMeeting />
        <Link to="/studio/home-sites" className="flex min-h-[56px] items-center justify-between rounded-2xl bg-white/70 px-5 py-4 ring-1 ring-ink/10 transition-colors hover:bg-white" data-testid="studio-home-sites-link"><span><span className="block font-semibold text-ink">How Home works · rollout</span><span className="text-sm text-ink/60">Guide for Home sites and the status of every tower and model</span></span><span aria-hidden="true">→</span></Link>
        <NewDesignBook />
        <FcSwap />
        <section>
          <Label htmlFor="studio-name">Studio name</Label>
          <input id="studio-name" className={inputCls} value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} data-testid="studio-name-input" />
        </section>
        <section>
          <Label>Branches</Label>
          <div className="flex flex-wrap gap-2" data-testid="studio-branches">
            {f.branches.map((b, i) => (
              <span key={`${b}-${i}`} className="glass inline-flex min-h-[44px] items-center gap-1 rounded-2xl pl-4 pr-1 text-sm font-semibold text-forest" data-testid={`branch-chip-${i}`}>
                {b}
                <button type="button" aria-label={`Remove ${b}`} onClick={() => setF({ ...f, branches: f.branches.filter((_, k) => k !== i) })}
                  className="flex h-10 w-10 items-center justify-center rounded-xl text-ink/45 hover:bg-white" data-testid={`branch-remove-${i}`}><X className="h-4 w-4" /></button>
              </span>
            ))}
          </div>
          <div className="mt-3 flex gap-2">
            <input className={inputCls} placeholder="New branch, e.g. Gurugram showroom" value={branch} onChange={(e) => setBranch(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); addBranch(); } }} data-testid="branch-name-input" />
            <QuietButton type="button" onClick={addBranch} data-testid="branch-add-btn"><Plus className="h-4 w-4" /> Add</QuietButton>
          </div>
        </section>
        <section>
          <Label>Business hours · India Standard Time (Asia/Kolkata)</Label>
          <div className="grid gap-3 sm:grid-cols-3">
            <input type="time" className={inputCls} value={f.business_hours.open} onChange={(e) => setF({ ...f, business_hours: { ...f.business_hours, open: e.target.value } })} data-testid="hours-open-input" aria-label="Opens" />
            <input type="time" className={inputCls} value={f.business_hours.close} onChange={(e) => setF({ ...f, business_hours: { ...f.business_hours, close: e.target.value } })} data-testid="hours-close-input" aria-label="Closes" />
            <input className={inputCls} value={f.business_hours.days} onChange={(e) => setF({ ...f, business_hours: { ...f.business_hours, days: e.target.value } })} data-testid="hours-days-input" aria-label="Days" />
          </div>
          <div className="mt-2 text-sm text-ink/60" data-testid="hours-display">Open {s.business_hours.open}–{s.business_hours.close} IST · {s.business_hours.days}</div>
        </section>
        <section>
          <Label>Issuer details (quotes & receipts)</Label>
          <div className="grid gap-3 sm:grid-cols-2">
            {ISSUER.map(([k, l]) => (
              <div key={k} className={k === "address" ? "sm:col-span-2" : ""}>
                <input className={inputCls} placeholder={l} aria-label={l} value={f.issuer[k] || ""} onChange={(e) => setF({ ...f, issuer: { ...f.issuer, [k]: e.target.value } })} data-testid={`issuer-${k}-input`} />
              </div>
            ))}
          </div>
        </section>
        {error && <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-800" data-testid="studio-error">{error}</div>}
        <PrimaryButton type="submit" loading={busy} data-testid="studio-save-btn">Save studio profile</PrimaryButton>
      </div>
    </form>
  );
}
