import { BASE as API_BASE } from "../lib/api";
import { useEffect, useState } from "react";

const BASE = API_BASE;
let cached = null;

export const useBrand = () => {
  const [b, setB] = useState(cached);
  useEffect(() => {
    if (cached) return;
    fetch(`${BASE}/api/public/brand`).then((r) => r.json()).then((j) => { cached = j; setB(j); }).catch(() => {});
  }, []);
  return b;
};

// LIVE2: the VV Interio logo has a black background — it sits in a dark rounded badge, never stretched or recoloured.
// Small places (under ~56 px tall) get the square mark instead, so the tagline is never unreadably small.
const px = (cls) => { const m = /(?:^|\s)h-(\d+)(?:\s|$)/.exec(cls || ""); return m ? Number(m[1]) * 4 : 48; };

export const BrandMark = ({ className = "h-9 w-9", testid = "brand-mark" }) => {
  const b = useBrand();
  if (b && !b.vv_logo) return <BrandLogo className={className.replace(/\bw-\d+\b/, "")} testid={testid} />;
  return <img src={`${BASE}/api/public/brand/mark?v=${encodeURIComponent(b?.logo?.dark?.version || "vv")}`} alt={b?.studio_name || "VV Interio"} className={`shrink-0 rounded-xl bg-black object-contain ${className}`} data-testid={testid} />;
};

export const BrandLogo = ({ variant = "light", className = "h-12", testid = "brand-logo" }) => {
  const b = useBrand();
  if (b?.vv_logo && px(className) < 56) return <BrandMark className={`${className} aspect-square`} testid={testid} />;
  const v = b?.logo?.[variant]?.version || "interim";
  const img = <img src={`${BASE}/api/public/brand/logo/${variant}?v=${encodeURIComponent(v)}`} alt={b?.studio_name || "VV Interio"} className={`w-auto max-w-full object-contain ${b?.vv_logo ? "h-full" : className}`} data-testid={b?.vv_logo ? `${testid}-img` : testid} />;
  return b?.vv_logo ? <span className={`inline-flex overflow-hidden rounded-2xl bg-black ${className}`} data-testid={testid} data-vv-logo="true">{img}</span> : img;
};

export const resetBrandCache = () => { cached = null; };
