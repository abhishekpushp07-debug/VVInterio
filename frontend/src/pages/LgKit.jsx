import { useEffect, useState } from "react";
import { toast } from "sonner";
import { ChevronLeft, ChevronRight, X } from "lucide-react";
import { Dialog, DialogContent, DialogTitle, DialogDescription } from "../components/ui/dialog";
import { LgBubbles, LgSkeleton, LgSurface, ProgressRing, Toggle } from "../components/kit";
import { Segmented, PrimaryButton, QuietButton, GlassSearch } from "../components/glass";
import { lgDetect } from "../lib/lg";

const REFS = [["lg_light_pill_sun", "Light: satin silk + thick glass capsule"], ["lg_dark_morph_ring_a", "Morph A: pill → lens, gold ring"],
  ["lg_dark_morph_ring_b", "Morph B: lens refracting"], ["lg_dark_pill_moon", "End: pill settles, rim glints"]];
const MODES = [{ value: "auto", label: "Auto" }, { value: "norefract", label: "No refraction" }, { value: "solid", label: "Reduced transparency" }, { value: "still", label: "Reduced motion" }];

const readCaps = () => {
  const c = document.documentElement.classList;
  const still = c.contains("lg-still") || window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  return `refraction ${c.contains("lg-refract") ? "on" : "off"} · ${c.contains("lg-solid") ? "solid" : "glass"} · motion ${still ? "instant" : "liquid"}`;
};

function useMode(mode) {
  const [caps, setCaps] = useState("");
  useEffect(() => {
    const r = document.documentElement.classList;
    lgDetect();
    if (mode === "norefract" || mode === "solid") r.remove("lg-refract");
    if (mode === "solid") r.add("lg-solid");
    if (mode === "still") r.add("lg-still");
    setCaps(readCaps());
    return () => lgDetect();
  }, [mode]);
  return caps;
}

const Block = ({ title, children, id }) => (
  <LgSurface t={2} className="min-w-0 space-y-4 p-5" data-testid={`lg-kit-${id}`}><div className="eyebrow">{title}</div>{children}</LgSurface>
);

export function LgKit() {
  const [mode, setMode] = useState("auto");
  const [on, setOn] = useState(true);
  const [lvl, setLvl] = useState("minimal");
  const [room, setRoom] = useState("Living");
  const [q, setQ] = useState("");
  const [dlg, setDlg] = useState(false);
  const caps = useMode(mode);
  return (
    <section className="space-y-6" data-testid="lg-kit">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div><div className="eyebrow">LG-A · Liquid Lucidity</div><h2 className="display mt-2 text-3xl">One lucid, liquid glass material</h2></div>
        <div className="flex min-w-0 max-w-full flex-col items-end gap-1">
          <Segmented value={mode} onChange={setMode} options={MODES} testid="lg-mode" />
          <span className="text-[11px] text-ink/55" data-testid="lg-caps">{caps}</span>
        </div>
      </div>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4" data-testid="lg-refs">
        {REFS.map(([f, cap]) => (
          <figure key={f} className="overflow-hidden rounded-[20px] border border-sand bg-white">
            <img src={`/lg/refs/${f}.webp`} alt={`Reference — ${cap}`} loading="lazy" className="aspect-[16/9] w-full object-cover object-[50%_20%]" />
            <figcaption className="px-3 py-2 text-[11px] text-ink/65">{cap}</figcaption>
          </figure>
        ))}
      </div>
      <div className="lg-silk grid gap-5 rounded-[28px] p-5 sm:p-8 lg:grid-cols-3" data-testid="lg-stage">
        <Block title="06 Liquid toggle" id="toggle">
          <div className="flex items-center gap-3"><Toggle checked={on} onChange={setOn} label="Show prices" testid="lg-toggle" /><span className="text-sm text-ink/75" data-testid="lg-toggle-state">Show prices {on ? "on" : "off"}</span></div>
          <p className="text-xs text-ink/55">Knob stretches → round lens with champagne ring → settles; rim glint travels.</p>
        </Block>
        <Block title="07 Segmented tabs" id="tabs">
          <Segmented value={lvl} onChange={setLvl} testid="lg-tabs" options={[{ value: "minimal", label: "Minimal" }, { value: "modern", label: "Modern" }, { value: "royal", label: "Luxe" }]} />
          <Segmented value={room} onChange={setRoom} testid="lg-rooms" options={["Living", "Bedroom", "Kitchen"]} />
        </Block>
        <Block title="08 Buttons" id="buttons">
          <div className="flex flex-wrap gap-3"><PrimaryButton data-testid="lg-btn-primary">Get this look</PrimaryButton><QuietButton data-testid="lg-btn-quiet">Secondary</QuietButton></div>
        </Block>
        <Block title="09 Inputs" id="inputs">
          <GlassSearch value={q} onChange={setQ} placeholder="Search designs" testid="lg-search" className="rounded-full" />
          <input aria-label="Text input" placeholder="Family name" className="lg-glass lg-t1 h-11 w-full rounded-2xl px-4 text-sm outline-none focus:shadow-[0_0_0_3px_rgba(90,180,229,0.3)]" data-testid="lg-input" />
        </Block>
        <Block title="10 Cards (thickness 1 · 2 · 3)" id="cards">
          <div className="grid grid-cols-3 gap-2 text-center text-xs text-ink/70">
            <LgSurface t={1} className="p-3">Control</LgSurface><LgSurface t={2} className="p-3">Card</LgSurface><LgSurface t={3} className="p-3">Panel</LgSurface>
          </div>
          <div className="overflow-hidden rounded-[20px] border border-sand bg-white"><img src="/lg/refs/lg_light_pill_sun.webp" alt="Photo stays crisp — no glass over it" className="aspect-[16/7] w-full object-cover object-[50%_30%]" /><div className="px-3 py-2 text-xs text-ink/70">Photo card: glass on the frame only</div></div>
        </Block>
        <Block title="12 Dialogs · toasts" id="dialogs">
          <div className="flex flex-wrap gap-3"><QuietButton onClick={() => setDlg(true)} data-testid="lg-open-dialog">Open dialog</QuietButton>
            <QuietButton onClick={() => toast("Saved", { action: { label: "Undo", onClick: () => {} } })} data-testid="lg-toast">Show toast</QuietButton></div>
        </Block>
        <Block title="13 Viewer chrome (light)" id="viewer">
          <div className="flex items-center gap-3"><span className="lg-glass lg-t1 lg-noblur lg-press flex h-11 w-11 items-center justify-center rounded-full"><ChevronLeft className="h-5 w-5" /></span>
            <span className="lg-glass lg-t1 lg-noblur lg-press flex h-11 w-11 items-center justify-center rounded-full"><ChevronRight className="h-5 w-5" /></span>
            <span className="lg-glass lg-t1 lg-noblur lg-press flex h-11 w-11 items-center justify-center rounded-full"><X className="h-5 w-5" /></span></div>
        </Block>
        <Block title="14 Loaders" id="loaders">
          <div className="flex items-center gap-5"><LgBubbles /><ProgressRing value={64} size={56} label="Progress" /><div className="flex-1 space-y-2"><LgSkeleton className="h-3 w-full" /><LgSkeleton className="h-3 w-2/3" /></div></div>
        </Block>
        <Block title="11 Navigation glass" id="nav">
          <nav className="lg-glass lg-t3 flex items-center gap-1 rounded-full p-1.5 text-sm">
            {["Today", "Sell", "Design", "Studio"].map((x, i) => <span key={x} className={i === 1 ? "droplet-pill px-4 py-2 font-semibold" : "px-4 py-2 text-ink/70"}>{x}</span>)}
          </nav>
        </Block>
      </div>
      <Dialog open={dlg} onOpenChange={setDlg}>
        <DialogContent className="lg-glass lg-t3 lg-noblur rounded-[28px]" data-testid="lg-dialog">
          <DialogTitle className="display text-2xl">Lucid dialog</DialogTitle>
          <DialogDescription>Thick glass panel: bright rim, inner bevel, specular top highlight.</DialogDescription>
        </DialogContent>
      </Dialog>
    </section>
  );
}
