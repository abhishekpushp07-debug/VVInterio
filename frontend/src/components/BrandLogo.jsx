import { useEffect, useState } from "react";

const BASE = process.env.REACT_APP_BACKEND_URL;
let cached = null;

export const useBrand = () => {
  const [b, setB] = useState(cached);
  useEffect(() => {
    if (cached) return;
    fetch(`${BASE}/api/public/brand`).then((r) => r.json()).then((j) => { cached = j; setB(j); }).catch(() => {});
  }, []);
  return b;
};

export const BrandLogo = ({ variant = "light", className = "h-12", testid = "brand-logo" }) => {
  const b = useBrand();
  const v = b?.logo?.[variant]?.version || "interim";
  return <img src={`${BASE}/api/public/brand/logo/${variant}?v=${encodeURIComponent(v)}`} alt={b?.studio_name || "VV Interio"} className={`w-auto max-w-full object-contain ${className}`} data-testid={testid} />;
};

export const resetBrandCache = () => { cached = null; };
