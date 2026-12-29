import { useCallback, useEffect, useRef, useState } from "react";
import { jewelsOn } from "./JewelStore";
import { toast } from "sonner";
import { ArrowRightLeft, Download, Heart, Trash2 } from "lucide-react";
import { api, errMsg, errWithRef } from "../lib/api";
import { src, Viewer } from "./cards/Card";
import { SafeImg } from "../components/SafeImg";
import { PlanStrip, useRoomPlan } from "./RoomPlan";
import { DreamPanel } from "./dream/DreamPanel";
import { maskAmount } from "./notes/NumberedList";
import { ItemNote, NoteText } from "./notes/ItemNote";
import { askKeep, useNotes2 } from "./notes/notes2";
import { Badge, ConfirmControl, Versions, backKey, downloadVersion, pdfInMeeting, useHub } from "./ChooseHub";
import { HomeExtras } from "./home/HomeExtras";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuTrigger } from "../components/ui/dropdown-menu";
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from "../components/ui/alert-dialog";

// HRT1 — Heart: every heart of this family's flat, room by room (model / layout order) then Whole home. No prices.
const FAIL = "Couldn't save — try again";
const CHIP = { picked: ["♥", "bg-white/90 text-[#A2384B]"], default: ["Default", "bg-white/90 text-ink/70"], missing: ["Not chosen", "bg-[#A2384B] text-white"] };
const TAB = { pattern: "pattern", product: "specific", picture: "inspirational", poster: "inspirational", specific: "inspirational", starter: "inspirational", item: "woa" };

export function useHeart(sid) {
  const [d, setD] = useState(null);
  const load = useCallback(() => api.get(`/hrt1/${sid}/heart`).then((r) => setD(r.data)).catch((e) => setD({ error: errMsg(e) })), [sid]);
  useEffect(() => { load(); }, [load]);
  return { d, setD, load };
}

const pic = (it) => (it.asset_id ? src(`/api/media/${it.asset_id}/card`) : src(it.img));
const asCard = (it) => ({ key: it.key || it.id, title: it.title, asset_id: it.asset_id, img: it.asset_id ? `/api/media/${it.asset_id}/card` : it.img,
  ...(it.description ? { description: it.description } : {}), ...(it.credit ? { credit: it.credit } : {}) });  // DRM1: an upload's caption + "Your upload · tags"

const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;

function Actions({ it, t, a, tight }) {
  if (it.state !== "picked") return null;
  if (it.favourite) return <button type="button" onClick={a.items} className="min-h-[36px] text-xs font-semibold text-[#17628D]" data-testid={`${t}-manage`}>Manage in Items &amp; swaps</button>;
  if (it.legacy) return null;
  const to = a.targets.filter((r) => r.id !== it.room_id);
  const whole = a.whole.includes(it.kind) && it.room_id;
  const lbl = (w) => (tight ? <span className="sr-only">{w}</span> : w);
  return <span className="flex items-center gap-1">
    {(to.length > 0 || whole) && <DropdownMenu><DropdownMenuTrigger asChild><button type="button" className="inline-flex min-h-[36px] items-center gap-1 rounded-full px-2 text-xs font-semibold text-ink/70 hover:bg-ink/5" aria-label="Move" data-testid={`${t}-move`}><ArrowRightLeft className="h-3.5 w-3.5" />{lbl("Move")}</button></DropdownMenuTrigger>
      <DropdownMenuContent className="glass max-h-72 overflow-y-auto rounded-2xl" data-testid={`${t}-move-menu`}><DropdownMenuLabel className="text-xs text-ink/50">Move to</DropdownMenuLabel>
        {to.map((r) => <DropdownMenuItem key={r.id} onSelect={() => a.move(it, r)} data-testid={`${t}-move-to-${r.id}`}>{r.name}</DropdownMenuItem>)}
        {whole && <DropdownMenuItem onSelect={() => a.move(it, { id: null, name: "Whole home" })} data-testid={`${t}-move-to-whole`}>Whole home</DropdownMenuItem>}
      </DropdownMenuContent></DropdownMenu>}
    <button type="button" disabled={it.locked} title={it.locked ? "This heart is also in the family's book — change it in Inspiration" : "Remove"} onClick={() => a.remove(it)}
      className="inline-flex min-h-[36px] items-center gap-1 rounded-full px-2 text-xs font-semibold text-ink/70 hover:bg-ink/5 disabled:opacity-35" aria-label="Remove" data-testid={`${t}-remove`}><Trash2 className="h-3.5 w-3.5" />{lbl("Remove")}</button></span>;
}

function Tile({ it, name, t, a, onOpen, go }) {
  const [chip, cls] = CHIP[it.state] || CHIP.picked;
  const img = it.state !== "missing" && pic(it);
  return <figure className="w-full min-w-0" data-testid={t}>
    <button type="button" disabled={!img} onClick={onOpen} className="relative block aspect-[4/3] w-full overflow-hidden rounded-2xl bg-[#EFE9E0]" data-testid={`${t}-open`}>
      {img ? <SafeImg src={img} alt={it.title} title={it.title} className="h-full w-full object-contain p-1.5" /> : <span className="grid h-full place-items-center text-xs text-ink/40">Nothing yet</span>}
      <span className={`absolute left-2 top-2 rounded-full px-2.5 py-0.5 text-[11px] font-semibold shadow-sm ${it.legacy ? "bg-white/90 text-ink/65" : cls}`} data-testid={`${t}-chip`}>{it.legacy ? "Earlier pick" : chip}</span></button>
    <figcaption className="mt-1.5 space-y-0.5">
      <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-ink/40">{name}</p>
      <p className="line-clamp-1 text-sm font-medium text-ink" data-testid={`${t}-title`}>{it.state === "missing" ? "Not chosen" : it.title}</p>
      {it.key && it.state !== "missing" && <NoteText k={it.key} className="line-clamp-3 text-xs text-ink/70" testid={`${t}-note-text`} />}
      <div className="flex flex-wrap items-center gap-1">
        {go && <button type="button" onClick={go} className="min-h-[36px] pr-2 text-xs font-semibold text-[#17628D] underline-offset-4 hover:underline" data-testid={`${t}-${it.state === "missing" ? "choose" : "change"}`}>{it.state === "missing" ? "Choose" : "Change"}</button>}
        <Actions it={it} t={t} a={a} tight={!!go} />{it.home && <HomeExtras it={it} t={t} a={a} />}{it.key && it.state !== "missing" && <ItemNote c={{ key: it.key, title: it.title, hearted: true }} room={it.room_id || undefined} variant="inline" testid={`${t}-note`} />}</div>
    </figcaption></figure>;
}

function HomeStepNotes({ sid, room }) {  // HOME H4 REQ-3098: notes made on the Home step, under the room they were filed for
  const pts = useNotes2(sid)?.steps?.[`homesite|${room}`]?.points || [];
  if (!pts.length) return null;
  return <div className="rounded-2xl bg-[#F4E3C7]/50 px-4 py-3 text-sm text-ink" data-testid={`heart-room-${room}-home-notes`}><div className="eyebrow mb-1">Notes on Home</div>
    <ol className="list-decimal space-y-0.5 pl-5">{pts.map((x, i) => <li key={i}>{x}</li>)}</ol></div>;
}

function Room({ sp, a, vv, plan }) {
  const rid = sp.id || "whole";
  const t = (k) => `heart-${rid}-${k}`;
  const rows = sp.id ? [
    ...sp.looks.map((it) => [it, "Look"]),
    ...(sp.pattern ? [[sp.pattern, "Pattern", () => a.go("pattern", sp.id)]] : []), ...sp.patterns.map((it) => [it, "Pattern"]),
    ...sp.categories.flatMap((c) => (c.items.length ? c.items : [{ state: "missing", title: c.name, id: null }]).map((it, i) => [it, c.name, i === 0 && (() => a.go("specific", sp.id, c.id))])),
    ...sp.products.map((it) => [it, it.label || "Product"]), ...sp.picks.map((it) => [it, it.label || "Inspiration"]),
    ...(sp.jewels || []).map((it) => [it, "Home Jewels"]), ...(sp.homes || []).map((it) => [it, "Home design"]),
  ] : sp.items.map((it) => [it, it.label === "Whole home" ? "Whole home" : it.label || "Whole home"]);
  const list = rows.filter(([it]) => it.state !== "missing" && pic(it)).map(([it]) => it);
  return <section id={`heart-room-${sp.id || "whole"}`} data-room={sp.id || "whole"} className="heart-room scroll-mt-28 space-y-3" data-testid={`heart-room-${sp.id || "whole"}`}>
    <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1"><h3 className="font-serif text-2xl text-ink sm:text-3xl">{sp.name}</h3>
      <span className="text-sm font-semibold text-[#A2384B]" data-testid={`heart-room-${rid}-count`}>{sp.n} ♥</span>
      {vv && sp.to_choose > 0 && <span className="text-sm text-ink/60" data-testid={`heart-room-${sp.id}-to-choose`}>{sp.to_choose} to choose</span>}
      {sp.size && <span className="ml-auto text-xs text-ink/45">{sp.size}</span>}
      {sp.id && a.jewels && <button type="button" onClick={() => a.jewels(sp.id)} className={`${sp.size ? "" : "ml-auto "}min-h-[36px] text-sm font-semibold text-[#17628D] underline-offset-4 hover:underline`} data-testid={`heart-room-${sp.id}-jewels`}>See Home Jewels for {sp.name}</button>}</div>
    {rows.length ? <div className="grid grid-cols-2 gap-x-3 gap-y-4 sm:grid-cols-4 lg:grid-cols-6">
      {rows.map(([it, name, go], i) => <Tile key={`${it.id || it.key || name}${i}`} it={it} name={name} t={t(i)} a={a} go={vv ? go : null} onOpen={() => a.open(list, list.indexOf(it))} />)}</div>
      : <p className="text-sm text-ink/45" data-testid={`heart-room-${rid}-empty`}>Nothing hearted here yet</p>}
    {sp.id && a.sid && <HomeStepNotes sid={a.sid} room={sp.id} />}
    {plan && <PlanStrip room={plan.rooms.find((r) => r.id === sp.id)} sid={a.sid} setPlan={plan.set} />}
  </section>;
}

function useRoomInView(d, onRoom) {
  const last = useRef(null);
  useEffect(() => {  // TV follows the room in view (≤ 2 s)
    if (!d?.rooms || !onRoom) return undefined;
    const io = new IntersectionObserver((es) => {
      const e = es.filter((x) => x.isIntersecting).sort((x, y) => x.boundingClientRect.top - y.boundingClientRect.top)[0];
      const id = e?.target.dataset.room;
      if (id && id !== last.current) { last.current = id; onRoom(id); }
    }, { rootMargin: "-25% 0px -60% 0px" });
    document.querySelectorAll(".heart-room").forEach((el) => io.observe(el));
    return () => io.disconnect();
  }, [d, onRoom]);
}


function VvTools({ sid, hub, load, onConfirmed }) {
  const [pdf, setPdf] = useState(false);
  useEffect(() => { pdfInMeeting().then(setPdf); }, []);
  const ok = hub && !hub.error && !hub.no_flat;
  return <div className="flex flex-wrap items-center gap-2">{ok && pdf && <Versions sid={sid} d={hub} />}
    {ok && pdf && hub.version && <button type="button" onClick={() => downloadVersion(sid, hub.version.n).catch(() => toast.error("Couldn't download — try again"))} className="inline-flex min-h-[44px] items-center gap-2 rounded-full border border-ink/20 px-4 text-sm font-semibold text-ink" data-testid="hub-download"><Download className="h-4 w-4" />Download book (PDF)</button>}
    <ConfirmControl sid={sid} hub={hub} load={load} onConfirmed={onConfirmed} testid="hub-confirm" /></div>;  // CONF2: never hidden, never silently disabled
}

export function HeartHub({ sid, patch, onRoom, onItems, older }) {
  const { d, setD, load } = useHeart(sid);
  const vvHub = useHub(sid);
  const hub = vvHub.d;
  const rp = useRoomPlan(sid, d);
  const [ask, setAsk] = useState(null);
  const [view, setView] = useState(null);
  useRoomInView(d, onRoom);
  const [jw, setJw] = useState(false);
  useEffect(() => { jewelsOn().then(setJw); }, []);
  useEffect(() => {  // "Back to Heart": the same room and scroll position
    const b = d?.rooms && JSON.parse(sessionStorage.getItem(backKey(sid)) || "null");
    if (!b) return;
    sessionStorage.removeItem(backKey(sid));
    requestAnimationFrame(() => { if (b.y != null) window.scrollTo({ top: b.y }); else document.getElementById(`heart-room-${b.space}`)?.scrollIntoView({ block: "start" }); });
  }, [d?.rooms, sid]);
  if (!d) return <div className="mt-8 space-y-4" data-testid="heart-loading">{[0, 1, 2].map((i) => <div key={i} className="h-40 animate-pulse rounded-3xl bg-paper-2" />)}</div>;
  if (d.error) return <div className="mt-8 flex flex-wrap items-center gap-3" data-testid="heart-error"><p className="text-sm text-ink/60">{d.error}</p>
    <button type="button" onClick={load} className="min-h-[44px] rounded-full border border-ink/25 px-4 text-sm font-semibold" data-testid="heart-error-retry">Retry</button></div>;
  const after = (r, msg) => {
    setD(r.data); vvHub.load();
    toast.success(msg, { duration: 10000, action: { label: "Undo", onClick: () => api.post(`/hrt1/${sid}/undo`, { undo_id: r.data.undo_id }).then((x) => { setD(x.data); vvHub.load(); toast.success("Undone"); }).catch((e) => toast.error(errMsg(e) || FAIL)) } });
  };
  const a = {
    sid, targets: d.targets, whole: d.kinds_whole || [], items: onItems,
    openHome: (link) => patch?.({ chapter: "home", focus: { home_link: link } }),  // HOME REQ-3067
    jewels: jw ? (room) => patch({ chapter: "jewels", focus: { jewel_room: room } }) : null,  // HJ3
    go: (sub, space, cat) => { sessionStorage.setItem(backKey(sid), JSON.stringify({ space, cat, y: window.scrollY })); patch({ chapter: "inspiration", sub, focus: { p3_space: space, p3_cat: cat || null } }); },
    open: (list, i) => { if (i < 0) return; setView({ list: list.map(asCard), i }); patch({ viewer: { asset_id: list[i].asset_id, caption: list[i].description || list[i].title, key: list[i].key } }); },
    remove: async (it) => { try { after(await api.post(`/hrt1/${sid}/remove`, { id: it.id }), `Removed ${it.title}`); if (it.key) askKeep(sid, it.key); } catch (e) { toast.error(e?.response?.status === 409 ? errMsg(e) : FAIL); } },
    move: async (it, to, replace = false) => {
      try { after(await api.post(`/hrt1/${sid}/move`, { id: it.id, room_id: to.id, replace }), `Moved to ${to.name}`); } catch (e) {
        if (e?.response?.status === 409 && !replace) setAsk({ it, to, q: errMsg(e) }); else toast.error(FAIL);
      }
    },
  };
  const done = (data) => { vvHub.setD(data); patch?.({ chapter: "review" }); };
  return <main className="mt-8 space-y-10" data-testid="heart-hub">
    <header className="flex flex-wrap items-end justify-between gap-4">
      <div className="space-y-2"><div className="flex flex-wrap items-center gap-2"><h2 className="flex items-center gap-3 font-serif text-4xl text-ink sm:text-5xl" data-testid="heart-heading"><Heart className="h-8 w-8 text-[#A2384B]" fill="#A2384B" />Heart</h2>{(hub?.vv || hub?.older) && <Badge v={hub.version} />}</div>
        <p className="text-sm text-ink/65" data-testid="heart-top">{plural(d.n, "heart")}{d.vv ? ` · ${d.to_choose} to choose` : ""}</p></div>
      <VvTools sid={sid} hub={hub} load={vvHub.load} onConfirmed={done} />
    </header>
    {older}
    {!d.n && <p className="rounded-3xl border border-dashed border-ink/15 px-6 py-8 text-center text-ink/60" data-testid="heart-empty">No hearts yet — tap ♥ on anything you love</p>}
    {d.rooms.filter((sp) => d.vv || sp.n).map((sp) => <Room key={sp.id} sp={sp} a={a} vv={d.vv} plan={rp.plan && { ...rp.plan, set: (x) => { rp.setPlan(x); vvHub.load(); } }} />)}
    {!d.vv && d.rooms.some((sp) => !sp.n) && <p className="text-sm text-ink/50" data-testid="heart-empty-rooms">Nothing hearted yet in {d.rooms.filter((sp) => !sp.n).map((sp) => sp.name).join(", ")}</p>}
    {(d.whole.items.length > 0 || d.n === 0) && <Room sp={d.whole} a={a} vv={d.vv} />}
    <DreamPanel sid={sid} onChanged={() => { load(); rp.load(); vvHub.load(); }}
      onOpen={(u, all) => { const pics = all.filter((x) => x.asset_id); a.open(pics.map((x) => ({ key: `drm1:${x.id}`, asset_id: x.asset_id, title: [x.kind === "vibe" ? "Vibe" : x.category_label, x.room].filter(Boolean).join(" · "),
        description: maskAmount(x.caption), credit: ["Your upload", ...(x.tags || []).map(maskAmount)].join(" · ") })), pics.findIndex((x) => x.id === u.id)); }}
      onPages={(u, pages) => a.open(pages.map((x) => ({ key: `drm1:${u.id}:p${x.page}`, asset_id: x.asset_id, title: `Page ${x.page}`, description: maskAmount(x.title), credit: ["Your upload", ...(u.tags || []).map(maskAmount)].join(" · ") })), 0)} />
    <div className="flex justify-end"><ConfirmControl sid={sid} hub={hub} load={vvHub.load} onConfirmed={done} size="lg" testid="hub-confirm-bottom" /></div>
    {view && <Viewer list={view.list} index={view.i} onIndex={(i) => { setView((v) => ({ ...v, i })); patch({ viewer: { asset_id: view.list[i].asset_id, caption: view.list[i].title, key: view.list[i].key } }); }}
      onClose={() => { setView(null); patch({ viewer: {} }); }} chipOf={() => null} />}
    <AlertDialog open={!!ask} onOpenChange={(o) => !o && setAsk(null)}>
      <AlertDialogContent data-testid="heart-replace-dialog"><AlertDialogHeader><AlertDialogTitle>{ask?.q}</AlertDialogTitle>
        <AlertDialogDescription>{ask && `${ask.it.title} moves to ${ask.to.name}; the current pick there leaves (Undo for 10 s).`}</AlertDialogDescription></AlertDialogHeader>
        <AlertDialogFooter><AlertDialogCancel data-testid="heart-replace-cancel">Cancel</AlertDialogCancel>
          <AlertDialogAction onClick={() => { const x = ask; setAsk(null); a.move(x.it, x.to, true); }} data-testid="heart-replace-confirm">Replace</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
  </main>;
}

// Older families: Heart on top, "Items & swaps" opens the existing Customise chapter exactly as before (never both written together)
export function HeartTabs({ tab, onTab }) {
  return <div className="mt-6 inline-flex rounded-full bg-white/60 p-1 shadow-sm" role="tablist" data-testid="heart-tabs">
    {[["hub", "Heart"], ["items", "Items & swaps"]].map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={tab === k} onClick={() => onTab(k)}
      className={`min-h-[44px] rounded-full px-5 text-sm font-semibold transition-colors ${tab === k ? "bg-ink text-white" : "text-ink/70 hover:text-ink"}`} data-testid={`heart-tab-${k}`}>{l}</button>)}</div>;
}
