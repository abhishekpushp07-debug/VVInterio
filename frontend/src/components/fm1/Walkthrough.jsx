import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { ArrowLeft, Download, Expand, Maximize2, Tv } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { BrandLogo } from "../BrandLogo";
import { QuietButton, Segmented } from "../glass";
import { imgUrl } from "../viewer/Viewer";

export const SANDBOX = "allow-scripts allow-same-origin allow-downloads"; // never allow-popups / allow-top-navigation
export const ALLOW = "fullscreen; gyroscope; accelerometer; xr-spatial-tracking; autoplay";

// The tour inside a VV frame: no address bar, no new tab; family data never goes in the link (REQ-894..900)
export const isFilm = (src) => /\.(mp4|m4v|webm)(\?|$)/i.test(src || "");  // TOUR1: a direct film file plays in VV's own <video> (Range seek), not a frame

export function TourFrame({ src, title, onLoad, className = "", testid, poster }) {
  if (isFilm(src)) return <video key={src} src={src} title={title} poster={poster} controls playsInline preload="metadata"
    onLoadedData={onLoad} className={`h-full w-full bg-black object-contain ${className}`} data-testid={testid} />;
  return <iframe key={src} src={src} title={title} sandbox={SANDBOX} allow={ALLOW} allowFullScreen referrerPolicy="no-referrer" loading="eager"
    onLoad={onLoad} className={`h-full w-full border-0 bg-paper-2 ${className}`} data-testid={testid} />;
}

function useWatch(tourId, active) {
  useEffect(() => {
    if (!tourId || !active) return undefined;
    api.post(`/fm1/media/tour/${tourId}/open`).catch(() => {});
    const t = setInterval(() => { if (document.visibilityState === "visible") api.post(`/fm1/media/tour/${tourId}/watch`, { seconds: 30 }).catch(() => {}); }, 30000);
    return () => clearInterval(t);
  }, [tourId, active]);
}

// FM1b REQ-905: our stored copy, fetched as a blob and saved in place — no tab, no navigation
export async function downloadTourFile(tourId, f) {
  try {
    const r = await api.get(`/fm1/tours/${tourId}/files/${f.id}`, { responseType: "blob" });
    const u = URL.createObjectURL(r.data);
    const a = document.createElement("a");
    a.href = u; a.download = f.name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(u), 4000);
    toast.success(`${f.name} downloaded`);
  } catch (e) { toast.error(errMsg(e)); }
}

function Downloads({ t, testid }) {
  const files = t.files || [];
  if (!files.length) return null;
  return <div className="flex flex-wrap gap-2" data-testid={testid}>{files.map((f) => <QuietButton key={f.id} onClick={() => downloadTourFile(t.id, f)} className="whitespace-nowrap" data-testid={`${testid}-${f.id}`}>
    <Download className="h-4 w-4" />{files.length === 1 ? "Download plan" : `Download ${f.name.replace(/\.[a-z]+$/i, "").replace(/^VV_Interio_/, "").replace(/_/g, " ")}`}</QuietButton>)}</div>;
}

function Fallback({ onOpen, blocked, testid }) {
  return <div className="absolute inset-0 flex items-center justify-center bg-paper-2/80 p-6" data-testid={testid}>
    <div className="glass max-w-md space-y-3 rounded-[26px] p-6 text-center">
      <div className="font-serif text-2xl text-ink">{blocked ? "This tour opens full screen" : "Taking a while to load"}</div>
      <p className="text-sm text-ink/70">{blocked ? "The tour's site doesn't allow playing inside other apps." : "The tour is still loading."} Open it full screen to walk through.</p>
      <QuietButton onClick={onOpen} data-testid={`${testid}-open`}><Maximize2 className="h-4 w-4" />Open full screen</QuietButton>
    </div>
  </div>;
}

// T1.6: the view chips stay inside the page — the strip scrolls sideways with a fade on whichever edge has more chips
function ChipStrip({ children }) {
  const box = useRef(null);
  const [fade, setFade] = useState({ l: false, r: false });
  useEffect(() => {
    const el = box.current?.querySelector('[role="tablist"]');
    if (!el) return undefined;
    const f = () => setFade({ l: el.scrollLeft > 2, r: el.scrollLeft + el.clientWidth < el.scrollWidth - 2 });
    f();
    el.addEventListener("scroll", f, { passive: true });
    window.addEventListener("resize", f);
    return () => { el.removeEventListener("scroll", f); window.removeEventListener("resize", f); };
  }, []);
  return <div ref={box} className="relative min-w-0 max-w-full" data-testid="walkthrough-rooms-strip">{children}
    {fade.l && <span aria-hidden className="pointer-events-none absolute inset-y-0 left-0 w-10 rounded-l-full bg-gradient-to-r from-[#FBF8F3] to-transparent" data-testid="walkthrough-rooms-fade-left" />}
    {fade.r && <span aria-hidden className="pointer-events-none absolute inset-y-0 right-0 w-10 rounded-r-full bg-gradient-to-l from-[#FBF8F3] to-transparent" data-testid="walkthrough-rooms-fade-right" />}</div>;
}

export function Player({ t, sid }) {
  const [room, setRoom] = useState("");
  const [full, setFull] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [slow, setSlow] = useState(false);
  const [tvMsg, setTvMsg] = useState(false);
  const wrap = useRef(null);
  const src = (t.rooms.find((r) => r.name === room) || t).src;
  useWatch(t.id, true);
  useEffect(() => { setLoaded(false); setSlow(false); const x = setTimeout(() => setSlow(true), 12000); return () => clearTimeout(x); }, [src]);
  const keep = useRef(0);
  const goFull = (on) => { if (on) keep.current = window.scrollY; setFull(on); };
  useEffect(() => {
    document.documentElement.style.overflow = full ? "hidden" : "";
    if (!full && keep.current) [0, 120, 400].forEach((ms) => setTimeout(() => window.scrollTo({ top: keep.current, behavior: "instant" }), ms)); // "Back to meeting" returns to the same place
    return () => { document.documentElement.style.overflow = ""; };
  }, [full]);
  const blocked = false;  // never hide a walkthrough because of a stored check: always try the frame, the 12 s fallback covers a site that won't play
  const showTv = () => { api.patch(`/present/${sid}`, { tour: tvMsg ? {} : { tour_id: t.id, room } }).then(() => setTvMsg(!tvMsg)).catch(() => {}); };
  useEffect(() => { if (tvMsg) api.patch(`/present/${sid}`, { tour: { tour_id: t.id, room } }).catch(() => {}); }, [room]); // eslint-disable-line react-hooks/exhaustive-deps
  const chips = t.rooms.length > 0 && <ChipStrip><Segmented testid="walkthrough-rooms" value={room} onChange={setRoom} options={[{ value: "", label: "Start" }, ...t.rooms.map((r) => ({ value: r.name, label: r.name }))]} /></ChipStrip>;
  return (
    <div className="space-y-3">
      <div ref={wrap} className={full ? "fixed inset-0 z-[90] flex flex-col bg-[#FBF8F3]" : "glass relative overflow-hidden rounded-[30px] p-2"} data-testid="walkthrough-frame">
        {full && <div className="flex items-center justify-between gap-3 px-4 py-3" data-testid="walkthrough-full-bar">
          <QuietButton onClick={() => goFull(false)} className="shrink-0 whitespace-nowrap" data-testid="walkthrough-back"><ArrowLeft className="h-4 w-4" />Back to meeting</QuietButton>
          <div className="min-w-0 truncate font-serif text-lg text-ink">{t.title}</div>
          <div className="flex shrink-0 items-center gap-2"><div className="hidden md:block"><Downloads t={t} testid="walkthrough-full-download" /></div><BrandLogo className="hidden h-7 shrink-0 sm:block" testid="walkthrough-brand" /></div></div>}
        <div className={full ? "relative flex-1" : "relative aspect-[16/10] w-full overflow-hidden rounded-[24px] sm:aspect-[16/9]"}>
          {!blocked && <TourFrame src={src} title={t.title} onLoad={() => setLoaded(true)} poster={t.cover_asset ? imgUrl(t.cover_asset, "card") : t.cover || undefined} className={full ? "" : "rounded-[24px]"} testid="walkthrough-iframe" />}
          {(blocked || (slow && !loaded)) && !full && <Fallback blocked={blocked} onOpen={() => goFull(true)} testid="walkthrough-fallback" />}
          {blocked && full && <div className="absolute inset-0 flex items-center justify-center p-6" data-testid="walkthrough-blocked-full">
            <div className="glass max-w-md space-y-3 rounded-[26px] p-6 text-center"><div className="font-serif text-2xl text-ink">{t.title}</div>
              <p className="text-sm text-ink/70">This site doesn't allow playing inside other apps. Ask your designer to show it from its own screen.</p></div></div>}
        </div>
        {full && (chips || t.files?.length > 0) && <div className="flex flex-wrap items-center justify-center gap-2 px-4 py-3">{chips}<div className="md:hidden"><Downloads t={t} testid="walkthrough-full-download-sm" /></div></div>}
      </div>
      {!full && <div className="flex flex-wrap items-center justify-between gap-3">
        {chips || <span />}
        <div className="flex flex-wrap items-center gap-2">
          <Downloads t={t} testid="walkthrough-download" />
          {sid && <QuietButton onClick={showTv} data-testid="walkthrough-show-tv"><Tv className="h-4 w-4" />{tvMsg ? "Take off TV" : "Show on TV"}</QuietButton>}
          <QuietButton onClick={() => goFull(true)} data-testid="walkthrough-fullscreen"><Expand className="h-4 w-4" />Full screen</QuietButton>
        </div>
      </div>}
      {tvMsg && !full && <p className="text-xs font-semibold text-ink/70" role="status" data-testid="walkthrough-tv-note">TV shows its own copy — move it there</p>}
    </div>
  );
}

export function WalkthroughSection({ tours, sid }) {
  const [level, setLevel] = useState(null);
  if (!tours?.length) return null; // REQ-899: no walkthrough → nothing rendered
  const cur = tours.find((x) => x.level === level) || tours[0];
  return <section className="scroll-mt-32 space-y-4" data-testid="home-walkthrough">
    <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="font-serif text-3xl text-ink">Walk through your home</h2>
      {tours.length > 1 && <Segmented value={cur.level} onChange={setLevel} testid="walkthrough-levels" options={tours.map((x) => ({ value: x.level, label: x.label }))} />}</div>
    <Player key={cur.tour.id} t={cur.tour} sid={sid} />
  </section>;
}

export function TvTour({ tour }) {
  if (!tour) return null;
  return <div className="fixed inset-0 z-[60] flex flex-col bg-[#FBF8F3]" data-testid="tv-tour">
    <div className="flex items-center justify-between px-[3vw] py-[2vh]"><div className="font-serif text-4xl text-ink" data-testid="tv-tour-title">{tour.title}{tour.room ? ` · ${tour.room}` : ""}</div><BrandLogo className="h-12" testid="tv-tour-brand" /></div>
    <div className="relative flex-1 px-[2vw] pb-[2vh]">
      <TourFrame src={tour.src} title={tour.title} className="rounded-[28px]" testid="tv-tour-iframe" />
    </div>
  </div>;
}
