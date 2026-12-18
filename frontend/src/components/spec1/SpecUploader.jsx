import { useRef, useState } from "react";
import { ImagePlus, Upload, X } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { PrimaryButton, QuietButton } from "../glass";
import { TagSelects, firstRoom } from "./TagSelects";

const MB = 1024 * 1024;
let seq = 0;

function Row({ r, tags, onChange, onDrop, testid }) {
  const done = r.status === "done", bad = r.status === "refused";
  return <li className={`flex flex-wrap items-center gap-3 rounded-2xl bg-white/60 p-2 ${done ? "opacity-60" : ""}`} data-testid={testid}>
    <input type="checkbox" className="h-5 w-5" checked={r.sel} disabled={done || bad} onChange={(e) => onChange({ sel: e.target.checked })} data-testid={`${testid}-select`} aria-label={`Select ${r.name}`} />
    <div className="h-14 w-14 shrink-0 overflow-hidden rounded-xl bg-paper-2">{r.url && <img src={r.url} alt="" className="h-full w-full object-cover" />}</div>
    <div className="min-w-[140px] flex-1">
      <div className="truncate text-sm font-semibold text-ink">{r.name}</div>
      {bad ? <div className="text-xs text-red-700" data-testid={`${testid}-reason`}>{r.reason}</div>
        : <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-ink/10"><div className="h-full bg-brass transition-[width] duration-200" style={{ width: `${r.pct}%` }} data-testid={`${testid}-progress`} /></div>}
    </div>
    {r.pdf && !done && !bad && <span className="text-xs text-ink/60" data-testid={`${testid}-pdf`}>PDF — processed in the background; you pick its pictures after</span>}
    {!r.pdf && !done && !bad && <TagSelects tags={tags} value={r} onChange={onChange} testid={`${testid}-tags`} small />}
    {!r.pdf && !done && !bad && <input value={r.caption} onChange={(e) => onChange({ caption: e.target.value })} placeholder="Caption (optional)" maxLength={200} className="glass h-10 w-40 rounded-xl px-2 text-sm" data-testid={`${testid}-caption`} />}
    {done ? <span className="text-xs font-semibold text-forest" data-testid={`${testid}-done`}>{r.pdf ? "Uploaded — processing" : "Uploaded"}</span>
      : <button type="button" onClick={onDrop} className="rounded-full p-2 text-ink/50 hover:bg-white" aria-label={`Remove ${r.name}`} data-testid={`${testid}-remove`}><X className="h-4 w-4" /></button>}
  </li>;
}

// SPEC1: pick or drop many photos, set category / room / level for the selection, upload with a progress bar each
export function SpecUploader({ kind, id, tags, heic, onDone, testid }) {
  const [rows, setRows] = useState([]);
  const [bulk, setBulk] = useState({ category_id: "", room_id: "", level: "any" });
  const [busy, setBusy] = useState(false);
  const [over, setOver] = useState(false);
  const pick = useRef(null);
  const patch = (key, p) => setRows((rs) => rs.map((r) => (r.key === key ? { ...r, ...p } : r)));
  const add = (files) => setRows((rs) => [...rs, ...[...files].map((f) => {
    if (/\.pdf$/i.test(f.name) || f.type === "application/pdf") {
      const big = f.size > 200 * MB;
      return { key: `p${++seq}`, file: f, name: f.name, pdf: true, url: null, sel: false, pct: 0, status: big ? "refused" : "ready", reason: big ? `${f.name} is larger than 200 MB — split it and upload the parts` : "" };
    }
    const isHeic = /\.(heic|heif)$/i.test(f.name) || /hei[cf]/.test(f.type);
    const why = f.size > 25 * MB ? `${f.name} is larger than 25 MB` : isHeic && !heic ? `${f.name} is a HEIC photo, which this studio can't convert yet — save it as JPG and upload again`
      : !isHeic && !/^image\//.test(f.type) ? `${f.name} is not a photo — use JPG, PNG or WebP` : "";
    const big = !!why;
    return { key: `p${++seq}`, file: f, name: f.name, url: /^image\/(jpeg|png|webp)/.test(f.type) ? URL.createObjectURL(f) : null, sel: !big, pct: 0, caption: "",
      ...bulk, status: big ? "refused" : "ready", reason: why };
  })]);
  const setSel = (p) => { setBulk((b) => ({ ...b, ...p })); setRows((rs) => rs.map((r) => (r.sel && !r.pdf && r.status === "ready" ? { ...r, ...p } : r))); };
  const ready = rows.filter((r) => r.status === "ready");
  const nPdf = ready.filter((r) => r.pdf).length, nPic = ready.length - nPdf;
  const label = [nPic || !nPdf ? `${nPic} photo${nPic === 1 ? "" : "s"}` : "", nPdf ? `${nPdf} PDF${nPdf === 1 ? "" : "s"}` : ""].filter(Boolean).join(" + ");
  const one = async (r) => {
    if (r.pdf) return onePdf(r);
    const fd = new FormData();
    fd.append("files", r.file); fd.append("category_id", r.category_id); fd.append("room_id", r.room_id || firstRoom(tags, r.category_id)); fd.append("level", r.level || "any"); fd.append("caption", r.caption || "");
    patch(r.key, { status: "up" });
    try {
      const res = await api.post(`/spec/${kind}/${id}/photos`, fd, { onUploadProgress: (e) => patch(r.key, { pct: Math.round((100 * e.loaded) / (e.total || 1)) }) });
      const no = res.data.refused[0];
      patch(r.key, no ? { status: "refused", reason: no.reason, sel: false } : { status: "done", pct: 100, sel: false });
      return !no;
    } catch (e) { patch(r.key, { status: "refused", reason: `${r.name}: ${errMsg(e)}`, sel: false }); return false; }
  };
  const onePdf = async (r) => {
    const fd = new FormData();
    fd.append("file", r.file);
    patch(r.key, { status: "up" });
    try { await api.post(`/spec-pdf/${kind}/${id}`, fd, { onUploadProgress: (e) => patch(r.key, { pct: Math.round((100 * e.loaded) / (e.total || 1)) }) }); patch(r.key, { status: "done", pct: 100 }); onDone(); return true; }
    catch (e) { patch(r.key, { status: "refused", reason: errMsg(e) }); return false; }
  };
  const go = async () => {
    if (ready.some((r) => !r.pdf && !r.category_id)) return toast.error("Choose a category for every photo");
    setBusy(true);
    const queue = [...ready], ok = [];
    await Promise.all([0, 1, 2].map(async () => { while (queue.length) ok.push(await one(queue.shift())); }));
    setBusy(false);
    const n = ok.filter(Boolean).length;
    if (n) toast.success(`${n} file${n === 1 ? "" : "s"} uploaded`);
    onDone();
    setTimeout(() => setRows((rs) => rs.filter((r) => r.status !== "done")), 1500);
  };
  return <div className="space-y-3" data-testid={testid}>
    <div onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)} onDrop={(e) => { e.preventDefault(); setOver(false); add(e.dataTransfer.files); }}
      className={`flex flex-wrap items-center gap-3 rounded-2xl border-2 border-dashed p-4 transition-colors duration-200 ${over ? "border-brass bg-brass/10" : "border-ink/15"}`} data-testid={`${testid}-drop`}>
      <ImagePlus className="h-6 w-6 text-brass" />
      <span className="flex-1 text-sm text-ink/70">Drop photos or catalogue PDFs here, or pick several at once. JPG, PNG or WebP up to 25 MB; PDFs up to 200 MB and 300 pages.</span>
      <QuietButton type="button" onClick={() => pick.current?.click()} data-testid={`${testid}-pick`}><Upload className="h-4 w-4" />Choose photos or PDFs</QuietButton>
      <input ref={pick} type="file" multiple accept="image/*,.heic,.heif,application/pdf,.pdf" className="hidden" onChange={(e) => { add(e.target.files); e.target.value = ""; }} data-testid={`${testid}-input`} />
    </div>
    {rows.length > 0 && <>
      <div className="flex flex-wrap items-center gap-2 rounded-2xl bg-white/50 p-3" data-testid={`${testid}-bulk`}>
        <span className="text-sm font-semibold text-ink/70">For the {ready.filter((r) => r.sel).length} selected:</span>
        <TagSelects tags={tags} value={bulk} onChange={setSel} testid={`${testid}-bulk`} />
        <button type="button" className="text-xs underline text-ink/60" onClick={() => setRows((rs) => rs.map((r) => ({ ...r, sel: r.status === "ready" })))} data-testid={`${testid}-select-all`}>Select all</button>
      </div>
      <ul className="space-y-2">{rows.map((r, i) => <Row key={r.key} r={r} tags={tags} testid={`${testid}-row-${i}`} onChange={(p) => patch(r.key, p)} onDrop={() => setRows((rs) => rs.filter((x) => x.key !== r.key))} />)}</ul>
      <PrimaryButton onClick={go} loading={busy} disabled={!ready.length} data-testid={`${testid}-upload`}>Upload {label}</PrimaryButton>
    </>}
  </div>;
}
