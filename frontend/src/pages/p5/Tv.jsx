import { BrandLogo, BrandMark } from "../../components/BrandLogo";
import { useEffect, useRef, useState } from "react";
import axios from "axios";
import { BASE } from "../../lib/api";
import { CodeInput } from "../../components/kit";
import { useArea } from "../../lib/lg";
import { Stage } from "./Stage";
import { TvTour } from "../../components/fm1/Walkthrough";
import { TvInspo } from "../../present2/TvInspo";
import { TvHub } from "../../present2/TvHub";
import { TvJewels, TvMoment } from "../../present2/TvJewels";
import { SafeImg } from "../../components/SafeImg";
import { TvHomeSite } from "../../present2/home/TvHomeSite";

const tv = axios.create({ baseURL: `${BASE}/api` });
const KEY = "vv_tv_token";

export default function Tv() {
  useArea("present");
  useEffect(() => { document.documentElement.classList.add("lg-tv"); return () => document.documentElement.classList.remove("lg-tv"); }, []);
  const [token, setToken] = useState(() => localStorage.getItem(KEY));
  const [code, setCode] = useState("");
  const [err, setErr] = useState("");
  const [s, setS] = useState(null);
  const [offline, setOffline] = useState(false);
  const busy = useRef(false);

  useEffect(() => {
    if (code.length !== 6) return;
    setErr("");
    tv.post("/public/tv/claim", { code }).then((r) => { localStorage.setItem(KEY, r.data.token); setToken(r.data.token); setCode(""); })
      .catch((e) => { setErr(e.response?.data?.error?.message || "This code has expired — ask your designer for a new one"); setCode(""); });
  }, [code]);

  useEffect(() => {
    if (!token) return undefined;
    const tick = async () => {
      if (busy.current) return;
      busy.current = true;
      try { const r = await tv.get("/public/tv/state", { params: { token }, timeout: 4000 }); setS((o) => (o && JSON.stringify(o) === JSON.stringify(r.data) ? o : r.data)); setOffline(false); }
      catch (e) { if (e.response?.status === 410 || e.response?.status === 404) { localStorage.removeItem(KEY); setToken(null); setS(null); setCode(""); } else setOffline(true); }
      finally { busy.current = false; }
    };
    tick();
    const t = setInterval(tick, 500);
    return () => clearInterval(t);
  }, [token]);

  if (!token || !s) return (
    <div className="flex min-h-screen items-center justify-center px-6 py-10 text-center" data-testid="tv-pairing">
      <div className="lg-glass lg-t3 lg-glint flex w-full max-w-5xl flex-col items-center gap-8 rounded-[44px] px-3 py-12 sm:px-16 sm:py-14"><i className="lg-glint-ring" aria-hidden />
        <BrandLogo variant="dark" className="h-32 sm:h-40" testid="tv-brand-logo" />
        <div className="eyebrow !text-[0.8rem]">Showroom</div>
        <h1 className="font-serif text-[clamp(1.9rem,8.2vw,3.75rem)] leading-[1.12] text-ink [text-wrap:balance] sm:text-6xl">Enter the code from your designer</h1>
        <CodeInput value={code} onChange={setCode} testid="tv-code-input" />
        {err && <p className="font-semibold text-red-700" role="alert" data-testid="tv-code-error">{err}</p>}
      </div>
    </div>
  );
  return (
    <div className="min-h-screen px-[5vw] py-[5vh]" data-testid="tv-screen">
      {!s.homesite && !(s.walkthrough && ["welcome", "flat"].includes(s.chapter) && !(s.chapter === "flat" && s.gallery) && !s.p3 && !s.hub && !s.jewels) && <div className="pointer-events-none fixed bottom-5 left-5 z-30 opacity-90" data-testid="tv-corner-mark"><BrandMark className="h-12 w-12" testid="tv-brand-mark" /></div>}  {/* LIVE3: the WalkBar carries the logo while a walkthrough shows */}
      {offline && <div className="glass fixed right-6 top-6 rounded-full px-4 py-1.5 text-xs font-semibold text-ink/60" data-testid="tv-offline">Reconnecting…</div>}
      {s.homesite ? <TvHomeSite h={s.homesite} token={token} /> : s.p3 ? <TvInspo p={s.p3} token={token} /> : s.hub ? <TvHub h={s.hub} token={token} /> : s.jewels ? <TvJewels j={s.jewels} token={token} /> : <Stage s={s} tvToken={token} />}
      <TvMoment mo={s.moment} token={token} />
      <TvTour tour={s.tour} />
      {(s.viewer?.asset_id || s.viewer?.src) && <div className="fixed inset-0 z-50 flex flex-col items-center justify-center gap-4 bg-[#FBF8F3] p-[4vh]" data-testid="tv-viewer">
        <SafeImg src={s.viewer.src || `${BASE}/api/public/tv/media/${s.viewer.asset_id}/large?token=${token}`} alt={s.viewer.caption} title={s.viewer.caption} box="h-[70vh] w-[70vw] rounded-3xl" className="max-h-[82vh] max-w-full rounded-3xl object-contain shadow-[0_30px_80px_rgba(31,42,55,0.18)]" data-testid="tv-viewer-image" />
        {s.viewer.hearted && <div className="rounded-full bg-white/90 px-5 py-2 text-xl font-semibold text-[#A2384B] shadow" data-testid="tv-viewer-heart">♥ {s.viewer.chip}</div>}
        <div className="text-center">{s.viewer.label && <div className="text-xs font-bold uppercase tracking-[0.2em] text-[#17628D]">{s.viewer.label}</div>}<div className="font-serif text-4xl text-ink" data-testid="tv-viewer-caption">{s.viewer.caption}</div>
          {s.viewer.credit && <div className="mt-1 text-sm text-ink/55" data-testid="tv-viewer-credit">{s.viewer.credit}</div>}</div>
      </div>}
    </div>
  );
}
