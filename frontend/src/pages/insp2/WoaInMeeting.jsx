import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { useOpenFamily } from "../p6/common";
import { Grid } from "../p6/Woa";
import { BoardGallery } from "../insp1/BoardGallery";
import { MOVERS, REPORTERS } from "../insp1/InspirationBoards";
import { CinemaPlayer } from "../../components/meeting/Cinema";

const TABS = [["rooms", "Shop by room"], ["categories", "Shop by category"], ["boards", "Inspiration boards"], ["films", "Inspiration & films"]];

function Films() {
  const [films, setFilms] = useState(null);
  const [open, setOpen] = useState(null);
  useEffect(() => { api.get("/films").then((r) => setFilms(r.data.films)).catch(() => setFilms([])); }, []);
  if (!films) return <div className="lg-skeleton h-64 rounded-[26px]" />;
  const f = films.find((x) => x.id === open);
  return <div className="space-y-5" data-testid="insp2-woa-films">
    {f && <CinemaPlayer film={f} testid="insp2-woa-film-player" />}
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">{films.map((x) => <button key={x.id} type="button" onClick={() => setOpen(x.id)} className={`overflow-hidden rounded-[22px] bg-white/60 text-left transition-transform duration-200 hover:-translate-y-0.5 ${open === x.id ? "ring-2 ring-ink" : ""}`} data-testid={`insp2-woa-film-${x.id}`}>
      <img src={x.thumbnail} alt={x.title} loading="lazy" className="aspect-video w-full object-cover" /><div className="line-clamp-2 p-3 text-sm text-ink">{x.title}</div></button>)}</div>
  </div>;
}

// INSP2 REQ-1408: World of Aesthetics inside the meeting with this family open; item pages open in a new tab so the meeting stays
export function WoaInMeeting({ role }) {
  const fam = useOpenFamily();
  const [tab, setTab] = useState("rooms");
  const [menu, setMenu] = useState(null);
  const [code, setCode] = useState("");
  useEffect(() => { api.get("/woa/menu").then((r) => setMenu(r.data)); }, []);
  const list = tab === "rooms" ? menu?.rooms : tab === "categories" ? menu?.categories : null;
  const keep = (e) => { const a = e.target.closest("a[href]"); if (a && a.getAttribute("href").startsWith("/woa/")) { e.preventDefault(); window.open(a.getAttribute("href"), "_blank", "noopener"); } };
  return <div className="space-y-5" data-testid="insp2-woa" onClickCapture={keep}>
    <div className="flex flex-wrap items-center gap-2">{TABS.map(([k, l]) => <button key={k} type="button" onClick={() => { setTab(k); setCode(""); }} data-testid={`insp2-woa-tab-${k}`}
      className={`rounded-full px-4 py-2 text-sm font-semibold transition-colors duration-200 ${tab === k ? "bg-ink text-paper" : "text-ink/65 hover:bg-white/60"}`}>{l}</button>)}
      <span className="ml-auto text-sm text-ink/60" data-testid="insp2-woa-family">{fam ? <>Hearts save to <b className="text-ink">{fam.name}</b></> : "No family open"}</span></div>
    {list && <div className="flex gap-2 overflow-x-auto pb-1" data-testid={`insp2-woa-${tab}-list`}>
      <button type="button" onClick={() => setCode("")} className={`shrink-0 rounded-full border px-3.5 py-1.5 text-sm ${!code ? "border-ink bg-ink text-paper" : "border-ink/15 bg-white/60"}`} data-testid={`insp2-woa-${tab}-all`}>All</button>
      {list.map((x) => <button key={x.code} type="button" onClick={() => setCode(x.code)} data-testid={`insp2-woa-${tab}-${x.code}`}
        className={`shrink-0 rounded-full border px-3.5 py-1.5 text-sm ${x.code === code ? "border-ink bg-ink text-paper" : "border-ink/15 bg-white/60"}`}>{x.name} <span className="opacity-50">{x.count}</span></button>)}</div>}
    {list && <Grid key={`${tab}-${code}`} params={code ? (tab === "rooms" ? { room: code } : { category: code }) : {}} roomCode={tab === "rooms" ? code || undefined : undefined} testid="insp2-woa-grid" />}
    {tab === "boards" && <BoardGallery fam={fam?.unit_id ? fam : null} canMove={MOVERS.includes(role)} canReport={REPORTERS.includes(role)} />}
    {tab === "films" && <Films />}
  </div>;
}
