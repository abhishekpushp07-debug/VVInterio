import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Loader2, Upload as UploadIcon } from "lucide-react";
import { api, errWithRef } from "../../lib/api";
import { Toggle } from "../../components/kit";
import { PictureList, newPicture } from "./Pictures";
import { PdfCard } from "./PdfReview";
import { MyUploads } from "./MyUploads";

// HJ4: Studio → Home Jewels → Upload (Owner / Designer, only while the Owner switch "Home Jewels upload" is on).
const newBatch = () => `b-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`;

export function useHj4On() {
  const [on, setOn] = useState(null);
  useEffect(() => { api.get("/hj4/settings").then((r) => setOn(r.data.upload), () => setOn(false)); }, []);
  return [on, setOn];
}

export function Hj4Switch({ on, setOn }) {  // Owner only
  const flip = (v) => api.put("/hj4/settings", { upload: v }).then((r) => { setOn(r.data.upload); toast.success(v ? "Home Jewels upload is on" : "Home Jewels upload is off"); }, (e) => toast.error(errWithRef(e, "Couldn't change it")));
  return <div className="glass mb-4 flex items-center gap-4 rounded-2xl px-5 py-3" data-testid="hj4-switch">
    <div className="min-w-0"><b className="text-sm text-ink">Home Jewels upload</b><p className="text-xs text-ink/55">Owner and Designers add their own pictures and catalogue PDFs</p></div>
    <div className="ml-auto"><Toggle checked={!!on} onChange={flip} label="Home Jewels upload" testid="hj4-switch-toggle" /></div>
  </div>;
}

export function Upload({ cats, vocab }) {
  const input = useRef(null);
  const [batch, setBatch] = useState(newBatch);
  const [pics, setPics] = useState([]);
  const [pdfs, setPdfs] = useState([]);
  const [busy, setBusy] = useState(0);
  const [bump, setBump] = useState(0);
  const live = cats.filter((c) => !c.excluded);
  const saved = (n, b) => {
    const bid = b || batch;
    setBump((x) => x + 1);
    toast.success(`Added ${n} to Home Jewels`, { duration: 10000, action: { label: "Undo this upload", onClick: () => api.post(`/hj4/batches/${bid}/undo`).then((r) => { toast.success(r.data.message); setBump((x) => x + 1); }, (e) => toast.error(errWithRef(e, "Couldn't undo"))) } });
  };
  const pick = async (files) => {
    const list = [...files];
    setBusy((n) => n + list.length);
    for (const f of list) {
      const fd = new FormData();
      fd.append("file", f);
      try {
        if (f.type === "application/pdf" || f.name.toLowerCase().endsWith(".pdf")) {
          fd.append("batch", batch);
          const { data } = await api.post("/hj4/pdfs", fd, { timeout: 180000 });
          setPdfs((ps) => [...ps, { ...data, name: f.name }]);
        } else {
          const { data } = await api.post("/hj4/check", fd, { timeout: 120000 });
          if (!data.ok) toast.error(`${f.name}: ${data.refused}`, { duration: 8000 });
          else setPics((ps) => [...ps, newPicture(f, data)]);
        }
      } catch (e) { toast.error(errWithRef(e, `Couldn't read ${f.name}`), { duration: 8000 }); }
      setBusy((n) => n - 1);
    }
  };
  const fresh = () => { setPics([]); setPdfs([]); setBatch(newBatch()); };
  return <div className="space-y-8" data-testid="hj4-upload">
    <div onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); pick(e.dataTransfer.files); }}
      className="glass flex flex-col items-center gap-3 rounded-[26px] border-2 border-dashed border-ink/15 px-6 py-10 text-center" data-testid="hj4-drop">
      <UploadIcon className="h-7 w-7 text-ink/40" />
      <p className="font-serif text-2xl text-ink">Add your own Home Jewels</p>
      <p className="max-w-md text-sm text-ink/60">Pictures (JPEG, PNG, WebP, HEIC — at least 600 px on the short side) or a catalogue PDF. Credit is VV Interio, licence Own.</p>
      <button type="button" onClick={() => input.current?.click()} className="flex min-h-[48px] items-center gap-2 rounded-full bg-ink px-6 text-sm font-semibold text-white" data-testid="hj4-choose">
        {busy > 0 ? <Loader2 className="h-4 w-4 animate-spin" /> : <UploadIcon className="h-4 w-4" />}{busy > 0 ? `Checking ${busy}…` : "Choose pictures or a PDF"}</button>
      <input ref={input} type="file" multiple accept="image/jpeg,image/png,image/webp,image/heic,image/heif,.heic,.heif,application/pdf" className="hidden" onChange={(e) => { pick(e.target.files); e.target.value = ""; }} data-testid="hj4-file" />
      {(pics.length > 0 || pdfs.length > 0) && <button type="button" onClick={fresh} className="text-xs font-semibold text-ink/55 underline" data-testid="hj4-new-upload">Start a new upload</button>}
    </div>
    <PictureList pics={pics} setPics={setPics} cats={live} vocab={vocab} batch={batch} onSaved={(n) => saved(n)} />
    {pdfs.map((j, i) => <PdfCard key={j.job_id} job={j} i={i} cats={live} onAdded={saved} />)}
    <MyUploads cats={live} vocab={vocab} bump={bump} />
  </div>;
}
