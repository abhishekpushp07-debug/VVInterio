import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Archive, Database, RotateCcw } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { Chip, PageHead, PrimaryButton, QuietButton } from "../../components/glass";
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "../../components/ui/alert-dialog";
import { Switch } from "../../components/ui/switch";
import { useAuth } from "../../lib/auth";

const LABEL = { sites: "Societies", towers: "Towers", units: "Flats", layouts: "Flat types", packages: "InDesign looks", projects: "Families", enquiries: "Leads", visits: "Visits", offers: "Offers", testimonials: "Testimonials", referrals: "Referrals", outbox: "Outbox rows (DEMO)" };
const ARCH = ["sites", "projects", "enquiries", "visits", "offers", "testimonials", "referrals"];

export default function DemoData() {
  const { user } = useAuth();
  if (user?.role !== "Owner") return <div className="glass rounded-[26px] p-8" data-testid="demo-no-access"><h1 className="font-serif text-3xl">Demo data</h1><p className="mt-2 text-sm text-ink/70">Only the Owner can manage demo data.</p></div>;
  return <DemoDataOwner />;
}

function DemoDataOwner() {
  const [d, setD] = useState(null);
  const [ask, setAsk] = useState(false);
  const [boot, setBoot] = useState(null);
  useEffect(() => { api.get("/boot/status").then((r) => setBoot(r.data)).catch(() => {}); }, []);
  const load = useCallback(() => api.get("/demo").then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))), []);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { if (d?.job?.state !== "running") return undefined; const t = setInterval(load, 1500); return () => clearInterval(t); }, [d?.job?.state, load]);
  if (!d) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const live = d.counts.live;
  const total = ARCH.reduce((a, k) => a + live[k], 0);
  const running = d.job.state === "running";
  const loadDemo = async () => { try { await api.post("/demo/load"); toast.success("Loading demo data…"); load(); } catch (e) { toast.error(errMsg(e)); } };
  const remove = async () => { try { await api.post("/demo/remove", { confirm_count: total }); toast.success("Demo data archived"); setAsk(false); load(); } catch (e) { toast.error(errMsg(e)); } };
  const include = async (v) => { try { await api.patch("/demo/settings", { include_demo: v }); load(); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="space-y-8" data-testid="demo-data-page">
      <PageHead eyebrow="Studio setup" title="Demo data" testid="demo-title">
        <PrimaryButton onClick={loadDemo} disabled={running} data-testid="demo-load-btn"><RotateCcw className="h-4 w-4" />{running ? "Loading…" : "Load demo data"}</PrimaryButton>
        <QuietButton onClick={() => setAsk(true)} disabled={!total || running} data-testid="demo-remove-btn"><Archive className="h-4 w-4" />Remove demo data</QuietButton>
      </PageHead>
      <p className="max-w-2xl text-sm leading-relaxed text-ink/70">4 DEMO societies (2 Pune, 2 Mumbai) with towers, flats, flat types and active InDesign looks; 12 families across stages with 4 confirmed v2 Selection PDFs; 20 leads; 15 visits; 2 offers; 4 testimonials and referral links. Every record carries a DEMO chip, never sends real messages (test outbox only) and is left out of Owner reports unless “Include demo” is on. Remove archives — nothing is deleted; Load restores without duplicates.</p>
      <section className="glass flex flex-wrap items-center justify-between gap-4 rounded-[26px] p-5" data-testid="demo-state">
        <div className="flex items-center gap-3"><Database className="h-5 w-5 text-[#1C6E9E]" /><span className="text-sm">State: <b data-testid="demo-state-label">{running ? `Loading — ${d.job.step}` : total ? "Loaded" : d.state === "archived" ? "Archived" : "Not loaded"}</b></span>
          {d.job.state === "done" && d.job.seconds != null && <Chip tone="soft">last run {d.job.seconds}s</Chip>}{d.job.state === "failed" && <Chip tone="line" data-testid="demo-failed">{d.job.step}</Chip>}</div>
        <label className="flex items-center gap-3 text-sm font-semibold text-ink"><Switch checked={!!d.include_demo} onCheckedChange={include} data-testid="demo-include-switch" />Include demo in Owner reports and counts</label>
      </section>
      {boot && <section className="rounded-2xl border border-sand bg-white/70 p-4 text-sm" data-testid="boot-status">
        <b>Startup seeding:</b> <span data-testid="boot-state">{boot.state}</span>{boot.bundle && <span className="text-ink/60"> · seed bundle v{boot.bundle.version} imported {boot.bundle.imported_at?.slice(0, 10)}</span>}
        {boot.steps.filter((x) => !x.ok).map((x) => <div key={x.step} className="mt-1 text-xs text-[#8A2C44]" data-testid="boot-warning">{x.step}: {x.note}</div>)}
        {boot.steps.filter((x) => x.ok && x.note).map((x) => <div key={x.step} className="mt-1 text-xs text-ink/60">{x.step}: {x.note}</div>)}
      </section>}
      {!!d.job.errors?.length && <div className="rounded-2xl border border-blush-edge bg-blush p-4 text-xs" data-testid="demo-errors">{d.job.errors.map((e) => <div key={e}>{e}</div>)}</div>}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4" data-testid="demo-counts">
        {Object.keys(LABEL).map((k) => <div key={k} className="rounded-2xl border border-sand bg-white/70 p-4" data-testid={`demo-count-${k}`}>
          <div className="font-serif text-3xl text-forest">{(live[k] ?? 0).toLocaleString("en-IN")}</div><div className="text-xs text-ink/60">{LABEL[k]}{ARCH.includes(k) && d.counts.archived[k] ? ` · ${d.counts.archived[k]} archived` : ""}</div></div>)}
      </div>
      <AlertDialog open={ask} onOpenChange={setAsk}>
        <AlertDialogContent className="rounded-[26px] border-sand bg-paper" data-testid="demo-remove-dialog">
          <AlertDialogHeader><AlertDialogTitle className="font-serif text-2xl font-medium">Archive {total} demo records?</AlertDialogTitle>
            <AlertDialogDescription asChild><div className="text-sm text-ink/70">{ARCH.filter((k) => live[k]).map((k) => `${live[k]} ${LABEL[k].toLowerCase()}`).join(" · ")}. They leave every list and the website; nothing is deleted and “Load demo data” brings them back.</div></AlertDialogDescription></AlertDialogHeader>
          <AlertDialogFooter><AlertDialogCancel data-testid="demo-remove-cancel">Keep</AlertDialogCancel><AlertDialogAction onClick={remove} data-testid="demo-remove-confirm">Archive {total} records</AlertDialogAction></AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
