import { useCallback, useEffect, useRef, useState } from "react";
import { BrandMark } from "../../components/BrandLogo";
import { useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";
import { Images, X } from "lucide-react";
import { useArea } from "../../lib/lg";
import { api, errMsg } from "../../lib/api";
import { PrimaryButton, QuietButton, Segmented } from "../../components/glass";
import { ChapterBar } from "../../components/meeting/ChapterBar";
import { StaffMenu } from "../../components/meeting/StaffMenu";
import { CHAPTERS, Stage } from "./Stage";
import { Welcome } from "../../present2/Welcome";
import { HomeDetails } from "../../present2/HomeDetails";
import { InDesignShell } from "../../present2/InDesignShell";
import { useViewer } from "../../components/viewer/Viewer";
import CustomiseChapter from "../p6/CustomiseChapter";
import { openFamily } from "../p6/common";
import ColoursChapter from "../p7/ColoursChapter";
import { SummaryNotes } from "../../present2/notes/SummaryNotes";
import { DreamPanel } from "../../present2/dream/DreamPanel";
import BookChapter from "../book1/BookChapter";
import { HeartHub, HeartTabs } from "../../present2/HeartHub";
import { OlderVersion, VvSummary } from "../../present2/VvSummary";
import { NoFlatConfirm, usePdfOn } from "../../present2/ChooseHub";
import { NotesScope } from "../../present2/notes/notes2";
import { NotesButton } from "../../present2/notes/NotesButton";
import { StepNotesSummary } from "../../present2/notes/StepNotesSummary";
import { YourChoices } from "../../present2/BookDraft";
import { useAuth } from "../../lib/auth";
import YourFlat, { LinkFlat } from "./YourFlat";
import { InspirationShell } from "../../present2/InspirationShell";
import { loadPicks, PicksStrip } from "../../present2/PicksStrip";
import { JewelStore, jewelsOn } from "../../present2/JewelStore";
import { leaveMeeting, useLeaveGuard } from "../../present2/backstack";
import { HomeStage, NoHome } from "../../present2/home/HomeStage";

function Untyped({ sid, k }) {
  return <main className="mt-8" data-testid={`chapter-${k}-vv`}><PicksStrip sid={sid} testid={`p3-picks-${k}`} />
    <p className="mt-6 text-sm text-ink/55" data-testid={`chapter-${k}-vv-note`}>Your picks are saved above. The full {k === "summary" ? "book" : "list"} for this home is coming soon.</p></main>;
}

const MID = "(min-width: 1024px) and (max-width: 1279.98px)";
function useMid() {  // a 1024 tablet / small laptop: the chapter tabs fit the header's single row
  const [m, setM] = useState(() => window.matchMedia(MID).matches);
  useEffect(() => { const q = window.matchMedia(MID); const f = () => setM(q.matches); q.addEventListener("change", f); return () => q.removeEventListener("change", f); }, []);
  return m;
}

const ROOM_WISE = new Set(["home", "homesite", "pattern", "specific", "inspirational", "woa", "products", "jewels", "heart"]);  // NOTE2 REQ-2792
const INSP = { pattern: "pattern", specific: "specific", inspirational: "inspirational", woa: "woa" };
const noteStep = (s) => ({ flat: "home", home: "homesite", indesign: !s.sub || s.sub === "vibeboard" ? "vibe" : "indesign", inspiration: INSP[s.sub] || "pattern", jewels: "jewels",
  customise: s.sub === "items" ? "products" : "heart", review: "summary", moodboards: "colours" })[s.chapter] || null;  // NOTE2: the step a note files under (Welcome has none)

export default function Present({ vv } = {}) {
  useArea("present");
  const { sid } = useParams();
  const nav = useNavigate();
  const [s, setS] = useState(null);
  const [asking, setAsking] = useState(false);
  useLeaveGuard(() => setAsking(true));  // LIVE2 REQ-2647: back at a chapter's top level asks first
  const pdfOn = usePdfOn();  // MEET3: the book chapter only while "PDF in meeting" is on
  const [f, setF] = useState(null);
  const [film, setFilm] = useState(undefined);
  const [p2Walk, setP2Walk] = useState(false);
  const [tv, setTv] = useState(null);
  const [end, setEnd] = useState(null);
  const [tones, setTones] = useState(null);
  const { user } = useAuth();
  const famId = useRef(null);
  const [compact, setCompact] = useState(false);
  const [back, setBack] = useState(null);  // INSP2: the chapter staff jumped from with the top-bar Inspiration button
  const lastFocus = useRef({});
  const tvQ = useRef({ busy: false, next: null });
  const mid = useMid();
  const [jw, setJw] = useState(false);  // HJ3: the Home Jewels chapter (approved jewels + Owner setting)
  useEffect(() => { jewelsOn().then(setJw); }, []);
  const [hm, setHm] = useState(undefined);  // HOME H1: the flat model's Home site + the "InDesign in meeting" switch
  useEffect(() => { api.get(`/home1/meetings/${sid}`).then((r) => setHm(r.data)).catch(() => setHm({ home: null, indesign: false })); }, [sid, s?.unit_id]);
  useEffect(() => {  // HJ3: "<Room> is complete" toast after any family heart action
    const id = api.interceptors.response.use((r) => { if (r.data?.complete?.message) toast.success(r.data.complete.message, { id: `complete-${r.data.complete.room_id}`, duration: 6000 }); return r; });
    return () => api.interceptors.response.eject(id);
  }, []);
  useEffect(() => {  // PRES1: on phones the header folds to the chapter bar while scrolling, so the cards stay visible
    const on = () => setCompact(window.innerWidth < 768 && window.scrollY > 60);
    window.addEventListener("scroll", on, { passive: true }); window.addEventListener("resize", on);
    return () => { window.removeEventListener("scroll", on); window.removeEventListener("resize", on); };
  }, []);
  const loadFam = useCallback((id) => api.get(`/families/${id}`, { params: { meeting: true } }).then((r) => { if (r.data.project_scope && !vv) { nav(`/vv/meet/${sid}${window.location.search}`, { replace: true }); return; } setF(r.data); openFamily.set({ id: r.data.id, name: r.data.name, unit_id: r.data.flats[0]?.unit_id }); }), [vv, sid, nav]);
  useEffect(() => {
    api.get(`/present/${sid}`).then((r) => { if (r.data.ended_at) { toast.message("This meeting has ended", { id: "meeting-ended" }); nav(vv ? vv.profile : `/families/${r.data.family_id}`, { replace: true }); return; } setS(r.data); famId.current = r.data.family_id; loadFam(r.data.family_id); }).catch((e) => toast.error(errMsg(e)));
    api.get("/films").then((r) => setFilm(r.data.films.find((x) => x.welcome) || null));
  }, [sid, loadFam, nav]);  // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!tv || tv.paired) return undefined;
    const t = setInterval(() => api.get(`/present/${sid}`).then((r) => { if (r.data.tv_paired_at && r.data.tv_paired_at !== tv.before) setTv((x) => x && { ...x, paired: true }); }).catch(() => {}), 2000);
    return () => clearInterval(t);
  }, [tv, sid]);
  const { setMirror } = useViewer();
  const [picksIn, setPicksIn] = useState(false);
  useEffect(() => { setPicksIn(false); loadPicks(sid).finally(() => setPicksIn(true)); }, [sid]);  // INSP5: picks ready before the chapter paints (no layout shift)
  useEffect(() => {  // HRT1 REQ-2180: /present/<sid>?chapter=customise (and any chapter key) still opens that chapter
    const q = new URLSearchParams(window.location.search).get("chapter");
    if (s && q && q !== s.chapter && CHAPTERS.some((c) => c.key === q)) patch({ chapter: q });  // REQ-3076: at once, and a slower refresh can't put the old chapter back
  }, [s?.id]);  // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { setMirror((v) => api.patch(`/present/${sid}`, { viewer: v || {} }).catch(() => {})); return () => setMirror(null); }, [sid, setMirror]);
  useEffect(() => { const f = () => api.get(`/present/${sid}`).then((r) => setS((x) => (live.current && x ? { ...r.data, chapter: x.chapter } : r.data))).catch(() => {}); window.addEventListener("vv-present-refresh", f); return () => window.removeEventListener("vv-present-refresh", f); }, [sid]);
  const focus = (fc) => { lastFocus.current = fc || {}; return api.patch(`/present/${sid}`, { focus: fc }).catch(() => {}); };
  const heartRoom = (id) => focus({ heart_room: id });  // HRT1: the TV follows the room in view
  const bookFocus = (n) => { const { book_draft: _d, ...rest } = lastFocus.current || {}; lastFocus.current = rest; return api.patch(`/present/${sid}`, { focus: { ...rest, book_page: n || null } }).catch(() => {}); };  // BOOK2: a version page is never the draft  // BOOK1: the TV mirrors the open spread
  const inspFocus = (code) => api.patch(`/present/${sid}`, { focus: { ...lastFocus.current, insp_board: code || null } }).catch(() => {});  // INSP1: the TV mirrors the opened board
  const live = useRef(null);  // POOL1 (a): the chapter the staff just picked, before the PATCH answers
  const patch = async (body) => { if (body.focus) lastFocus.current = body.focus; if (body.chapter) { live.current = body.chapter; setS((x) => ({ ...x, chapter: body.chapter, ...(body.sub !== undefined && { sub: body.sub }), ...(body.focus && { focus: body.focus }) })); } try {  // HRT1: sub + focus open with the chapter (deep links)  // REL1: the chapter opens at once; the PATCH confirms
    const d = (await api.patch(`/present/${sid}`, body)).data; if (!body.chapter || d.chapter === live.current) live.current = null; setS(d); } catch (e) { live.current = null; toast.error(errMsg(e)); } };
  if (!s || !f || film === undefined || hm === undefined) return <div className="flex min-h-screen items-center justify-center"><div className="pearl h-16 w-16 animate-pulse rounded-full" /></div>;
  const flat = f.flats.find((x) => x.unit_id === s.unit_id) || f.flats[0] || (s.unit_id ? { unit_id: s.unit_id, rooms: [] } : null);  // CONF2: a meeting linked to a flat the family record doesn't list (VV / imported) still gets Heart + Summary
  const typed = flat?.flat_type ? flat : null;  // VV flats have no flat type: Choose items / Summary show the picks, never an error
  const untyped = flat && !flat.flat_type;
  const reloadAll = () => { loadFam(f.id); api.get(`/present/${sid}`).then((r) => setS(r.data)).catch(() => {}); };
  const state = { chapter: s.chapter, family: f.name, guest: !!f.guest, welcome_film: film,
    flat: flat && { label: flat.label, project: flat.project?.name, flat_type: flat.flat_type }, rooms: (flat?.rooms || []).filter((r) => r.scope !== "out") };
  const chapters = CHAPTERS.filter((c) => (c.key !== "jewels" || jw || s.chapter === "jewels") && (c.key !== "indesign" || hm.indesign || s.chapter === "indesign")
    && (c.key !== "home" || (hm.home && flat) || s.chapter === "home"));
  const idx = chapters.findIndex((c) => c.key === s.chapter);
  const homePage = s.chapter === "home" && !!hm.home && !!flat;  // HOME (Owner feedback #3): Home keeps the meeting chrome; its stage fills the rest of the screen
  const tvHome = (st) => { const q = tvQ.current; q.space = st.space?.id || null; q.next = { link: st.link, space: st.space?.name || null, title: st.title || null };  // HOME H4 REQ-3094: the TV follows; one PUT in flight, the latest design wins
    if (q.busy) return; const send = () => { const b = q.next; q.next = null; if (!b) { q.busy = false; return; } q.busy = true; api.put(`/home4/${sid}/tv-state`, b).catch(() => {}).finally(send); }; send(); };
  const goChapter = (c) => { setBack(null); if (s.chapter === "inspiration") inspFocus(null); if (s.chapter === "review") bookFocus(null); patch({ chapter: c }); };
  const room = async (r, scope) => { try { const before = r.scope; setF((await api.patch(`/families/${f.id}/rooms`, { unit_id: flat.unit_id, room_id: r.room_id, scope })).data);
    toast.success(`${r.name}: ${scope === "deferred" ? "later" : "in scope"}`, { action: { label: "Undo", onClick: () => api.patch(`/families/${f.id}/rooms`, { unit_id: flat.unit_id, room_id: r.room_id, scope: before }).then((x) => setF(x.data)) } }); } catch (e) { toast.error(errMsg(e)); } };
  const showTv = async () => { try { const before = (await api.get(`/present/${sid}`)).data.tv_paired_at; setTv({ ...(await api.post(`/present/${sid}/tv`)).data, before }); } catch (e) { toast.error(errMsg(e)); } };
  const finish = async () => { try { setEnd((await api.post(`/present/${sid}/end`)).data); } catch (e) { toast.error(errMsg(e)); } };
  const next = chapters[idx + 1];
  const step = noteStep(s);
  const noteRoom = () => { const fc = { ...s.focus, ...lastFocus.current };  // NOTE2: the room of the CURRENT step, read when Notes is tapped (focus changes don't re-render)
    if (step === "homesite") return (hm.home?.matches || {})[tvQ.current.space] || null;  // HOME H4 REQ-3098: the current site space's matched flat space
    return (step === "jewels" ? fc.jewel_room : ["heart", "products"].includes(step) ? fc.heart_room : INSP[step] ? fc.p3_space : null) || null; };
  const wrapWelcome = (node) => (s?.chapter === "welcome" && !s.phone_only ? <Welcome sid={sid} s={s} patch={patch} onNext={() => patch({ chapter: "flat" })} fallback={node} /> : node);  // PRE1
  return (
    <NotesScope sid={sid} step={step} room={noteRoom}>
    <div className={homePage ? "px-5 pt-5 lg:px-10" : "min-h-screen px-5 py-5 lg:px-10"} data-testid="present-mode" data-home-page={homePage ? "true" : "false"}>
      {next && <link rel="prefetch" href={film?.thumbnail || "/"} />}
      <header className={`glass sticky top-3 z-20 flex flex-wrap items-center gap-2 rounded-[28px] px-2.5 py-1.5 sm:gap-3 sm:px-3 sm:py-2 transition-[padding] duration-300 lg:rounded-full ${compact ? "!py-1.5" : ""}`} data-testid="present-header" data-compact={compact ? "true" : "false"}>
        <BrandMark className="h-9 w-9" testid="present-brand-mark" />
        <ChapterBar value={s.chapter} onChange={goChapter} chapters={chapters} compact={mid} className={mid ? "" : "min-w-0 basis-full xl:basis-auto xl:flex-1"} />  {/* IND2: own row below 1024; HOME #3 fix 2: one row (icon + label tabs) at 1024–1279 on every chapter */}
        <span className="ml-auto flex items-center gap-2">{step && !homePage && <NotesButton sid={sid} step={step} room={noteRoom} roomWise={ROOM_WISE.has(step)} />}<QuietButton onClick={() => { const cur = live.current || s.chapter; if (cur !== "inspiration") { setBack(cur); patch({ chapter: "inspiration" }); } }} className="max-sm:min-h-[40px] max-sm:px-3" data-testid="present-inspiration-btn"><Images className="h-4 w-4" /><span className="max-sm:sr-only lg:max-xl:sr-only">Inspiration</span></QuietButton>
        <StaffMenu s={s} fid={f.id} unitId={flat?.unit_id} patch={patch} showTv={showTv} staff={["Owner", "Designer"].includes(user?.role)} />
        <PrimaryButton onClick={finish} className="whitespace-nowrap max-sm:min-h-[40px] max-sm:px-4" data-testid="end-meeting-btn">End meeting</PrimaryButton></span>
      </header>
      {tv?.paired && !homePage && <div className="pearl fixed bottom-6 left-6 z-30 flex items-center gap-3 rounded-full py-1.5 pl-4 pr-1.5 text-sm font-semibold" data-testid="tv-connected-pill">TV connected
        <QuietButton onClick={() => api.post(`/present/${sid}/tv/end`).then(() => { setTv(null); toast.success("TV session ended"); })} data-testid="end-tv-btn-pill">End TV session</QuietButton></div>}
      {tv && !tv.paired && <div className="pearl fixed bottom-6 left-6 z-30 w-80 space-y-2 rounded-[26px] p-5" data-testid="tv-code-card"><div className="flex items-center justify-between"><span className="eyebrow">On the TV open /tv and enter</span><button type="button" onClick={() => setTv(null)} aria-label="Close"><X className="h-4 w-4" /></button></div>
        <div className="font-serif text-5xl tracking-[0.2em] text-ink" data-testid="tv-code">{tv.code}</div><p className="text-xs text-ink/55">Valid for {tv.minutes} minutes.</p>
        <QuietButton onClick={() => api.post(`/present/${sid}/tv/end`).then(() => { setTv(null); toast.success("TV session ended"); })} data-testid="end-tv-btn">End TV session</QuietButton></div>}
      {s.chapter === "inspiration" && untyped && !picksIn && <div className="mx-auto mt-8 h-64 max-w-[1500px] animate-pulse rounded-3xl bg-paper-2" data-testid="p3-picks-wait" />}
      {s.chapter === "inspiration" && (picksIn || !untyped) && <main className="mx-auto mt-8 max-w-[1500px]">{untyped && <PicksStrip sid={sid} testid="p3-picks-inspiration" />}<InspirationShell init={{ sub: s.sub, space: s.focus?.p3_space, room: s.focus?.p3_room, cat: s.focus?.p3_cat }} patch={patch} fam={{ id: f.id, name: f.name, unit_id: flat?.unit_id }} flatRooms={(flat?.rooms || []).filter((r) => r.scope !== "out")} role={user?.role} sid={sid} onViewing={inspFocus}
        back={back && back !== "inspiration" ? { title: CHAPTERS.find((c) => c.key === back)?.title, onBack: () => { inspFocus(null); patch({ chapter: back }); setBack(null); } } : null} /></main>}
      {s.chapter === "indesign" && <InDesignShell sid={sid} patch={patch} sub={s.sub} onSub={(k) => patch({ sub: k })} flat={flat} fid={f.id} unitId={flat?.unit_id} showPrices={s.show_prices} onFocus={focus} onFilm={(st) => api.post(`/present/${sid}/film`, st).catch(() => {})} />}
      {!flat && ["customise", "moodboards", "review"].includes(s.chapter) && <main className="mx-auto mt-10 max-w-2xl space-y-4" data-testid={`chapter-${s.chapter}-no-flat`}>
        <h1 className="font-serif text-5xl text-ink">{CHAPTERS.find((c) => c.key === s.chapter)?.title}</h1>
        <p className="text-lg text-ink/65">This chapter builds on the family's flat. Bring it from our records and everything chosen so far stays.</p>
        <div id="link-flat-gate"><LinkFlat sid={sid} hasFlat={false} onLinked={reloadAll} /></div>
        {s.chapter !== "moodboards" && <NoFlatConfirm sid={sid} chapter={s.chapter} />}</main>}
      {s.chapter === "home" && !(hm.home && flat) && <NoHome />}
      {hm.home && flat && <HomeStage key={hm.home.url} home={hm.home} sid={sid} openLink={s.focus?.home_link} onState={tvHome} active={homePage}
        tail={step ? <NotesButton sid={sid} step={step} room={noteRoom} roomWise={ROOM_WISE.has(step)} /> : null} />}
      {s.chapter === "jewels" && <JewelStore sid={sid} patch={patch} initRoom={s.focus?.jewel_room} onFocus={focus} />}
      {untyped && s.chapter === "customise" && <HeartHub sid={sid} patch={patch} onRoom={heartRoom} />}
      {typed && s.chapter === "customise" && <HeartTabs tab={s.sub === "items" ? "items" : "hub"} onTab={(k) => patch({ sub: k })} />}
      {typed && s.chapter === "customise" && s.sub !== "items" && <HeartHub sid={sid} patch={patch} onRoom={heartRoom} onItems={() => patch({ sub: "items" })} />}
      {typed && s.chapter === "customise" && s.sub === "items" && <main className="mt-8"><PicksStrip sid={sid} testid="p3-picks-customise" /><CustomiseChapter fid={f.id} unitId={flat?.unit_id} onFocus={focus} tones={tones} clearTones={() => setTones(null)} goInDesign={() => patch({ chapter: "indesign" })} onItem={(k) => window.open(`/woa/item/${encodeURIComponent(k)}`, "_blank")} /></main>}
      {typed && s.chapter === "moodboards" && <main className="mt-8"><ColoursChapter fid={f.id} unitId={flat?.unit_id} onFocus={focus} /></main>}
      {untyped && s.chapter === "review" && <VvSummary sid={sid} onPage={bookFocus} onDraftPage={(n) => (n ? focus({ book_page: n, book_draft: true }) : focus(null))} fid={f.id} unitId={flat?.unit_id} family={f.family?.name} fallback={<Untyped sid={sid} k="summary" />} />}
      {typed && s.chapter === "review" && <main className="mt-8"><OlderVersion sid={sid} onPage={bookFocus} /><PicksStrip sid={sid} testid="p3-picks-summary" /><div className="mt-8"><YourChoices sid={sid} /></div>{pdfOn && <BookChapter fid={f.id} unitId={flat?.unit_id} onPage={bookFocus} listProps={{ showPrices: s.show_prices, isOwner: ["Owner", "Estimator"].includes(user?.role) }} />}</main>}
      {s.chapter === "review" && sid && flat && <div className="mx-auto mt-10 max-w-[1180px] space-y-6"><DreamPanel sid={sid} /><StepNotesSummary sid={sid} /><SummaryNotes sid={sid} /></div>}
      {s.chapter === "flat" && <main className="mt-8"><HomeDetails sid={sid} s={s} patch={patch} onWalk={setP2Walk} /><YourFlat hideWalk={p2Walk} f={f} flat={flat} sid={sid} setF={(x) => x?.flats && setF(x)} reload={reloadAll} focus={focus} /></main>}
      {!["home", "indesign", "inspiration", "jewels", "customise", "moodboards", "review", "flat"].includes(s.chapter) && wrapWelcome(<main className={`mt-8 grid gap-8 ${s.phone_only || s.chapter === "welcome" ? "" : "xl:grid-cols-[2fr_1fr]"}`}>
        <section className="min-w-0"><Stage s={state} onPlay={() => { if (film) { api.post(`/films/${film.id}/play`); focus({ welcome_playing: true }); } }} /></section>
        {!s.phone_only && <aside className={`glass h-fit space-y-4 rounded-[28px] p-5 ${s.chapter === "welcome" ? "mx-auto w-full max-w-[1200px]" : ""}`} data-testid="present-decisions"><div className="eyebrow">Decisions</div>
          {s.chapter === "flat" ? (flat?.rooms || []).filter((r) => r.scope !== "out").map((r) => <div key={r.room_id} className="flex items-center justify-between gap-2 text-sm" data-testid={`decide-room-${r.room_id}`}><span className="font-semibold text-ink">{r.name}</span>
            <Segmented value={r.scope} onChange={(x) => room(r, x)} testid={`decide-scope-${r.room_id}`} options={[{ value: "in", label: "Now" }, { value: "deferred", label: "Later" }]} /></div>)
            : <p className="text-sm text-ink/60">{s.chapter === "welcome" ? "Introduce the studio, then open “Your flat”." : "Decisions for this chapter arrive in the next cycle."}</p>}
          {s.show_prices && <p className="text-xs text-ink/55" data-testid="present-price-note">Prices shown on this chapter · GST extra</p>}
          {next && <QuietButton onClick={() => patch({ chapter: next.key })} data-testid="present-next-btn">Next: {next.title}</QuietButton>}</aside>}
      </main>)}
      {asking && <div className="fixed inset-0 z-[120] flex items-center justify-center bg-ink/40 p-6" role="dialog" aria-label="Leave the meeting?" data-testid="leave-meeting">
        <div className="glass w-full max-w-sm space-y-4 rounded-[26px] p-6"><p className="font-serif text-2xl text-ink">Leave the meeting?</p>
          <p className="text-sm text-ink/60">Everything chosen so far is saved.</p>
          <div className="flex justify-end gap-2"><QuietButton onClick={() => setAsking(false)} data-testid="leave-meeting-stay">Stay</QuietButton>
            <PrimaryButton onClick={() => { setAsking(false); leaveMeeting(() => nav(vv ? vv.profile : `/families/${f?.id || s?.family_id}`, { replace: true })); }} data-testid="leave-meeting-leave">Leave</PrimaryButton></div></div></div>}
      {end && <div className="fixed inset-0 z-40 flex items-center justify-center bg-[rgba(246,241,232,.62)] p-6"><div className="pearl w-full max-w-md space-y-3 rounded-[30px] p-7" data-testid="meeting-summary" role="dialog" aria-label="Meeting summary">
        <div className="eyebrow">Meeting summary</div><div className="font-serif text-4xl text-ink">{end.minutes} min</div><p className="text-sm text-ink/70">Chapters: {end.visited.map((k) => CHAPTERS.find((c) => c.key === k)?.title).join(" · ")}</p>
        <p className="text-xs text-ink/55">Saved to the family timeline. The TV has returned to its pairing screen.</p><PrimaryButton onClick={() => nav(vv ? vv.profile : `/families/${end.family_id}`)} data-testid="summary-done-btn">{vv ? "Back to profile" : "Back to the family"}</PrimaryButton></div></div>}
    </div>
    </NotesScope>
  );
}
