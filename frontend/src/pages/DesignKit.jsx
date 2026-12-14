import { useState } from "react";
import { LgKit } from "./LgKit";
import { useAuth } from "../lib/auth";
import { Heart, Plus, Search, Settings, Share2 } from "lucide-react";
import { Chip, GlassSearch, PageHead, PrimaryButton, QuietButton, Segmented } from "../components/glass";
import { CodeInput, EditorialSummary, FilterTokens, GlassCard, GlassPanel, IconAction, LiquidBlock, PillButton, PillRow, ProgressRing, Slider, StatusPill, Stepper, Toggle, WheelPicker } from "../components/kit";

const Section = ({ title, children, id }) => <GlassPanel className="space-y-4" data-testid={`kit-${id}`}><div className="eyebrow">{title}</div>{children}</GlassPanel>;
const MONTHS = ["Jan 2027", "Feb 2027", "Mar 2027", "Apr 2027", "May 2027", "Jun 2027", "Jul 2027", "Aug 2027"];
const AREAS = ["Living", "Master bedroom", "Kitchen", "Dining", "Puja", "Balcony"];

export default function DesignKit() {
  const [seg, setSeg] = useState("modern");
  const [day, setDay] = useState("Wed");
  const [on, setOn] = useState(true);
  const [sl, setSl] = useState(62);
  const [tok, setTok] = useState(["Living", "Kitchen"]);
  const [code, setCode] = useState("4821");
  const [month, setMonth] = useState("Mar 2027");
  const [n, setN] = useState(18);
  const [fav, setFav] = useState(true);
  const [q, setQ] = useState("");
  const [hrs, setHrs] = useState(2);
  const { user } = useAuth();
  if (user && user.role !== "Owner") return <div className="glass rounded-2xl p-6 text-sm text-ink/75" data-testid="design-kit-owner-only">Only the owner can open the design kit.</div>;
  return (
    <div className="space-y-8" data-testid="design-kit">
      <LgKit />
      <PageHead eyebrow="Studio · light mode" title="Design kit" testid="design-kit-title"><StatusPill tone="sky">v2 · Lucid · Pearl · Droplet</StatusPill></PageHead>
      <EditorialSummary strong="Lucid glass, pearl surfaces and water-droplet controls" rest="— one kit, used on every screen." />
      <div className="grid gap-6 lg:grid-cols-2">
        <Section title="Pill buttons · icon actions" id="buttons">
          <div className="flex flex-wrap items-center gap-3"><PillButton>Primary action</PillButton><PillButton tone="secondary">Secondary</PillButton><PrimaryButton>PrimaryButton</PrimaryButton><QuietButton>QuietButton</QuietButton></div>
          <div className="flex gap-3"><IconAction label="Favourite" active={fav} onClick={() => setFav(!fav)}><Heart className="h-4 w-4" /></IconAction><IconAction label="Share"><Share2 className="h-4 w-4" /></IconAction><IconAction label="Add"><Plus className="h-4 w-4" /></IconAction><IconAction label="Settings"><Settings className="h-4 w-4" /></IconAction></div>
        </Section>
        <Section title="Segmented · day selector (sliding pearl pill)" id="segmented">
          <Segmented value={seg} onChange={setSeg} testid="kit-seg" options={[{ value: "minimal", label: "Minimal" }, { value: "modern", label: "Modern" }, { value: "royal", label: "Luxe" }]} />
          <Segmented value={day} onChange={setDay} testid="kit-day" options={["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]} />
        </Section>
        <Section title="Glass search · filter tokens" id="search">
          <div className="flex items-center gap-2"><GlassSearch value={q} onChange={setQ} placeholder="Search designs…  ⌘K" testid="kit-search" className="flex-1 rounded-full" /><IconAction label="New"><Plus className="h-4 w-4" /></IconAction></div>
          <FilterTokens value={tok} onChange={setTok} suggestions={AREAS} testid="kit-tokens" />
        </Section>
        <Section title="Toggle · slider · stepper" id="controls">
          <div className="flex flex-wrap items-center gap-6"><Toggle checked={on} onChange={setOn} label="Show prices" testid="kit-toggle" /><span className="text-sm text-ink/70">Show prices {on ? "on" : "off"}</span>
            <Stepper value={n} onChange={setN} min={1} max={60} label="Floors" testid="kit-stepper" /></div>
          <Slider value={sl} onChange={setSl} label="Budget comfort" testid="kit-slider" />
        </Section>
        <Section title="Code input · wheel picker" id="inputs">
          <div className="flex flex-wrap items-center gap-6"><CodeInput value={code} onChange={setCode} testid="kit-code" /><WheelPicker items={MONTHS} value={month} onChange={setMonth} testid="kit-wheel" /></div>
        </Section>
        <Section title="Progress ring · status pills" id="status">
          <div className="flex flex-wrap items-center gap-4"><ProgressRing value={88} label="Look readiness" /><ProgressRing value={42} size={84} label="Upload" />
            <StatusPill tone="sky">Ready</StatusPill><StatusPill tone="pink">Draft</StatusPill><StatusPill tone="amber">Needs review</StatusPill><StatusPill tone="red">Blocked</StatusPill><Chip tone="pink">Selected chip</Chip><Chip tone="ok">Success</Chip></div>
        </Section>
        <Section title="Pill rows · liquid block" id="rows">
          <div className="space-y-2"><PillRow name="Anita Sharma" meta="Green Meadows · C-1102 · 3C" right={<StatusPill tone="sky">Won</StatusPill>} /><PillRow name="Rahul Verma" meta="Aranya Heights · B-502" right={<StatusPill tone="pink">Visit</StatusPill>} /></div>
          <div className="w-48"><LiquidBlock label="Site measurement" hours={hrs} onChange={setHrs} /></div>
        </Section>
        <Section title="Cards & surfaces" id="cards">
          <div className="grid grid-cols-3 gap-3"><GlassCard><div className="font-serif text-xl">Glass card</div><p className="text-xs text-ink/60">Lucid frosted, bright rim</p></GlassCard>
            <div className="pearl rounded-[20px] p-4"><div className="font-serif text-xl">Pearl</div><p className="text-xs text-ink/60">Iridescent sheen</p></div>
            <div className="droplet-pill rounded-[20px] p-4"><div className="font-serif text-xl">Selected</div><p className="text-xs text-ink/60">Baby-pink droplet</p></div></div>
          <p className="flex items-center gap-2 text-xs text-ink/55"><Search className="h-3.5 w-3.5" />Blur is used only on chrome, never over photos; solid fallback without backdrop-filter.</p>
        </Section>
      </div>
    </div>
  );
}
