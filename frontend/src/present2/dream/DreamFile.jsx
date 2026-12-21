import { useEffect, useState } from "react";
import { FileText, X } from "lucide-react";
import { api } from "../../lib/api";

// DRM1 — one dropped file before saving: kind (Product / Vibe / PDF), caption (required, ≤120), tags, room, category (product) or style (vibe).
const KIND = [["product", "Product picture"], ["vibe", "Vibe / mood picture"], ["pdf", "PDF"]];
const chip = (on) => `min-h-[36px] rounded-full px-3.5 text-sm transition-colors ${on ? "bg-ink text-white" : "bg-white text-ink ring-1 ring-ink/15 hover:bg-paper-2"}`;

function Chips({ list, value, onPick, testid }) {
  return <div className="flex flex-wrap gap-1.5" data-testid={testid}>{list.map(([k, label]) => <button key={k} type="button" onClick={() => onPick(k)} className={chip(value === k)}
    aria-pressed={value === k} data-testid={`${testid}-${k}`}>{label}</button>)}</div>;
}

function Tags({ tags, setTags, suggest, testid }) {
  const [t, setT] = useState("");
  const add = (x) => { const v = x.trim().replace(/,$/, ""); if (v && !tags.includes(v) && tags.length < 12) setTags([...tags, v]); setT(""); };
  return <div className="flex flex-wrap items-center gap-1.5" data-testid={testid}>
    {tags.map((x) => <span key={x} className="inline-flex items-center gap-1 rounded-full bg-paper-2 py-1 pl-3 pr-1 text-xs text-ink">{x}
      <button type="button" onClick={() => setTags(tags.filter((y) => y !== x))} aria-label={`Remove tag ${x}`} className="rounded-full p-0.5 hover:bg-ink/10"><X className="h-3 w-3" /></button></span>)}
    <input value={t} onChange={(e) => (e.target.value.endsWith(",") ? add(e.target.value) : setT(e.target.value))} onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); add(t); } }}
      placeholder="Add a tag" className="min-h-[32px] w-28 rounded-full bg-white px-3 text-xs text-ink ring-1 ring-ink/10 focus:outline-none focus:ring-[#5AB4E5]" data-testid={`${testid}-input`} />
    {suggest.filter((s) => s && !tags.includes(s)).slice(0, 3).map((s) => <button key={s} type="button" onClick={() => add(s)} className="rounded-full px-2.5 py-1 text-xs text-ink/65 ring-1 ring-dashed ring-ink/20 hover:text-ink"
      data-testid={`${testid}-suggest-${s.toLowerCase().replace(/\W+/g, "-")}`}>+ {s}</button>)}
  </div>;
}

export function DreamFile({ f, panel, i, onSave, onDrop }) {
  const pdf = f.file.type === "application/pdf" || /\.pdf$/i.test(f.file.name);
  const [kind, setKind] = useState(pdf ? "pdf" : "product");
  const [caption, setCaption] = useState("");
  const [tags, setTags] = useState([]);
  const [room, setRoom] = useState(panel.rooms[0]?.id);
  const [cat, setCat] = useState(null);
  const [manual, setManual] = useState(false);
  const [other, setOther] = useState(false);
  const [style, setStyle] = useState("");
  const err = f.err;
  const url = !pdf ? f.url : null;
  const lab = Object.fromEntries(panel.categories.map((c) => [c.key, c.label]));
  const rm = panel.rooms.find((r) => r.id === room) || panel.rooms[0];
  useEffect(() => {  // free preselection from the file name (+ caption once typed), until staff pick one themselves
    if (manual || kind !== "product") return;
    const t = setTimeout(() => api.get("/drm1/guess/category", { params: { name: f.file.name, caption } }).then((r) => {
      const g = r.data.category; if (!g) return;
      setCat(g);
      if (!caption) { const fit = panel.rooms.find((x) => x.name !== "Whole home" && x.chips.includes(g)); if (fit) setRoom(fit.id); }
    }).catch(() => {}), caption ? 350 : 0);
    return () => clearTimeout(t);
  }, [caption, kind, manual, f.file.name, panel.rooms]);  // eslint-disable-line react-hooks/exhaustive-deps -- room follows the first guess only
  const roomChips = (rm?.chips || []).slice(0, rm?.name === "Whole home" ? 10 : 14);
  const catList = [...new Set([...(cat && !roomChips.includes(cat) ? [cat] : []), ...roomChips])].map((k) => [k, lab[k]]);
  const ready = caption.trim() && room && (kind !== "product" || cat);
  const save = () => {  // the tile shows at once (local preview + "Saving…"); the panel sends the file
    const fd = new FormData();
    Object.entries({ kind, caption: caption.trim(), tags: tags.join(","), room_id: room, category: kind === "product" ? cat : "", style_id: kind === "vibe" ? style : "" }).forEach(([k, v]) => fd.append(k, v || ""));
    fd.append("file", f.file);
    onSave(fd, { kind, caption: caption.trim(), tags, room_id: room, room: rm?.name, category_label: kind === "product" ? lab[cat] : null });
  };
  const id = `drm1-file-${i}`;
  return <li className="grid gap-5 rounded-[24px] bg-white/85 p-4 ring-1 ring-ink/10 sm:grid-cols-[140px_1fr] sm:p-5" data-testid={id}>
    <div className="relative aspect-square w-full max-w-[160px] overflow-hidden rounded-2xl bg-paper-2 sm:max-w-none">
      {url ? <img src={url} alt="" className="h-full w-full object-cover" /> : <div className="grid h-full place-items-center text-ink/55"><FileText className="h-10 w-10" strokeWidth={1.25} /></div>}
    </div>
    <div className="min-w-0 space-y-3.5">
      <div className="flex items-start justify-between gap-3"><p className="min-w-0 truncate text-sm font-semibold text-ink" title={f.file.name} data-testid={`${id}-name`}>{f.file.name}</p>
        <button type="button" onClick={onDrop} aria-label="Leave this file out" className="rounded-full p-1.5 text-ink/50 hover:bg-paper-2 hover:text-ink" data-testid={`${id}-drop`}><X className="h-4 w-4" /></button></div>
      {!pdf && <Chips list={KIND.slice(0, 2)} value={kind} onPick={setKind} testid={`${id}-kind`} />}
      <label className="block"><span className="sr-only">Caption</span>
        <input value={caption} maxLength={120} onChange={(e) => setCaption(e.target.value)} placeholder={pdf ? "Caption — what is this PDF?" : "Caption — what the family said about it"}
          className="min-h-[44px] w-full rounded-xl bg-paper px-3.5 text-[15px] text-ink ring-1 ring-ink/10 placeholder:text-ink/45 focus:outline-none focus:ring-2 focus:ring-[#5AB4E5]/50" data-testid={`${id}-caption`} />
        <span className="mt-1 block text-right text-[11px] text-ink/55">{caption.length}/120</span></label>
      <div><p className="mb-1.5 text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/55">Room</p>
        <Chips list={panel.rooms.map((r) => [r.id, r.name])} value={room} onPick={setRoom} testid={`${id}-room`} /></div>
      {kind === "product" && <div><p className="mb-1.5 text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/55">Category</p>
        <div className="flex flex-wrap items-center gap-1.5"><Chips list={catList} value={cat} onPick={(k) => { setCat(k); setManual(true); }} testid={`${id}-cat`} />
          {other ? <select value={cat || ""} onChange={(e) => { setCat(e.target.value); setManual(true); }} className="min-h-[36px] rounded-full bg-white px-3 text-sm ring-1 ring-ink/15" data-testid={`${id}-cat-other-select`}>
            <option value="">Choose…</option>{panel.categories.map((c) => <option key={c.key} value={c.key}>{c.label} · {c.group}</option>)}</select>
            : <button type="button" onClick={() => setOther(true)} className={chip(false)} data-testid={`${id}-cat-other`}>Other…</button>}</div></div>}
      {kind === "vibe" && <div><p className="mb-1.5 text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/55">Style (optional — brings that look's products)</p>
        <select value={style} onChange={(e) => setStyle(e.target.value)} className="min-h-[40px] rounded-full bg-white px-3 text-sm ring-1 ring-ink/15" data-testid={`${id}-style`}>
          <option value="">No style — just the picture</option>{panel.styles.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select></div>}
      <div><p className="mb-1.5 text-[11px] font-semibold uppercase tracking-[0.18em] text-ink/55">Tags</p>
        <Tags tags={tags} setTags={setTags} suggest={[rm?.name !== "Whole home" && rm?.name, kind === "product" && lab[cat]]} testid={`${id}-tags`} /></div>
      {err && <p className="text-sm text-[#A2384B]" role="alert" data-testid={`${id}-error`}>{err}</p>}
      <button type="button" disabled={!ready} onClick={save} className="inline-flex min-h-[44px] items-center gap-2 rounded-full bg-ink px-6 text-sm font-semibold text-white transition-opacity disabled:opacity-35" data-testid={`${id}-save`}>
        {kind === "pdf" ? "Save and read PDF" : "Save"}</button>
    </div>
  </li>;
}
