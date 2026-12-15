import { useEffect, useState } from "react";
import { publicImg } from "../../lib/calc";

const STEPS = [["Your flat", "Rooms, sizes and the plan"], ["Your style", "Designs that fit your rooms"], ["Your selection", "Everything you chose, in one place"]];
let cache;

// Welcome without a film (production starts with none): the studio's own website photos at full strength + today's three steps
export function WelcomeTableau({ tv }) {
  const [hero, setHero] = useState(cache || []);
  useEffect(() => {
    if (cache) return;
    fetch(publicImg("/api/public/site?lang=en")).then((r) => r.json()).then((d) => { cache = (d.hero || []).slice(0, 3); setHero(cache); }).catch(() => {});
  }, []);
  return <div className={`mx-auto w-full space-y-6 ${tv ? "max-w-[1500px]" : "max-w-[1200px]"}`} data-testid="welcome-tableau">
    {hero.length > 0 && <div className={`pearl grid gap-2.5 overflow-hidden p-2.5 sm:p-3.5 ${tv ? "rounded-[44px]" : "rounded-[36px]"} ${hero.length > 1 ? "grid-cols-[1.6fr_1fr]" : ""}`}>
      <img src={publicImg(hero[0].large)} alt="A VV Interio home" className={`h-full w-full object-cover ${tv ? "aspect-[16/10] rounded-[32px]" : "aspect-[16/10] rounded-[26px]"}`} data-testid="welcome-photo-0" />
      {hero.length > 1 && <div className="grid gap-2.5">{hero.slice(1).map((h, i) => <img key={h.id} src={publicImg(h.large)} alt="A VV Interio home" loading="lazy"
        className={`h-full min-h-0 w-full object-cover ${tv ? "rounded-[32px]" : "rounded-[22px]"}`} data-testid={`welcome-photo-${i + 1}`} />)}</div>}
    </div>}
    <ol className="grid gap-3 sm:grid-cols-3" data-testid="welcome-steps">{STEPS.map(([t, d], i) => <li key={t} className="glass animate-rise rounded-[24px] p-5" style={{ animationDelay: `${120 + i * 90}ms` }} data-testid={`welcome-step-${i}`}>
      <div className="flex items-baseline gap-3"><span className={`font-serif text-brass ${tv ? "text-4xl" : "text-3xl"}`}>{i + 1}</span><span className={`font-serif text-ink ${tv ? "text-3xl" : "text-2xl"}`}>{t}</span></div>
      <p className={`mt-1 text-ink/65 ${tv ? "text-xl" : "text-sm"}`}>{d}</p></li>)}</ol>
  </div>;
}
