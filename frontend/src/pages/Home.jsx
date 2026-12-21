import { useEffect, useState } from "react";
import { BrandLogo } from "../components/BrandLogo";
import { Link, useNavigate } from "react-router-dom";
import { ArrowUpRight } from "lucide-react";
import { useAuth } from "../lib/auth";
import { api } from "../lib/api";
import { Chip, Photo, PrimaryButton, QuietButton } from "../components/glass";
import { StartMeeting } from "../components/meeting/StartMeeting";
import { StartHere } from "../components/nav/StartHere";
import { WhereBanner } from "./studio/Sto3Panel";
import { MissingBanner } from "./studio/LiveSetup";

const VVR = ["Owner", "Designer", "Consultant", "Front desk"];

function FocusProject({ role }) {  // VV1: Focus project ON → Studio home opens on Veena Vatika first (no red outside the module)
  const [d, setD] = useState(null);
  useEffect(() => {
    if (!VVR.includes(role)) return;
    api.get("/vv/focus").then((f) => f.data.active && api.get("/vv").then((r) => setD(r.data))).catch(() => {});
  }, [role]);
  if (!d?.exists) return null;
  return (
    <Link to="/vv" data-testid="home-focus-project"
      className="group mb-12 flex flex-wrap items-center justify-between gap-4 rounded-[26px] glass px-6 py-5 transition-[transform,box-shadow] duration-300 hover:-translate-y-0.5 hover:shadow-[0_18px_44px_rgba(31,42,55,0.10)]">
      <div>
        <div className="eyebrow mb-1">Focus project</div>
        <div className="display text-3xl" data-testid="home-focus-name">{d.project.name}</div>
      </div>
      <div className="flex items-center gap-4 text-sm text-ink/65"><span data-testid="home-focus-count">{d.total} of {d.target} flats added</span>
        <ArrowUpRight className="h-5 w-5 text-brass transition-transform duration-300 group-hover:-translate-y-0.5 group-hover:translate-x-0.5" /></div>
    </Link>
  );
}

const Tile = ({ to, title, note, id, testid }) => (
  <Link to={to} data-testid={testid}
    className="group relative flex flex-col overflow-hidden rounded-3xl glass transition-[transform,box-shadow] duration-300 hover:-translate-y-0.5 hover:shadow-[0_18px_44px_rgba(31,42,55,0.10)]">
    <Photo id={id} ratio="aspect-[16/10]" variant="card" />
    <div className="flex items-end justify-between gap-3 p-5">
      <div>
        <div className="display text-2xl">{title}</div>
        <div className="mt-1 text-sm text-ink/60">{note}</div>
      </div>
      <ArrowUpRight className="h-5 w-5 shrink-0 text-brass transition-transform duration-300 group-hover:-translate-y-0.5 group-hover:translate-x-0.5" />
    </div>
  </Link>
);

export default function Home() {
  const { user, studio } = useAuth();
  const nav = useNavigate();
  const [s, setS] = useState({});
  useEffect(() => {
    Promise.all([api.get("/library/families"), api.get("/free/refs?kind=room"), api.get("/library/boards"), api.get("/library/items?page_size=1&family=sofas"), api.get("/free/refs?kind=swatch")])
      .then(([f, r, b, it, sw]) => setS({ fam: f.data, refs: [...r.data.refs, ...sw.data.refs], boards: b.data.total, hero: it.data.items[0]?.hero_asset }))
      .catch(() => {});
  }, []);
  const today = new Intl.DateTimeFormat("en-IN", { timeZone: "Asia/Kolkata", weekday: "long", day: "numeric", month: "long" }).format(new Date());
  const ref = (code) => s.refs?.find((r) => r.code === code)?.asset_id;
  return (
    <div>
      <MissingBanner />
      <FocusProject role={user?.role} />
      <section className="grid gap-10 lg:grid-cols-[1.15fr_1fr] lg:items-end">
        <div className="animate-rise">
          <div className="eyebrow mb-4">{studio?.name} · {today}</div>
          <BrandLogo variant="dark" className="mb-5 h-20" testid="home-logo" />
          <h1 className="display text-5xl leading-[1.02] sm:text-6xl" data-testid="home-welcome">Welcome, {user?.first_name}</h1>
          <div className="mt-5 flex flex-wrap items-center gap-2">
            <Chip tone="forest" data-testid="home-role">{user?.role}</Chip>
            <Chip tone="line">{user?.branch}</Chip>
          </div>
          <p className="mt-7 max-w-xl text-base leading-relaxed text-ink/70">
            The interior library holds {s.fam?.total?.toLocaleString("en-IN") ?? "—"} migrated designs across {s.fam?.families?.length ?? "—"} families,
            every one still private and unreviewed. Browse by family, room or finish; nothing here is visible to clients yet.
          </p>
          {["Owner", "Consultant", "Front desk", "Designer"].includes(user?.role)
            ? <div className="mt-8 flex flex-wrap items-center gap-3"><StartMeeting /><QuietButton onClick={() => nav("/library")} data-testid="home-open-library-btn">Open the interior library</QuietButton></div>
            : <PrimaryButton className="mt-8" onClick={() => nav("/library")} data-testid="home-open-library-btn">Open the interior library</PrimaryButton>}
        </div>
        <div className="overflow-hidden rounded-[28px] border border-sand shadow-[0_24px_60px_rgba(31,42,55,0.10)]">
          <Photo id={ref("R007")} variant="large" ratio="aspect-[4/3]" eager />
        </div>
      </section>
      {user?.role === "Owner" && <WhereBanner testid="home-sto3-where" />}
      <StartHere />
      <section className="mt-16 grid gap-6 md:grid-cols-2 xl:grid-cols-4">
        <Tile to="/library?family=sofas" id={s.hero} title="Interior library" note={`${s.fam?.total ?? "—"} designs · photo-first`} testid="home-tile-library" />
        <Tile to="/starter" id={ref("R024")} title="Room references" note="96 illustrative CC0 rooms" testid="home-tile-starter" />
        <Tile to="/boards" id={ref("T001")} title="Mood boards" note={`${s.boards ?? 60} palettes in five roles`} testid="home-tile-boards" />
        <Tile to="/guides" id={ref("R012")} title="Room guides" note="18 guides · planning checklist" testid="home-tile-guides" />
      </section>
    </div>
  );
}
