import { useState } from "react";
import { Play } from "lucide-react";

// PRES1 REQ-744: a large framed cinematic player with its title; `playing` lets the TV follow the tablet
export function CinemaPlayer({ film, onPlay, playing, tv, testid = "cinema" }) {
  const [on, setOn] = useState(false);
  if (!film) return null;
  const live = on || playing;
  return (
    <figure className={`pearl relative mx-auto w-full overflow-hidden ${tv ? "max-w-[1500px] rounded-[44px] p-4" : "max-w-[1200px] rounded-[36px] p-2.5 sm:p-3.5"} shadow-[0_40px_90px_-30px_rgba(31,42,55,0.45)]`} data-testid={testid}>
      <div className={`relative aspect-video w-full overflow-hidden ${live ? "bg-[#141821]" : "bg-paper-2"} ${tv ? "rounded-[32px]" : "rounded-[26px]"}`}>
        {live ? <iframe title={film.title} src={`https://www.youtube-nocookie.com/embed/${film.video_id}?autoplay=1&rel=0&modestbranding=1`} className="absolute inset-0 h-full w-full"
          allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowFullScreen data-testid={`${testid}-iframe`} />
          : <button type="button" onClick={() => { setOn(true); onPlay?.(); }} className="group absolute inset-0 block" aria-label={`Play ${film.title}`} data-testid={`${testid}-play`}>
            <img src={film.thumbnail} alt={film.title} className="h-full w-full object-cover transition-transform duration-700 group-hover:scale-[1.02]" />
            <span className="absolute inset-0 flex items-center justify-center"><span className="glow-primary flex h-20 w-20 items-center justify-center rounded-full transition-transform duration-300 group-hover:scale-110 sm:h-24 sm:w-24"><Play className="ml-1 h-9 w-9" /></span></span>
          </button>}
      </div>
      <figcaption className={`flex items-baseline justify-between gap-4 px-3 pb-1 pt-3 ${tv ? "text-3xl" : "text-lg sm:text-xl"}`}>
        <span className="font-serif text-ink" data-testid={`${testid}-title`}>{film.title}</span>
        {film.level_label && <span className="shrink-0 text-xs font-semibold uppercase tracking-[0.16em] text-brass">{film.level_label}</span>}
      </figcaption>
    </figure>
  );
}
