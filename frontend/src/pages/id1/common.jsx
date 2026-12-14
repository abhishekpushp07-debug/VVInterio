import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { imgUrl } from "../../components/viewer/Viewer";

// Unsplash / Pexels are hotlinked (never stored); every other source is a stored private copy
export const picSrc = (p, size = "card") => {
  if (p.display) return size === "thumb" ? p.display.thumb : size === "large" ? p.display.src : p.display.card;
  return imgUrl(p.asset_id, size === "large" ? "large" : size);
};

/** ID3.19 blur-up: the picture's own colour, then the tiny thumb blurred, then the full image fades in. ID3.21: alt from the picture's own description. */
export function PicImg({ p, size = "card", alt, className = "", imgClass = "", eager, srcOf = picSrc, testid }) {
  const [ok, setOk] = useState(false);
  useEffect(() => setOk(false), [p?.id, size]);
  if (!p) return <div className={`flex items-center justify-center bg-paper-2 text-xs text-ink/45 ${className}`} data-testid={testid}>Pictures coming</div>;
  const low = srcOf(p, "thumb");
  const hi = srcOf(p, size);
  return <span className={`relative block overflow-hidden ${className}`} style={{ background: p.tone || "#EFE7DA" }} data-testid={testid} data-loaded={ok ? "1" : "0"}>
    {low && low !== hi && !ok && <img src={low} alt="" aria-hidden="true" className="absolute inset-0 h-full w-full scale-110 object-cover blur-xl" />}
    <img src={hi} alt={alt || p.alt || "Room picture"} loading={eager ? "eager" : "lazy"} decoding="async" onLoad={() => setOk(true)} onError={() => setOk(true)}
      className={`relative h-full w-full object-cover transition-opacity duration-500 ${ok ? "opacity-100" : "opacity-0"} ${imgClass}`} /></span>;
}

const A = ({ href, children, testid }) => (href ? <a href={href} target="_blank" rel="noopener noreferrer" className="underline decoration-ink/30 underline-offset-2 hover:text-[#1F74B3]" data-testid={testid}>{children}</a> : <span>{children}</span>);

export function Credit({ p }) {
  const c = p.credit || {};
  const lic = p.licence || {};
  if (p.source === "unsplash") return <span data-testid="pic-credit">Photo by <A href={c.url} testid="pic-credit-author">{c.name}</A> on <A href={c.site_url} testid="pic-credit-site">Unsplash</A></span>;
  if (p.source === "pexels") return <span data-testid="pic-credit">Photo by <A href={c.url}>{c.name}</A> on <A href={c.site_url}>Pexels</A></span>;
  if (p.source === "pixabay") return <span data-testid="pic-credit">Image by <A href={c.url} testid="pic-credit-author">{c.name}</A> from <A href={c.site_url}>Pixabay</A> · <A href={lic.url}>{lic.label}</A></span>;
  if (p.source === "vv_upload" || p.source === "vv") return <span data-testid="pic-credit">{c.text}</span>;
  return <span data-testid="pic-credit"><A href={c.url || p.landing_url}>{c.name}</A> · <A href={lic.url} testid="pic-credit-licence">{lic.label}</A>{p.source === "wikimedia" ? " · via Wikimedia Commons" : p.provider ? ` · via ${p.provider}` : ""}</span>;
}

export function useTaxonomy() {
  const [t, setT] = useState(null);
  useEffect(() => { api.get("/pictures/taxonomy").then((r) => setT(r.data)).catch(() => setT({ rooms: [], styles: [], consent: [], denied: true })); }, []);
  return t;
}

export const label = (list, id) => list?.find((x) => x.id === id)?.label || id || "—";

export const picViewItem = (p, t, actions = []) => ({
  src: picSrc(p, "large"), thumb: picSrc(p, "thumb"), alt: p.title || "Room picture",
  caption: `${label(t?.rooms, p.room_class)} · ${label(t?.styles, p.style)}${p.size_class ? ` · ${p.size_class}` : ""}`,
  credit: <Credit p={p} />,
  actions: [...actions, ...(p.landing_url ? [{ label: "Source page", href: p.landing_url, testid: "viewer-source-page" }] : [])],
});

export const SOURCE_LABEL = { unsplash: "Unsplash", pixabay: "Pixabay", openverse: "Openverse", wikimedia: "Wikimedia", pexels: "Pexels", vv_upload: "VV own", vault: "Vault import" };
