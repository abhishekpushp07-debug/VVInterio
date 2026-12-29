// HOME H1 — VV Connect v1: the one copy of the Owner instruction (REQ-3074), the frame rules and the message checks shared by every surface.
export const VV_CONNECT_INSTRUCTION = `Please add "VV Connect" to this website so it works inside the VV Interio presentation. Keep everything else exactly the same, and keep it working normally when opened on its own.
1. When the page is shown inside another page (window.self !== window.top), hide the site's own heart/save button, the Saved list button and the Copy link button.
2. When the page has loaded, run window.parent.postMessage({vv:'home', v:1, type:'ready', spaces:[{id, name} for every room], features:['open-space','theme','no-chrome']}, '*').
3. Every time the room, the look or any colour changes, send {vv:'home', v:1, type:'state', space:{id, name}, title: the look name (or 'My colours' when customised), link: the full page address including the # part}.
4. Listen for window 'message' events with data.vv==='home' and data.type==='capture'. Reply to event.source with {vv:'home', v:1, type:'design', reqId: data.reqId, space:{id, name}, title, story, link, colours: [{part, name, hex}] for every colour on screen, finishes: [{where, finish, hex if it is a plain colour, swatch: a small JPEG data URL (max 240 px wide) if it is a texture}] for the full "Colours & finishes" list of what is on screen, picture: the room picture exactly as shown, as a JPEG data URL, max 1600 px wide, quality 0.9}.
5. Listen for {vv:'home', type:'open', link} and show that design, the same as opening that link.
6. When the page is shown inside another page, also hide the site's own top bar (logo, brand name, project name) and its own room tabs and "Room" dropdown — the presentation shows its own room tabs.
7. Listen for {vv:'home', type:'open', space: a room id} and switch to that room, the same as tapping its tab.
8. Listen for {vv:'home', type:'theme', theme:{paper, surface, ink, muted, line, accent, accentText, radius, fontText, fontHeading, fontCss}} and apply it to the page itself: page and panel backgrounds (paper, surface), text (ink, muted), borders (line), buttons, tabs and selected states (accent with accentText), corner radius (radius in px) and fonts (fontText, fontHeading; if fontCss is given, load that stylesheet first). Never change room pictures, palette colours or material swatches.
Send nothing else. Do not change any picture or palette colour.`;

// Owner feedback #3 (REQ-3127): for a site that is already connected — the one copy of the update text
export const VV_CONNECT_UPDATE = `Please update "VV Connect" on this website. Keep everything else exactly the same, and keep it working normally when opened on its own.
- In the 'ready' message, add features:['open-space','theme','no-chrome'].
- Replace any earlier point about room tabs or the "Room" dropdown with this: when the page is shown inside another page, hide the site's own top bar (logo, brand name, project name) and its own room tabs and "Room" dropdown — the presentation shows its own room tabs.
- Listen for {vv:'home', type:'open', space: a room id} and switch to that room, the same as tapping its tab.
- Listen for {vv:'home', type:'theme', theme:{paper, surface, ink, muted, line, accent, accentText, radius, fontText, fontHeading, fontCss}} and apply it to the page itself: page and panel backgrounds (paper, surface), text (ink, muted), borders (line), buttons, tabs and selected states (accent with accentText), corner radius (radius in px) and fonts (fontText, fontHeading; if fontCss is given, load that stylesheet first). Never change room pictures, palette colours or material swatches.
Publish the update on the same link.`;

export const HOME_BLOCKED = "This site can't open inside the meeting — ask ChatGPT to allow it";  // HOME H4 REQ-3102 (staff only)

// scripts + the site's own origin (its saved looks); no top-page navigation
// H6 REQ-3150: the narrowest set a VV Connect site needs — its scripts, its own origin (storage / fonts), forms, and links it opens in a new tab.
// No top navigation, no escaping the sandbox from popups, no downloads, no pointer lock, no modals.
export const HOME_SANDBOX = "allow-scripts allow-same-origin allow-forms allow-popups";
export const HOME_ALLOW = "fullscreen; clipboard-write";

const str = (x, n = 300) => typeof x === "string" && x.length <= n;
const asSpace = (s) => (typeof s === "string" && s.trim() && s.length <= 80 ? { id: s.trim(), name: s.trim() } : s);  // H6 REQ-3147: a plain space name
const spaceOk = (s) => s && str(s.id, 80) && str(s.name, 120);

// Only messages from the saved link's origin AND from our own frame, with the v1 shape, are read
export function readMsg(e, origin, frame) {
  if (!origin || e.origin !== origin || (frame && e.source !== frame.contentWindow)) return null;
  const d = e.data;
  if (!d || typeof d !== "object" || d.vv !== "home" || d.v !== 1) return null;
  if (d.type === "ready") { const sps = Array.isArray(d.spaces) ? d.spaces.map(asSpace) : null;
    return sps && sps.length <= 60 && sps.every(spaceOk) ? { type: "ready", spaces: sps.map((s) => ({ id: s.id, name: s.name })),
    features: Array.isArray(d.features) ? d.features.filter((f) => ["open-space", "theme", "no-chrome"].includes(f)) : [] } : null; }  // Owner feedback #3
  if (d.type === "design") return typeof d.reqId === "string" ? { ...d, type: "design" } : null;  // H2: the server checks every field (tolerant)
  if (d.type === "state") { const sp = asSpace(d.space); const t = d.title == null ? "" : d.title;  // H6 REQ-3147: no title → ""
    return spaceOk(sp) && str(t, 200) && str(d.link, 4000) ? { type: "state", space: { id: sp.id, name: sp.name }, title: t, link: d.link } : null; }
  return null;
}

export async function copyText(t) {
  try { await navigator.clipboard.writeText(t); return true; } catch {
    const a = document.createElement("textarea"); a.value = t; a.setAttribute("readonly", ""); a.style.position = "fixed"; a.style.opacity = "0";
    document.body.appendChild(a); a.select(); const ok = document.execCommand("copy"); a.remove(); return ok;
  }
}

// Owner feedback #3 (REQ-3123–3126): what the site says it supports, and OUR presentation's theme for it (never applied to pictures or palette colours)
export const has = (ready, f) => Array.isArray(ready?.features) && ready.features.includes(f);
export function themeFor(el) {
  const vv = el?.closest?.(".vv");
  const red = vv ? getComputedStyle(vv).getPropertyValue("--vv-red").trim() : "";
  return { paper: "#FCFBF8", surface: "#FFFFFF", ink: "#1F2A37", muted: "#5B6573", line: "#E1E4E8", accent: red || "#1F2A37", accentText: "#FFFFFF", radius: 16,
    fontText: "Manrope", fontHeading: "Cormorant Garamond", fontCss: `${process.env.REACT_APP_BACKEND_URL}/api/home4/fonts.css` };
}
