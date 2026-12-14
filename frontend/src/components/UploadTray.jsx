import { useRef, useState } from "react";
import { Camera, FolderOpen, X, RotateCw, Download } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg, media } from "../lib/api";
import { Chip, PrimaryButton, QuietButton } from "./glass";
import { Progress } from "./ui/progress";

const ROLE_WORDS = { hero: "Hero", cover: "Hero", opening: "Opening", open: "Opening", detail: "Detail", context: "Context", raw: "Raw", sample: "Sample" };
export const parseName = (name) => {
  const stem = name.replace(/\.[^.]+$/, "");
  const m = stem.match(/^([A-Za-z]+[-_]?\d+)[-_ ]?(.*)$/);
  const word = (m?.[2] || stem).toLowerCase().split(/[-_ ]/).find((w) => ROLE_WORDS[w]);
  return { code: m ? m[1].toUpperCase().replace("_", "-") : null, role: ROLE_WORDS[word] || "Detail" };
};

export default function UploadTray({ categoryId, single, title = "", onDone, testid = "upload-tray" }) {
  const [rows, setRows] = useState([]);
  const [busy, setBusy] = useState(false);
  const camRef = useRef(null);
  const fileRef = useRef(null);
  const ctrl = useRef({});
  const patch = (id, p) => setRows((rs) => rs.map((r) => (r.id === id ? { ...r, ...p } : r)));

  const send = async (row) => {
    const ac = new AbortController(); ctrl.current[row.id] = ac;
    patch(row.id, { state: "uploading", progress: 0, error: null });
    const fd = new FormData(); fd.append("file", row.file);
    try {
      const { data } = await api.post("/studio/uploads", fd, { signal: ac.signal, onUploadProgress: (e) => patch(row.id, { progress: Math.round((e.loaded / (e.total || 1)) * 100) }) });
      patch(row.id, { state: "done", progress: 100, asset: data });
    } catch (e) {
      patch(row.id, ac.signal.aborted ? { state: "cancelled" } : { state: "failed", error: errMsg(e, "Upload failed — check the connection") });
    }
  };
  const add = (files) => {
    const list = Array.from(files || []).map((f, i) => ({ id: `${Date.now()}-${i}-${f.name}`, file: f, name: f.name, ...parseName(f.name), state: "queued", progress: 0 }));
    setRows((rs) => [...rs, ...list]);
    list.forEach(send);
  };
  const groups = {};
  rows.filter((r) => !["cancelled", "failed"].includes(r.state)).forEach((r) => { const k = single ? "one" : r.code || r.id; (groups[k] = groups[k] || []).push(r); });
  const designCount = Object.keys(groups).length;
  const failed = rows.filter((r) => r.state === "failed");
  const pending = rows.some((r) => ["queued", "uploading"].includes(r.state));
  const report = () => {
    const csv = ["file name,error,remedy", ...failed.map((r) => `"${r.name}","${r.error}","Re-export the photo as JPEG/PNG under 25 MB, then use Retry this file"`)].join("\n");
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" })); a.download = "failed-uploads.csv"; a.click();
  };
  const create = async () => {
    setBusy(true);
    try {
      const made = [];
      for (const [k, rs] of Object.entries(groups)) {
        const ok = rs.filter((r) => r.state === "done").sort((a, b) => (a.role === "Hero" ? -1 : b.role === "Hero" ? 1 : 0));
        if (!ok.length) continue;
        const { data } = await api.post("/studio/designs", { category_id: categoryId, title: single ? title : "", code: single ? null : (rs[0].code || null), views: ok.map((r) => ({ asset_id: r.asset.asset_id, role: r.role })) });
        made.push(data); void k;
      }
      toast.success(`${made.length} ${made.length === 1 ? "design" : "designs"} created`);
      setRows([]); onDone?.(made);
    } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return (
    <div className="space-y-4" data-testid={testid}>
      <div className="flex flex-wrap gap-2">
        <QuietButton onClick={() => camRef.current?.click()} data-testid="take-photo-btn"><Camera className="h-4 w-4" /> Take photo</QuietButton>
        <QuietButton onClick={() => fileRef.current?.click()} data-testid="choose-files-btn"><FolderOpen className="h-4 w-4" /> Choose files</QuietButton>
        <input ref={camRef} type="file" accept="image/*" capture="environment" className="hidden" onChange={(e) => { add(e.target.files); e.target.value = ""; }} data-testid="camera-input" />
        <input ref={fileRef} type="file" accept="image/jpeg,image/png,image/webp,.jpg,.jpeg,.png,.webp" multiple className="hidden" onChange={(e) => { add(e.target.files); e.target.value = ""; }} data-testid="files-input" />
      </div>
      {rows.length > 0 && <>
        <div className="flex flex-wrap gap-2" data-testid="tray-counts">
          <Chip tone="line" data-testid="tray-file-count">{rows.filter((r) => r.state !== "cancelled").length} files</Chip>
          <Chip tone="forest" data-testid="tray-design-count">{designCount} {designCount === 1 ? "design" : "designs"}</Chip>
          {failed.length > 0 && <Chip tone="danger">{failed.length} failed</Chip>}
        </div>
        <div className="space-y-2">
          {rows.map((r) => (
            <div key={r.id} className="flex items-center gap-3 rounded-2xl border border-sand bg-white/60 p-2" data-testid={`tray-row-${r.name}`}>
              <div className="h-12 w-12 shrink-0 overflow-hidden rounded-xl bg-paper-2">{r.asset && <img src={media(r.asset.asset_id, "thumb")} alt="" className="h-full w-full object-contain" />}</div>
              <div className="min-w-0 flex-1">
                <div className="truncate text-sm font-semibold text-forest">{r.name}</div>
                <div className="text-[11px] text-ink/55">{single ? "" : `${r.code || "no code"} · `}{r.role} · {r.state}</div>
                {r.state === "uploading" && <Progress value={r.progress} className="mt-1 h-1.5" />}
                {r.asset?.duplicate && <div className="text-[12px] font-semibold text-brass" data-testid={`dup-flag-${r.name}`}>{r.asset.duplicate_message} — review before release</div>}
                {r.error && <div className="text-[12px] text-red-800" data-testid={`tray-error-${r.name}`}>{r.error}</div>}
              </div>
              {r.state === "uploading" && <button type="button" onClick={() => ctrl.current[r.id]?.abort()} aria-label={`Cancel ${r.name}`} className="flex h-11 w-11 items-center justify-center rounded-xl hover:bg-red-50" data-testid={`tray-cancel-${r.name}`}><X className="h-4 w-4" /></button>}
              {r.state === "failed" && <QuietButton onClick={() => send(r)} data-testid={`tray-retry-${r.name}`}><RotateCw className="h-4 w-4" /> Retry this file</QuietButton>}
            </div>
          ))}
        </div>
        <div className="flex flex-wrap gap-3">
          <PrimaryButton onClick={create} loading={busy} disabled={pending || !rows.some((r) => r.state === "done")} data-testid="tray-create-btn">Create {designCount} {designCount === 1 ? "design" : "designs"}</PrimaryButton>
          {failed.length > 0 && <QuietButton onClick={report} data-testid="tray-report-btn"><Download className="h-4 w-4" /> Failed-row report</QuietButton>}
        </div>
      </>}
    </div>
  );
}
