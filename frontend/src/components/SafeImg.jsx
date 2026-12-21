import { useEffect, useRef, useState } from "react";
import { ImageOff, Upload } from "lucide-react";
import { toast } from "sonner";
import { api, errWithRef } from "../lib/api";
import { useAuth } from "../lib/auth";

// LIVE1 P2: staff surfaces (not the meeting, TV, book or share pages) show "Picture missing · Re-upload" and report the asset once
const CUSTOMER = /^\/(present|vv\/meet|tv|share|s|q|estimate|experience|price-calculator|signin)(\/|$)/;
const reported = new Set();
const assetOf = (u) => (String(u || "").match(/\/api\/media\/([^/?#]+)\//) || [])[1];
const staffSurface = () => typeof window !== "undefined" && !CUSTOMER.test(window.location.pathname);

function Missing({ aid, cls, small, onFixed }) {
  const auth = useAuth();
  const role = auth?.user?.role;
  const can = ["Owner", "Designer"].includes(role);
  const pick = useRef(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (!role || !aid || reported.has(aid)) return;
    reported.add(aid);
    api.post("/live1/missing", { asset_id: aid, surface: window.location.pathname.split("/").slice(0, 3).join("/") }).catch(() => {});
  }, [aid, role]);
  const up = async (f) => {
    if (!f) return;
    setBusy(true);
    const fd = new FormData(); fd.append("file", f);
    try { const { data } = await api.post(`/live1/reupload/${aid}`, fd, { timeout: 120000 }); onFixed();
      toast.success("Picture replaced — every link keeps working", { duration: 10000, action: { label: "Undo", onClick: () => api.post(`/live1/reupload/undo/${data.undo}`).then(() => { toast.success("Previous picture is back"); onFixed(); }, (e) => toast.error(errWithRef(e, "Couldn't undo"))) } }); } catch (e) { toast.error(errWithRef(e, "Couldn't re-upload")); } finally { setBusy(false); }
  };
  return <span role="img" aria-label="Picture missing" className={`${cls} flex flex-col items-center justify-center gap-1.5 overflow-hidden bg-[#F6EDE4] p-2 text-center ring-1 ring-inset ring-[#C9A227]/40`} data-testid="img-missing">
    <ImageOff className={small ? "h-3.5 w-3.5 text-[#8A5A1F]" : "h-5 w-5 text-[#8A5A1F]"} />
    <span className={`${small ? "text-[9px]" : "text-xs"} font-semibold text-[#7A4B0B]`}>Picture missing</span>
    {can && !small && <><span role="button" tabIndex={0} aria-disabled={busy} onClick={(e) => { e.preventDefault(); e.stopPropagation(); if (!busy) pick.current?.click(); }}
      onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); e.stopPropagation(); if (!busy) pick.current?.click(); } }}
      className={`inline-flex min-h-[36px] cursor-pointer items-center gap-1 rounded-full bg-ink px-3 text-xs font-semibold text-white ${busy ? "opacity-50" : ""}`} data-testid="img-missing-reupload"><Upload className="h-3.5 w-3.5" />{busy ? "Uploading…" : "Re-upload"}</span>{/* REL3: a span, so a missing picture inside a clickable tile never nests a button in a button */}
      <input ref={pick} type="file" accept="image/*" hidden onChange={(e) => up(e.target.files?.[0])} data-testid="img-missing-file" /></>}
  </span>;
}

// INSP5: every picture surface — a failed image becomes a neutral tile with its title, never broken-image alt text
export function SafeImg({ src, retry, alt = "", title, className = "", box = "", testid, small, ...rest }) {
  const [bad, setBad] = useState(0);  // 0 src · 1 retry copy · 2 tile
  const [v, setV] = useState(0);
  useEffect(() => { setBad(0); }, [src]);
  if (bad > 1 || (bad === 1 && !retry) || !src) {
    const shape = className.split(" ").filter((c) => !/^(object-|cursor-|select-|transition|duration|group-hover|absolute|inset-)/.test(c)).join(" ");
    const pos = /\babsolute\b/.test(className) ? "absolute inset-0" : "";
    const aid = src && assetOf(src);
    if (aid && staffSurface()) return <Missing aid={aid} cls={`${pos} ${shape} ${box}`} small={small} onFixed={() => { setV((n) => n + 1); setBad(0); }} />;
    return <span role="img" aria-label={title || alt || "Picture unavailable"} className={`${pos} ${shape} ${box} flex flex-col items-center justify-center gap-1 overflow-hidden bg-paper-2 p-2 text-center`} data-asset={aid || undefined} data-testid={testid ? `${testid}-fallback` : "img-fallback"}>
      <ImageOff className={small ? "h-3.5 w-3.5 text-ink/30" : "h-5 w-5 text-ink/30"} />
      {!small && (title || alt) && <span className="line-clamp-3 text-sm font-medium text-ink/70">{title || alt}</span>}
      {small && (title || alt) && <span className="line-clamp-2 text-[9px] font-medium leading-tight text-ink/60">{title || alt}</span>}
    </span>;
  }
  return <img src={(bad && retry ? retry : src) + (v ? `${String(src).includes("?") ? "&" : "?"}r=${v}` : "")} alt={alt} className={className} data-testid={testid} onError={() => setBad((n) => (retry && retry !== src ? n + 1 : 2))} {...rest} />;
}
