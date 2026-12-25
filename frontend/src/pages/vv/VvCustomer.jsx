import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import { FileText, Paperclip, Plus, Trash2, Unlink } from "lucide-react";
import { ConfirmedSelections } from "../../components/cus/ConfirmedSelections";
import { FamilyNotes } from "../../components/cus/NotesGroups";
import { DocsFold, Fold, MeasureFold, MoneyFolds, QuoteFold, TimelineFold, useFamilyRecord } from "./custFamily";
import { Books, Hearts, Meetings, NextStep, PresentButtons, Viewer, Visits } from "./custMeet";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { InlineName, VvButton, VvQuiet, VvShell, cx } from "./kit";
import { Duplicate, FlatPicker, connectFlat, errFields, q as qs, useAsk } from "./custParts";

// VVC1 REQ-2078..2085: a customer's profile inside the VV shell — stage, members + primary, notes / contact log, flats, attachments.
const when = (at) => new Date(at).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
const card = "glass rounded-[22px] p-5 md:p-6";
const field = "glass min-h-[44px] w-full rounded-2xl px-4 text-base";

function Stage({ c, set }) {
  return <section className={card} data-testid="vv-cust-stage">
    <h2 className="mb-3 text-base font-semibold md:text-lg">Stage</h2>
    <div className="flex flex-wrap gap-2">{c.stages.map((s) => <button key={s} disabled={!c.can_edit} onClick={() => set(s)} className="vv-chip min-h-[44px] rounded-full px-4 text-sm font-semibold disabled:cursor-default" data-on={c.stage === s} data-testid={`vv-cust-stage-${s.toLowerCase().replace(/ /g, "-")}`}>{s}</button>)}</div>
    <ul className="mt-3 space-y-1 text-xs text-ink/55" data-testid="vv-cust-stage-log">{[...c.stage_log].reverse().slice(0, 4).map((l, i) => <li key={i}>{l.from ? `${l.from} → ${l.stage}` : l.stage} · {l.by} · {when(l.at)}</li>)}</ul>
  </section>;
}

function Members({ c, save }) {
  const [rows, setRows] = useState(c.members);
  const [dirty, setDirty] = useState(false);
  useEffect(() => { setRows(c.members); setDirty(false); }, [c.members]);
  const set = (i, k, v) => { setDirty(true); setRows((r) => r.map((m, j) => (j === i ? { ...m, [k]: v } : k === "primary" && v ? { ...m, primary: false } : m))); };
  return <section className={card} data-testid="vv-cust-members">
    <div className="mb-3 flex items-baseline justify-between gap-2"><h2 className="text-base font-semibold md:text-lg">Members</h2><span className="text-xs text-ink/55" data-testid="vv-cust-primary">Primary: {c.primary.name} · {c.primary.phone || c.phone}</span></div>
    <div className="space-y-2">{rows.map((m, i) => <div key={i} className="grid gap-2 rounded-2xl border border-forest/10 p-3 sm:grid-cols-2" data-testid={`vv-cust-member-${i}`}>
      {["name", "relation", "phone", "email"].map((k) => <input key={k} value={m[k] || ""} aria-label={k} disabled={!c.can_edit} onChange={(e) => set(i, k, e.target.value)} placeholder={k[0].toUpperCase() + k.slice(1)} className={field} data-testid={`vv-cust-member-${k}-${i}`} />)}
      <label className="flex min-h-[44px] items-center gap-2 text-sm"><input type="radio" disabled={!c.can_edit} checked={!!m.primary} onChange={() => set(i, "primary", true)} className="h-5 w-5" data-testid={`vv-cust-member-primary-${i}`} />Primary</label>
    </div>)}</div>
    {c.can_edit && <div className="mt-3 flex flex-wrap gap-2">
      <VvQuiet onClick={() => { setDirty(true); setRows([...rows, { name: "", relation: "", phone: "", email: "", primary: false }]); }} className="min-h-[44px]" data-testid="vv-cust-member-add"><Plus className="h-4 w-4" />Add member</VvQuiet>
      {dirty && <VvButton onClick={() => save({ members: rows.filter((m) => m.name.trim()).map((m) => ({ ...m, primary: !!m.primary })) })} data-testid="vv-cust-members-save">Save members</VvButton>}
    </div>}
  </section>;
}

function Log({ c, reload }) {
  const [kind, setKind] = useState("note");
  const [text, setText] = useState("");
  const add = async (e) => { e.preventDefault(); try { await api.post(`/vv/customers/${c.id}/log`, { kind, text }); setText(""); toast.success("Saved"); reload(); } catch (er) { toast.error(errMsg(er)); } };
  return <section className={card} data-testid="vv-cust-log">
    <h2 className="mb-3 text-base font-semibold md:text-lg">Notes &amp; contact log</h2>
    {c.can_edit && <form onSubmit={add} className="mb-4 grid gap-2">
      <div className="flex flex-wrap gap-2">{Object.entries(c.log_kinds).map(([k, v]) => <button type="button" key={k} onClick={() => setKind(k)} className="vv-chip min-h-[44px] rounded-full px-4 text-sm font-semibold" data-on={kind === k} data-testid={`vv-cust-log-kind-${k}`}>{v}</button>)}</div>
      <textarea value={text} onChange={(e) => setText(e.target.value)} rows={2} maxLength={2000} placeholder="What happened?" className="glass w-full rounded-2xl px-4 py-3 text-base" data-testid="vv-cust-log-text" />
      <VvButton type="submit" disabled={!text.trim()} className="justify-self-start" data-testid="vv-cust-log-save">Add</VvButton>
    </form>}
    <ul className="space-y-2" data-testid="vv-cust-log-list">{c.log.map((l) => <li key={l.id} className="rounded-2xl border border-forest/10 bg-white/60 px-4 py-3 text-sm" data-testid={`vv-cust-log-${l.id}`}>
      <div className="mb-1 text-xs font-semibold text-ink/55">{c.log_kinds[l.kind]} · {l.by} · {when(l.at)}</div>{l.text}</li>)}
      {!c.log.length && <li className="text-sm text-ink/50">Nothing yet.</li>}</ul>
  </section>;
}

function Flats({ c, reload, pid }) {
  const [pick, setPick] = useState(false);
  const [ask, askNode] = useAsk();
  const unlink = async (f) => {
    try {
      await api.post(`/vv/customers/${c.id}/flats/${f.unit_id}/unlink`); reload();
      toast.success(`Unlinked ${f.name}`, { duration: 10000, action: { label: "Undo", onClick: () => connectFlat(c.id, f, { onDone: reload, ask }) } });
    } catch (e) { toast.error(errMsg(e)); }
  };
  return <section className={card} data-testid="vv-cust-flats">
    <div className="mb-3 flex items-center justify-between gap-2"><h2 className="text-base font-semibold md:text-lg">Flats</h2>
      {c.can_edit && <VvQuiet onClick={() => setPick(true)} className="min-h-[44px]" data-testid="vv-cust-connect-flat"><Plus className="h-4 w-4" />Connect flat</VvQuiet>}</div>
    <ul className="flex flex-wrap gap-2">{c.flats.map((f) => <li key={f.unit_id} className="flex items-center gap-1 rounded-full border border-forest/15 bg-white/70 pl-4 text-sm font-semibold" data-testid={`vv-cust-flat-${f.unit_id}`}>{f.name}
      {c.can_edit && <button onClick={() => unlink(f)} className="grid h-11 w-11 place-items-center rounded-full hover:bg-ink/5" aria-label={`Unlink ${f.name}`} data-testid={`vv-cust-unlink-${f.unit_id}`}><Unlink className="h-4 w-4" /></button>}</li>)}
      {!c.flats.length && <li className="text-sm text-ink/50">No flat yet.</li>}</ul>
    <FlatPicker pid={pid} open={pick} onClose={() => setPick(false)} onPick={(u) => { setPick(false); connectFlat(c.id, u, { onDone: reload, ask }); }} />
    {askNode}
  </section>;
}

function Files({ c, reload, view }) {
  const [busy, setBusy] = useState(false);
  const up = async (e) => {
    const f = e.target.files?.[0]; e.target.value = "";
    if (!f) return;
    setBusy(true);
    const fd = new FormData(); fd.append("file", f);
    try { await api.post(`/vv/customers/${c.id}/files`, fd); toast.success(`${f.name} attached`); reload(); } catch (er) { toast.error(errMsg(er)); } finally { setBusy(false); }
  };
  const open = (x) => view({ src: `/vv/customers/${c.id}/files/${x.id}`, name: x.name, mime: x.mime });  // VVC2: in-app viewer, no new tab
  const del = async (x) => { try { await api.delete(`/vv/customers/${c.id}/files/${x.id}`); reload(); toast.success("Removed"); } catch (e) { toast.error(errMsg(e)); } };
  return <section className={card} data-testid="vv-cust-files">
    <div className="mb-3 flex items-center justify-between gap-2"><h2 className="text-base font-semibold md:text-lg">Attachments</h2>
      {c.can_edit && <label className={cx("vv-quiet inline-flex min-h-[44px] shrink-0 cursor-pointer items-center gap-2 whitespace-nowrap rounded-full px-4 text-sm font-semibold", busy && "opacity-60")} data-testid="vv-cust-file-add"><Paperclip className="h-4 w-4" />{busy ? "Uploading…" : "Attach"}
        <input type="file" accept="application/pdf,image/jpeg,image/png,image/webp,image/heic" className="hidden" onChange={up} data-testid="vv-cust-file-input" /></label>}</div>
    <ul className="space-y-1.5">{c.files.map((x) => <li key={x.id} className="flex items-center justify-between gap-2 rounded-2xl border border-forest/10 bg-white/60 pl-4 text-sm" data-testid={`vv-cust-file-${x.id}`}>
      <button onClick={() => open(x)} className="flex min-h-[44px] min-w-0 flex-1 items-center gap-2 text-left font-semibold" data-testid={`vv-cust-file-open-${x.id}`}><FileText className="h-4 w-4 shrink-0" /><span className="truncate">{x.name}</span><span className="shrink-0 text-xs font-normal text-ink/50">{Math.max(1, Math.round(x.size / 1024))} KB · {x.by}</span></button>
      {c.can_edit && <button onClick={() => del(x)} className="grid h-11 w-11 place-items-center rounded-full hover:bg-ink/5" aria-label="Remove attachment" data-testid={`vv-cust-file-del-${x.id}`}><Trash2 className="h-4 w-4" /></button>}</li>)}
      {!c.files.length && <li className="text-sm text-ink/50">No attachments.</li>}</ul>
  </section>;
}

export default function VvCustomer() {
  const { fid } = useParams();
  const pid0 = useSearchParams()[0].get("project");
  const nav = useNavigate();
  const [c, setC] = useState(null);
  const [err, setErr] = useState("");
  const [dup, setDup] = useState(null);
  const [mobile, setMobile] = useState("");
  const [file, setFile] = useState(null);
  const fam = useFamilyRecord(fid);  // VVC3: the same family record, for the Families profile's sections
  const [mk, setMk] = useState(0);
  const [docsKey, setDocsKey] = useState(0);
  const load = useCallback(() => api.get(`/vv/customers/${fid}`).then((r) => { setC(r.data); setMobile(r.data.phone); }).catch((e) => setErr(errMsg(e))), [fid]);
  useEffect(() => { load(); }, [load]);
  if (err) return <p className="glass rounded-[22px] p-6 text-ink/70" data-testid="vv-no-access">{err}</p>;
  if (!c) return null;
  const back = `/vv/customers${qs(pid0)}`;  // Families of Veena Vatika is reachable for every role that can open a profile
  const save = async (body) => { setDup(null); try { const r = await api.patch(`/vv/customers/${fid}`, body); setC(r.data); toast.success("Saved"); return true; } catch (e) { if (e?.response?.data?.error?.code === "duplicate_phone") setDup(errFields(e)); else toast.error(errMsg(e)); return false; } };
  const stage = async (s) => { try { const r = await api.post(`/vv/customers/${fid}/stage`, { stage: s }); setC(r.data); toast.success(`Stage → ${s}`); } catch (e) { toast.error(errMsg(e)); } };
  const del = async () => {
    try {
      await api.post(`/vv/customers/${fid}/delete`);
      toast.success(`${c.name} deleted`, { duration: 10000, action: { label: "Undo", onClick: () => api.post(`/vv/customers/${fid}/restore`).then(() => { toast.success("Restored"); nav(`/vv/customers/${fid}${qs(pid0)}`); }).catch((e) => toast.error(errMsg(e))) } });
      nav(back);
    } catch (e) { toast.error(errMsg(e)); }
  };
  const archive = async () => { try { await api.post(`/vv/customers/${fid}/archive`, { archived: !c.archived }); toast.success(c.archived ? "Back in Families of Veena Vatika" : "Archived"); load(); } catch (e) { toast.error(errMsg(e)); } };
  return <VvShell title={<InlineName value={c.family_name} canEdit={c.can_edit} onSave={(name) => save({ name })} testid="vv-cust-name" />} sub={`${c.ref} · ${c.project?.name}${c.archived ? " · Archived" : ""}`} back={back} viewOnly={!c.can_edit} testid="vv-customer"
    right={<div className="flex flex-wrap gap-2">
      {c.can_present && <PresentButtons c={c} />}
      {c.can_move && <button onClick={archive} className="min-h-[44px] rounded-full bg-white/15 px-4 text-sm font-semibold text-white hover:bg-white/25" data-testid="vv-cust-archive">{c.archived ? "Unarchive" : "Archive"}</button>}
      {c.can_move && <button onClick={del} className="min-h-[44px] rounded-full bg-white/15 px-4 text-sm font-semibold text-white hover:bg-white/25" data-testid="vv-cust-delete">Delete</button>}
    </div>}>
    <div className="space-y-12">{/* VVC3: the spec's order; the Families profile's sections on the same record */}
      <Fold id="overview" n={1} title="Overview">
        <div className="grid items-start gap-5 lg:grid-cols-2">
          <div className="min-w-0 space-y-5">
            <section className={card} data-testid="vv-cust-phone">
              <h2 className="mb-2 text-base font-semibold md:text-lg">Primary phone</h2>
              <div className="flex flex-wrap gap-2"><input value={mobile} disabled={!c.can_edit} onChange={(e) => setMobile(e.target.value)} inputMode="tel" className={cx(field, "max-w-xs")} data-testid="vv-cust-mobile" />
                {c.can_edit && mobile !== c.phone && <VvButton onClick={() => save({ mobile })} data-testid="vv-cust-mobile-save">Save phone</VvButton>}</div>
              <div className="mt-2"><Duplicate dup={dup} /></div>
            </section>
            <Stage c={c} set={stage} />
            <NextStep key={c.next?.at || "none"} c={c} reload={load} />
            <FamilyNotes fid={c.id} className={card} />
          </div>
          <div className="min-w-0"><Members c={c} save={save} /></div>
        </div>
      </Fold>
      <Fold id="home" n={2} title="Home & rooms"><Flats c={c} reload={() => { load(); fam.reload(); }} pid={c.project.id} /></Fold>
      <Fold id="selections" n={3} title="Confirmed selections">
        <div className="grid items-start gap-5 lg:grid-cols-2"><div className="min-w-0 space-y-5"><ConfirmedSelections fid={c.id} className={card} /><Books c={c} open={setFile} sharesOnly /></div>
          <div className="min-w-0 space-y-5"><Meetings c={c} /><Hearts c={c} /></div></div>
      </Fold>
      {fam.f && <>
        <MeasureFold n={4} fam={fam} />
        <QuoteFold n={5} fam={fam} onChange={() => { fam.load(); setMk((k) => k + 1); }} />
        {fam.money && <MoneyFolds key={mk} n={6} fam={fam} onDocs={() => setDocsKey((k) => k + 1)} />}
        <DocsFold n={8} fam={fam} docsKey={docsKey}><Files c={c} reload={load} view={setFile} /></DocsFold>
      </>}
      <Fold id="visits" n={9} title="Visits & log" long><div className="grid items-start gap-5 lg:grid-cols-2"><div className="min-w-0"><Visits c={c} reload={load} /></div><div className="min-w-0"><Log c={c} reload={load} /></div></div></Fold>
      {fam.f && <TimelineFold n={10} fam={fam} />}
    </div>
    <Viewer file={file} onClose={() => setFile(null)} />
  </VvShell>;
}
