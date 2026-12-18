import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg, media } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { Chip, PageHead, Segmented } from "../../components/glass";
import { imgUrl } from "../../components/viewer/Viewer";
import { CardActions } from "../insp1/CardActions";
import { SeeWholeHome } from "../vibe1/HomeVibe";
import { RecentlyMoved, ReportedCards } from "../insp1/OwnerLists";

const FOCI = ["Living room", "Master bedroom", "Dining", "Kitchen", "Kids room", "Study", "Foyer", "Pooja", "Bath", "Balcony"];
const slug = (s) => String(s).toLowerCase().replace(/[^a-z0-9]+/g, "-");

const Stat = ({ label, value, testid }) => (
  <div className="glass rounded-3xl px-5 py-4" data-testid={testid}><div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-ink/60">{label}</div><div className="mt-1 font-serif text-3xl">{value}</div></div>
);

function Coverage({ d, onStyle }) {
  const n = d.need;
  const cell = (v, need) => <td className={`px-3 py-2 text-right tabular-nums ${v < need ? "text-red-700" : ""}`}>{v}</td>;
  return (
    <div className="space-y-6">
      <div className="grid gap-3 sm:grid-cols-4">
        <Stat label="Approved boards" value={d.approved} testid="mb23-approved-count" />
        <Stat label="All library boards" value={d.boards} testid="mb23-board-count" />
        <Stat label={`Styles meeting ${n.rooms} / ${n.cutouts} / ${n.materials}`} value={`${d.meeting} of ${d.styles.length}`} testid="mb23-styles-meeting" />
        <Stat label="Most uses of one hero" value={d.hero_max} testid="mb23-hero-max" />
      </div>
      <div className="glass overflow-x-auto rounded-3xl" data-testid="mb23-coverage-table">
        <table className="w-full min-w-[760px] text-sm">
          <thead><tr className="text-left text-[11px] uppercase tracking-[0.14em] text-ink/60">
            <th className="px-3 py-3">Style</th><th className="px-3">Level</th><th className="px-3 text-right">Room photos</th><th className="px-3 text-right">Cut-outs</th>
            <th className="px-3 text-right">Materials</th><th className="px-3 text-right">Boards</th><th className="px-3 text-right">Approved</th><th className="px-3">Supply</th></tr></thead>
          <tbody>
            {d.styles.map((r) => (
              <tr key={r.style} className="border-t border-ink/5" data-testid={`mb23-style-row-${slug(r.style)}`}>
                <td className="px-3 py-2"><button type="button" className="font-semibold underline-offset-4 hover:underline" onClick={() => onStyle(r.style)} data-testid={`mb23-style-open-${slug(r.style)}`}>{r.style}</button></td>
                <td className="px-3 capitalize">{r.level}</td>{cell(r.rooms, n.rooms)}{cell(r.cutouts, n.cutouts)}{cell(r.materials, n.materials)}
                <td className="px-3 text-right tabular-nums">{r.boards}</td><td className="px-3 text-right tabular-nums">{r.approved}</td>
                <td className="px-3">{r.meets ? <Chip tone="ok">Meets</Chip> : <Chip tone="pink">Short</Chip>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="glass rounded-3xl p-5" data-testid="mb23-needs-images">
        <h2 className="font-serif text-lg">Needs images <span className="text-sm text-ink/60">({d.needs_images.length})</span></h2>
        <p className="mt-1 text-sm text-ink/70">Style × room pairs with too few on-palette stored photos for a board. Add approved pictures of these rooms to fill them.</p>
        <ul className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {d.needs_images.map((x) => (
            <li key={`${x.style}-${x.focus}`} className="rounded-2xl bg-white/60 px-3 py-2 text-sm" data-testid={`mb23-need-${slug(x.style)}-${slug(x.focus)}`}>
              <b>{x.style}</b> · {x.focus}<div className="text-xs text-ink/60">{x.why || `${x.pictures} stored photos of this room`}</div>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

function Supply({ kind }) {
  const [items, setItems] = useState(null);
  useEffect(() => { setItems(null); api.get("/mb23/supply", { params: { kind } }).then((r) => setItems(r.data.items)).catch((e) => toast.error(errMsg(e))); }, [kind]);
  if (!items) return <div className="h-64 lg-skeleton rounded-3xl" />;
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-6" data-testid={`mb23-supply-${kind}`}>
      {items.map((x) => (
        <figure key={x.id} className="glass overflow-hidden rounded-3xl" data-testid={`mb23-${kind}-item-${slug(x.id)}`}>
          <div className={`aspect-square ${kind === "cutouts" ? "mb23-checker p-3" : ""}`}>
            <img src={imgUrl(x.asset_id, "thumb")} alt={x.title || x.name} loading="lazy" className={`h-full w-full ${kind === "cutouts" ? "object-contain" : "object-cover"}`} />
          </div>
          <figcaption className="space-y-1 p-3 text-xs">
            <div className="font-semibold text-ink">{x.title || x.name}</div>
            <div className="text-ink/70">{x.category}</div>
            <div className="text-ink/60" data-testid={`mb23-${kind}-licence-${slug(x.id)}`}>{x.licence} · {x.credit}</div>
          </figcaption>
        </figure>
      ))}
    </div>
  );
}

function Boards({ style, setStyle, styles }) {
  const [focus, setFocus] = useState("");
  const [rows, setRows] = useState(null);
  useEffect(() => { setRows(null); api.get("/mb23/boards", { params: { style: style || undefined, focus: focus || undefined } }).then((r) => setRows(r.data.boards)).catch((e) => toast.error(errMsg(e))); }, [style, focus]);
  const sel = "glass-well min-h-[44px] rounded-full px-4 text-sm";
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-3">
        <select value={style} onChange={(e) => setStyle(e.target.value)} className={sel} data-testid="mb23-filter-style"><option value="">All 40 styles</option>{styles.map((s) => <option key={s}>{s}</option>)}</select>
        <select value={focus} onChange={(e) => setFocus(e.target.value)} className={sel} data-testid="mb23-filter-focus"><option value="">All room focuses</option>{FOCI.map((s) => <option key={s}>{s}</option>)}</select>
        {rows && <span className="self-center text-sm text-ink/60" data-testid="mb23-board-results">{rows.length} boards</span>}
      </div>
      {!rows ? <div className="h-64 lg-skeleton rounded-3xl" /> : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {rows.map((b) => (
            <article key={b.code} className="glass overflow-hidden rounded-3xl" data-testid={`mb23-board-${b.code}`}>
              {b.render_asset && <img src={imgUrl(b.render_asset, "card")} alt={`${b.code} ${b.name}`} loading="lazy" className="aspect-[4/5] w-full object-cover" />}
              <div className="space-y-2 p-4 text-sm">
                <div className="flex items-center justify-between gap-2"><b>{b.code} · {b.name}</b><Chip tone={b.mb23_status === "approved" ? "ok" : "soft"} data-testid={`mb23-board-status-${b.code}`}>{b.mb23_status === "approved" ? "Approved" : "Draft"}</Chip></div>
                <div className="text-ink/70"><span className="capitalize">{b.level}</span> · {b.hero_room}{b.collection ? ` · ${b.collection}` : ""}</div>
                <div className="flex flex-wrap gap-1">{(b.roles || []).map((r) => <span key={r.name} className="inline-flex items-center gap-1 rounded-full bg-white/70 px-2 py-0.5 text-[11px]"><i className="h-3 w-3 rounded-full border border-ink/10" style={{ background: r.hex }} />{r.name}</span>)}</div>
                <div className="text-xs italic text-ink/70">{(b.mood_words || []).join(" · ")}</div>
                <p className="text-ink/80">{b.story}</p>
                <div className="text-xs text-ink/60">Indian touch: {b.indian_touch} · Linked designs: {(b.linked_designs || []).join(", ")}</div>
                {b.mb23_hold && <div className="text-xs text-red-700">{b.mb23_hold}</div>}
                <SeeWholeHome code={b.code} staff />
                <CardActions kind="board" id={b.code} room={b.hero_room} compact onMoved={(m) => setRows((x) => x && x.map((y) => (y.code === b.code ? { ...y, hero_room: m?.new?.hero_room || y.hero_room } : y)))} />
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

// MB23R: rounds of 60 — the Owner approves or rejects (with a reason); only approved boards reach the meeting and Inspiration
function Review({ owner }) {
  const [d, setD] = useState(null);
  const [rnd, setRnd] = useState(null);
  const [phase, setPhase] = useState("MB23R");
  const load = (r) => api.get("/mb23/review", { params: { round: r ?? undefined, phase } }).then((x) => { setD(x.data); if (r == null && x.data.rounds.length) setRnd(x.data.rounds[0].round); }).catch((e) => toast.error(errMsg(e)));
  useEffect(() => { load(rnd); }, [rnd, phase]); // eslint-disable-line react-hooks/exhaustive-deps
  const decide = (b, decision) => {
    const reason = decision === "rejected" ? window.prompt(`Reason to reject ${b.code}`, b.reason || "") : null;
    if (decision === "rejected" && !reason) return;
    api.post(`/mb23/boards/${b.code}/review`, { decision, reason }).then(() => load(rnd)).catch((e) => toast.error(errMsg(e)));
  };
  if (!d) return <div className="h-64 lg-skeleton rounded-3xl" />;
  return <div className="space-y-4" data-testid="mb23-review">
    <Segmented testid="mb23-review-phase" value={phase} onChange={(v) => { setRnd(null); setD(null); setPhase(v); }} options={[{ value: "MB23R", label: "MB23R review" }, { value: "MBR2", label: "Held rescue (MBR2)" }, { value: "MBR3", label: "AI photos (MBR3)" }, { value: "MBR4", label: "AI photos (MBR4)" }, { value: "MBR5", label: "AI photos (MBR5)" }]} />
    <div className="flex flex-wrap items-center gap-2">{d.rounds.map((r) => <button type="button" key={r.round} onClick={() => setRnd(r.round)} className={`min-h-[36px] rounded-full px-3 text-xs font-semibold ${r.round === rnd ? "bg-ink text-white" : "bg-white/70 text-ink/70"}`} data-testid={`mb23-round-${r.round}`}>Round {r.round} · {r.approved} approved · {r.rejected} rejected</button>)}
      <span className="text-sm text-ink/60" data-testid="mb23-unreviewed">{d.unreviewed} not reviewed (never shown)</span></div>
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 xl:grid-cols-6">{d.boards.map((b) => <figure key={b.code} className="glass rounded-2xl p-2" data-testid={`mb23-review-${b.code}`}>
      {b.asset_id && <img src={media(b.asset_id, "card")} alt={`${b.code} ${b.style}`} loading="lazy" className="aspect-[4/5] w-full rounded-xl object-cover" />}
      <figcaption className="mt-1.5 space-y-1 text-[11px] text-ink/70"><div className="font-semibold text-ink">{b.code} · {b.style}</div><div>{b.hero_room} · {b.level}</div>
        <div className={b.decision === "approved" ? "text-[#1F4E86]" : "text-[#9B2C22]"} data-testid={`mb23-decision-${b.code}`}>{b.decision}{b.reason ? ` — ${b.reason}` : ""}</div>
        {owner && <div className="flex gap-2"><button type="button" className="min-h-[32px] font-semibold text-[#1F4E86]" onClick={() => decide(b, "approved")} data-testid={`mb23-approve-${b.code}`}>Approve</button>
          <button type="button" className="min-h-[32px] font-semibold text-[#9B2C22]" onClick={() => decide(b, "rejected")} data-testid={`mb23-reject-${b.code}`}>Reject…</button></div>}
      </figcaption></figure>)}</div>
  </div>;
}

// MBR2 R2.1: held boards and exactly what each still needs
function Held() {
  const [d, setD] = useState(null);
  const [style, setStyle] = useState("");
  useEffect(() => { api.get("/mb23/held").then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))); }, []);
  if (!d) return <div className="h-64 lg-skeleton rounded-3xl" />;
  const rows = d.rows.filter((r) => !style || r.style === style);
  return <div className="space-y-4" data-testid="mb23-held">
    <div className="flex flex-wrap gap-3"><Stat label="Held boards" value={d.held} testid="mb23-held-count" /><Stat label="Failed renders" value={d.failed.length} testid="mb23-failed-count" />
      {d.mbr3 && <Stat label={`AI photos (MBR3 ${d.mbr3.phases?.mbr3?.images ?? d.mbr3.images} + MBR4 ${d.mbr3.phases?.mbr4?.images ?? 0} + MBR5 ${d.mbr3.phases?.mbr5?.images ?? 0}) · shared cap`} value={`₹${Math.round(d.mbr3.spent_inr).toLocaleString("en-IN")} of ₹${d.mbr3.cap_inr.toLocaleString("en-IN")}`} testid="mb23-mbr3-spend" />}</div>
    {d.failed.length > 0 && <div className="glass space-y-2 rounded-3xl p-4" data-testid="mb23-failed">
      <h3 className="font-serif text-xl">Failed renders</h3>
      {d.failed.map((f) => <div key={f.code} className="flex flex-wrap items-baseline gap-3 text-sm" data-testid={`mb23-failed-${f.code}`}><b className="w-20 tabular-nums">{f.code}</b>
        <span className="text-ink/70">{f.style} · {f.hero_room}</span><span className="flex-1 text-red-900" data-testid={`mb23-failed-error-${f.code}`}>{f.error}</span></div>)}</div>}
    <div className="glass overflow-x-auto rounded-3xl" data-testid="mb23-held-styles"><table className="w-full min-w-[560px] text-sm">
      <thead><tr className="text-left text-[11px] uppercase tracking-[0.14em] text-ink/60"><th className="p-3">Style</th><th className="p-3 text-right">Held</th><th className="p-3 text-right">Hero photos</th><th className="p-3 text-right">More photos</th><th className="p-3 text-right">Tiles</th><th className="p-3 text-right">Cut-outs</th></tr></thead>
      <tbody>{d.styles.map((s) => <tr key={s.style} onClick={() => setStyle(style === s.style ? "" : s.style)} className={`cursor-pointer border-t border-ink/5 ${style === s.style ? "bg-white/70" : ""}`} data-testid={`mb23-held-style-${slug(s.style)}`}>
        <td className="p-3 font-semibold">{s.style}</td><td className="p-3 text-right tabular-nums">{s.boards}</td><td className="p-3 text-right tabular-nums">{s["hero photo"]}</td>
        <td className="p-3 text-right tabular-nums">{s["room photo"]}</td><td className="p-3 text-right tabular-nums">{s["material tile"]}</td><td className="p-3 text-right tabular-nums">{s["cut-out"]}</td></tr>)}</tbody></table></div>
    {style && <button type="button" onClick={() => setStyle("")} className="min-h-[44px] rounded-full bg-white/70 px-4 text-sm font-semibold" data-testid="mb23-held-all">Show all styles</button>}
    <div className="space-y-2" data-testid="mb23-held-rows">{rows.map((r) => <div key={r.code} className="glass flex flex-wrap items-center gap-3 rounded-2xl p-3 text-sm" data-testid={`mb23-held-row-${r.code}`}>
      <b className="w-20 tabular-nums">{r.code}</b><span className="min-w-[160px] flex-1">{r.style} · {r.hero_room}</span>
      <span className="flex flex-wrap gap-1.5" data-testid={`mb23-held-needs-${r.code}`}>{r.needs.map((n) => <Chip key={n.label} tone="pink">{n.label}</Chip>)}</span></div>)}</div>
  </div>;
}

export default function BoardLibrary() {
  const { user } = useAuth();
  const can = ["Owner", "Designer"].includes(user?.role);
  const [tab, setTab] = useState(() => new URLSearchParams(window.location.search).get("tab") || "coverage");
  const [d, setD] = useState(null);
  const [style, setStyle] = useState("");
  useEffect(() => { if (can) api.get("/mb23/coverage").then((r) => setD(r.data)).catch((e) => toast.error(errMsg(e))); }, [can]);
  if (!can) return <div className="glass rounded-[26px] p-8" data-testid="mb23-no-access"><h1 className="font-serif text-3xl">Board library</h1><p className="mt-2 text-sm text-ink/70">Only the Owner or a Designer can open the board library.</p></div>;
  if (!d) return <div className="h-96 lg-skeleton rounded-3xl" />;
  return (
    <div className="space-y-6" data-testid="mb23-board-library">
      <PageHead eyebrow="Design · boards" title="Board library" testid="mb23-title" />
      <Segmented testid="mb23-tabs" value={tab} onChange={setTab} options={[{ value: "coverage", label: "Coverage" }, { value: "boards", label: "Boards" }, { value: "cutouts", label: "Cut-outs" }, { value: "materials", label: "Materials" }, { value: "review", label: "Review" }, { value: "held", label: "Held" },
        ...(user?.role === "Owner" ? [{ value: "reported", label: "Reported cards" }, { value: "moved", label: "Recently moved" }] : [])]} />
      {tab === "reported" && <ReportedCards />}
      {tab === "moved" && <RecentlyMoved />}
      {tab === "held" && <Held />}
      {tab === "review" && <Review owner={user?.role === "Owner"} />}
      {tab === "coverage" && <Coverage d={d} onStyle={(s) => { setStyle(s); setTab("boards"); }} />}
      {tab === "boards" && <Boards style={style} setStyle={setStyle} styles={d.styles.map((r) => r.style)} />}
      {(tab === "cutouts" || tab === "materials") && <Supply kind={tab} />}
    </div>
  );
}
