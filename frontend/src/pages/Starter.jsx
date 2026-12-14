import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { ExternalLink, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../lib/api";
import { Chip, Empty, GlassSearch, PageHead, Photo, PrimaryButton, Segmented } from "../components/glass";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../components/ui/select";
import { Dialog, DialogContent, DialogTitle } from "../components/ui/dialog";
import { Textarea } from "../components/ui/textarea";

const TABS = [
  { value: "rooms", label: "Room references" }, { value: "swatches", label: "Swatches" },
  { value: "models", label: "3D models" }, { value: "ideas", label: "My ideas" },
];

const RefCard = ({ r, onOpen }) => (
  <button type="button" onClick={() => onOpen(r.code)} data-testid={`ref-card-${r.code}`} className="group block text-left">
    <div className="overflow-hidden rounded-[20px] border border-sand bg-white transition-[box-shadow,transform] duration-300 group-hover:-translate-y-0.5 group-hover:shadow-[0_16px_36px_rgba(31,42,55,0.12)]">
      <Photo id={r.asset_id} ratio="aspect-[3/2]" alt={r.name} />
    </div>
    <div className="px-1 pt-3">
      <div className="font-mono text-[11px] tracking-tight text-brass">{r.code} · {r.area} · {r.suggested_theme === "Royal" ? "Luxe" : r.suggested_theme}</div>
      <div className="mt-1 font-serif text-xl leading-snug text-forest" data-testid={`ref-name-${r.code}`}>{r.name}</div>
      <div className="mt-2 flex flex-wrap gap-1.5">
        {r.labels.map((l) => <Chip key={l} tone={l === "Inspiration" ? "forest" : "brass"}>{l}</Chip>)}
        {r.ceiling_detail && <Chip tone="line">Ceiling detail</Chip>}
      </div>
      <div className="mt-2 text-[11px] font-medium text-ink/50" data-testid={`ref-chip-${r.code}`}>{r.chip}</div>
    </div>
  </button>
);

const SwatchCard = ({ s }) => (
  <div data-testid={`swatch-card-${s.code}`}>
    <div className="overflow-hidden rounded-[20px] border border-sand"><Photo id={s.asset_id} ratio="aspect-square" alt={s.name} view={{ caption: `${s.name} · swatch`, credit: [s.licence, s.credit].filter(Boolean).join(" · "), testid: `swatch-open-${s.code}` }} /></div>
    <div className="px-1 pt-3">
      <div className="font-mono text-[11px] text-brass">{s.code}</div>
      <div className="font-serif text-xl leading-snug text-forest" data-testid={`swatch-name-${s.code}`}>{s.name} <span className="text-ink/45">/ {s.area}</span></div>
      <p className="mt-1.5 text-[12px] leading-relaxed text-ink/60" data-testid={`swatch-caption-${s.code}`}>{s.caption}</p>
      <div className="mt-1 text-[11px] text-ink/45">{s.chip} · {s.credit}</div>
    </div>
  </div>
);

function RefDialog({ code, onClose, onSaved }) {
  const [r, setR] = useState(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { setNote(""); setR(null); if (code) api.get(`/free/refs/${code}`).then((x) => setR(x.data)).catch(() => {}); }, [code]);
  const save = async () => {
    setBusy(true);
    try {
      await api.post("/ideas", { code, note });
      toast.success(`Idea saved on ${code}`);
      setNote("");
      onSaved();
    } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };
  return (
    <Dialog open={!!code} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[94vh] max-w-[min(96vw,1100px)] overflow-y-auto border-0 bg-paper p-0" data-testid="ref-dialog">
        {r && (
          <div className="grid md:grid-cols-[1.3fr_1fr]">
            <Photo id={r.asset_id} variant="large" ratio="aspect-[4/3]" fit="object-contain" eager className="bg-forest/[0.04]" view={{ caption: r.name, credit: "VV Interio reference library", testid: "ref-dialog-open" }} />
            <div className="p-6 sm:p-8">
              <div className="font-mono text-xs text-brass">{r.code} · {r.area} · {r.suggested_theme === "Royal" ? "Luxe" : r.suggested_theme} · PDF p.{r.page}</div>
              <DialogTitle className="display mt-2 text-3xl leading-tight" data-testid="ref-dialog-name">{r.name}</DialogTitle>
              <div className="mt-4 flex flex-wrap gap-1.5" data-testid="ref-dialog-labels">
                {r.labels.map((l) => <Chip key={l} tone={l === "Inspiration" ? "forest" : "brass"}>{l}</Chip>)}
                {r.ceiling_detail && <Chip tone="line" data-testid="ref-dialog-ceiling">Ceiling detail</Chip>}
              </div>
              <p className="mt-4 text-sm leading-relaxed text-ink/60">Direction suggestion only — not a VV installation and not a priced item.</p>
              <a href={r.source_url} target="_blank" rel="noreferrer" data-testid="ref-dialog-source"
                className="mt-3 inline-flex min-h-[44px] items-center gap-2 text-[13px] font-semibold text-forest underline-offset-4 hover:underline">
                {r.chip} · {r.credit} <ExternalLink className="h-3.5 w-3.5" />
              </a>
              <div className="mt-6 border-t border-sand pt-5">
                <label className="text-[11px] font-semibold uppercase tracking-[0.14em] text-forest/60" htmlFor="idea-note">Idea note</label>
                <Textarea id="idea-note" value={note} onChange={(e) => setNote(e.target.value)} rows={4} data-testid="idea-note-input"
                  placeholder="What should the team remember about this room?" className="glass mt-2 rounded-2xl border-white/80 text-[15px]" />
                <PrimaryButton className="mt-4 w-full" disabled={!note.trim()} loading={busy} onClick={save} data-testid="save-idea-btn">Save idea</PrimaryButton>
              </div>
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}

function RoomRefs({ rooms, onOpen }) {
  const [q, setQ] = useState("");
  const [area, setArea] = useState("All areas");
  const [theme, setTheme] = useState("All");
  const areas = ["All areas", ...Array.from(new Set(rooms.map((r) => r.area)))];
  const t = q.trim().toLowerCase();
  const shown = rooms.filter((r) => (area === "All areas" || r.area === area) && (theme === "All" || r.suggested_theme === theme)
    && (!t || `${r.code} ${r.name} ${r.area} ${r.suggested_theme}`.toLowerCase().includes(t)));
  return (
    <div>
      <div className="mb-8 flex flex-col gap-3 xl:flex-row xl:items-center">
        <GlassSearch value={q} onChange={setQ} placeholder="Search by visual feature, e.g. curved cove" testid="ref-search-input" className="xl:flex-1" />
        <Segmented options={["All", "Minimal", "Modern", { value: "Royal", label: "Luxe" }]} value={theme} onChange={setTheme} testid="ref-theme" />
        <Select value={area} onValueChange={setArea}>
          <SelectTrigger className="glass h-12 w-full rounded-2xl border-white/80 px-4 xl:w-[220px]" data-testid="ref-area-filter"><SelectValue /></SelectTrigger>
          <SelectContent>{areas.map((a) => <SelectItem key={a} value={a} data-testid={`ref-area-${a.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`}>{a}</SelectItem>)}</SelectContent>
        </Select>
      </div>
      <div className="mb-6 text-sm text-ink/60" data-testid="ref-count">{shown.length} of {rooms.length} references</div>
      {shown.length ? (
        <div className="grid grid-cols-1 gap-x-6 gap-y-10 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4" data-testid="ref-grid">
          {shown.map((r) => <RefCard key={r.code} r={r} onOpen={onOpen} />)}
        </div>
      ) : <Empty title="No references match these filters" testid="ref-empty" />}
    </div>
  );
}

export default function Starter() {
  const [sp, setSp] = useSearchParams();
  const tab = sp.get("tab") || "rooms";
  const open = sp.get("ref");
  const [rooms, setRooms] = useState([]);
  const [swatches, setSwatches] = useState([]);
  const [models, setModels] = useState([]);
  const [ideas, setIdeas] = useState(null);
  const loadIdeas = useCallback(() => api.get("/ideas").then((r) => setIdeas(r.data.ideas)).catch(() => {}), []);
  useEffect(() => {
    api.get("/free/refs?kind=room").then((r) => setRooms(r.data.refs)).catch(() => {});
    api.get("/free/refs?kind=swatch").then((r) => setSwatches(r.data.refs)).catch(() => {});
    api.get("/free/models").then((r) => setModels(r.data.models)).catch(() => {});
    loadIdeas();
  }, [loadIdeas]);
  const setParam = (patch) => { const n = new URLSearchParams(sp); Object.entries(patch).forEach(([k, v]) => (v ? n.set(k, v) : n.delete(k))); setSp(n, { replace: true }); };
  const del = async (id) => { await api.delete(`/ideas/${id}`); loadIdeas(); };
  const counts = { rooms: rooms.length, swatches: swatches.length, models: models.length, ideas: ideas?.length ?? 0 };

  return (
    <div>
      <PageHead eyebrow="Free starter library · CC0" title="References & materials" testid="starter-title" />
      <Segmented options={TABS.map((t) => ({ ...t, label: `${t.label} · ${counts[t.value]}` }))} value={tab} onChange={(v) => setParam({ tab: v })} testid="starter-tab" className="mb-10" />
      {tab === "rooms" && <RoomRefs rooms={rooms} onOpen={(c) => setParam({ ref: c })} />}
      {tab === "swatches" && (
        <div className="grid grid-cols-2 gap-x-5 gap-y-9 md:grid-cols-3 xl:grid-cols-5" data-testid="swatch-grid">
          {swatches.map((s) => <SwatchCard key={s.code} s={s} />)}
        </div>
      )}
      {tab === "models" && (
        <div className="overflow-hidden rounded-3xl border border-sand bg-white/50" data-testid="model-list">
          {models.map((m) => (
            <div key={m.code} className="flex flex-col gap-2 border-b border-sand px-5 py-4 last:border-0 md:flex-row md:items-center md:gap-6" data-testid={`model-row-${m.code}`}>
              <div className="w-20 font-mono text-xs text-brass">{m.code}</div>
              <div className="min-w-0 flex-1">
                <div className="font-serif text-xl text-forest">{m.name}</div>
                <div className="truncate font-mono text-[11px] text-ink/50">{m.path} · {m.dependencies} dependencies</div>
              </div>
              <Chip tone="soft" data-testid={`model-status-${m.code}`}>{m.status}</Chip>
              <a href={m.poly_haven_url} target="_blank" rel="noreferrer" data-testid={`model-link-${m.code}`}
                className="inline-flex min-h-[44px] items-center gap-2 text-[13px] font-semibold text-forest hover:underline">Poly Haven <ExternalLink className="h-3.5 w-3.5" /></a>
            </div>
          ))}
        </div>
      )}
      {tab === "ideas" && (ideas?.length ? (
        <div className="grid gap-5 md:grid-cols-2" data-testid="ideas-list">
          {ideas.map((i) => (
            <div key={i.id} className="flex gap-4 rounded-3xl border border-sand bg-white/60 p-4" data-testid={`idea-${i.code}`}>
              <button type="button" className="w-32 shrink-0 overflow-hidden rounded-2xl" onClick={() => setParam({ ref: i.code })}>
                <Photo id={i.ref?.asset_id} variant="thumb" ratio="aspect-square" />
              </button>
              <div className="min-w-0 flex-1">
                <div className="font-mono text-[11px] text-brass">{i.code} · {i.created_label}</div>
                <div className="font-serif text-lg text-forest">{i.ref?.name}</div>
                <p className="mt-2 text-sm leading-relaxed text-ink/75" data-testid="idea-note-text">{i.note}</p>
              </div>
              <button type="button" onClick={() => del(i.id)} aria-label="Remove idea" data-testid={`idea-delete-${i.id}`}
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl text-ink/40 hover:bg-red-50 hover:text-red-700"><Trash2 className="h-4 w-4" /></button>
            </div>
          ))}
        </div>
      ) : <Empty title="No ideas saved yet" testid="ideas-empty"><p className="text-sm text-ink/60">Open a room reference and write a note to keep it here.</p></Empty>)}
      <RefDialog code={open} onClose={() => setParam({ ref: "" })} onSaved={loadIdeas} />
    </div>
  );
}
