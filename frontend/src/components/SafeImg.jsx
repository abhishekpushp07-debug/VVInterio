import { useEffect, useState } from "react";
import { ImageOff } from "lucide-react";

// INSP5: every picture surface — a failed image becomes a neutral tile with its title, never broken-image alt text
export function SafeImg({ src, retry, alt = "", title, className = "", box = "", testid, small, ...rest }) {
  const [bad, setBad] = useState(0);  // 0 src · 1 retry copy · 2 tile
  useEffect(() => { setBad(0); }, [src]);
  if (bad > 1 || (bad === 1 && !retry) || !src) {
    const shape = className.split(" ").filter((c) => !/^(object-|cursor-|select-|transition|duration|group-hover|absolute|inset-)/.test(c)).join(" ");
    const pos = /\babsolute\b/.test(className) ? "absolute inset-0" : "";
    return <span role="img" aria-label={title || alt || "Picture unavailable"} className={`${pos} ${shape} ${box} flex flex-col items-center justify-center gap-1 overflow-hidden bg-paper-2 p-2 text-center`} data-testid={testid ? `${testid}-fallback` : "img-fallback"}>
      <ImageOff className={small ? "h-3.5 w-3.5 text-ink/30" : "h-5 w-5 text-ink/30"} />
      {!small && (title || alt) && <span className="line-clamp-3 text-sm font-medium text-ink/70">{title || alt}</span>}
      {small && (title || alt) && <span className="line-clamp-2 text-[9px] font-medium leading-tight text-ink/60">{title || alt}</span>}
    </span>;
  }
  return <img src={bad && retry ? retry : src} alt={alt} className={className} data-testid={testid} onError={() => setBad((n) => (retry && retry !== src ? n + 1 : 2))} {...rest} />;
}
