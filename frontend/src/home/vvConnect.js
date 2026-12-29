// HOME H1 — VV Connect v1: the one copy of the Owner instruction (REQ-3074), the frame rules and the message checks shared by every surface.
export const VV_CONNECT_INSTRUCTION = `Please add "VV Connect" to this website so it works inside the VV Interio presentation. Keep everything else exactly the same, and keep it working normally when opened on its own.
1. When the page is shown inside another page (window.self !== window.top), hide the site's own heart/save button, the Saved list button and the Copy link button.
2. When the page has loaded, run window.parent.postMessage({vv:'home', v:1, type:'ready', spaces:[{id, name} for every room]}, '*').
3. Every time the room, the look or any colour changes, send {vv:'home', v:1, type:'state', space:{id, name}, title: the look name (or 'My colours' when customised), link: the full page address including the # part}.
4. Listen for window 'message' events with data.vv==='home' and data.type==='capture'. Reply to event.source with {vv:'home', v:1, type:'design', reqId: data.reqId, space:{id, name}, title, story, link, colours: [{part, name, hex}] for every colour on screen, finishes: [{where, finish, hex if it is a plain colour, swatch: a small JPEG data URL (max 240 px wide) if it is a texture}] for the full "Colours & finishes" list of what is on screen, picture: the room picture exactly as shown, as a JPEG data URL, max 1600 px wide, quality 0.9}.
5. Listen for {vv:'home', type:'open', link} and show that design, the same as opening that link.
6. When the page is shown inside another page, always show the rooms as horizontal tabs in one row at every screen width (on small screens the row scrolls sideways), and never show the "Room" dropdown.
Send nothing else. Do not change any picture, colour or layout.`;

export const HOME_BLOCKED = "This site can't open inside the meeting — ask ChatGPT to allow it";  // HOME H4 REQ-3102 (staff only)

// scripts + the site's own origin (its saved looks); no top-page navigation
export const HOME_SANDBOX = "allow-scripts allow-same-origin allow-forms allow-popups allow-popups-to-escape-sandbox allow-pointer-lock allow-downloads";
export const HOME_ALLOW = "fullscreen; clipboard-write; autoplay";

const str = (x, n = 300) => typeof x === "string" && x.length <= n;
const spaceOk = (s) => s && str(s.id, 80) && str(s.name, 120);

// Only messages from the saved link's origin AND from our own frame, with the v1 shape, are read
export function readMsg(e, origin, frame) {
  if (!origin || e.origin !== origin || (frame && e.source !== frame.contentWindow)) return null;
  const d = e.data;
  if (!d || typeof d !== "object" || d.vv !== "home" || d.v !== 1) return null;
  if (d.type === "ready") return Array.isArray(d.spaces) && d.spaces.length <= 60 && d.spaces.every(spaceOk) ? { type: "ready", spaces: d.spaces.map((s) => ({ id: s.id, name: s.name })) } : null;
  if (d.type === "design") return typeof d.reqId === "string" ? { ...d, type: "design" } : null;  // H2: the server checks every field (tolerant)
  if (d.type === "state") return spaceOk(d.space) && str(d.title, 200) && str(d.link, 4000) ? { type: "state", space: { id: d.space.id, name: d.space.name }, title: d.title, link: d.link } : null;
  return null;
}

export async function copyText(t) {
  try { await navigator.clipboard.writeText(t); return true; } catch {
    const a = document.createElement("textarea"); a.value = t; a.setAttribute("readonly", ""); a.style.position = "fixed"; a.style.opacity = "0";
    document.body.appendChild(a); a.select(); const ok = document.execCommand("copy"); a.remove(); return ok;
  }
}
