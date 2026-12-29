// HOME H5 — VV Connect v1 on the phone (frontend/src/home/vvConnect.js + present2/home/problem.js).
// KEY RULE (REQ-3132/3133): the WebView never opens the site as its top page. It opens a tiny host page that frames the site in an
// <iframe>, so the site sees itself "inside another page" and switches VV Connect on. The host page:
//   - reads messages only from ITS OWN iframe and only from the saved link's origin, with the v1 shape (vv:'home', v:1, type);
//   - forwards them to the app (window.ReactNativeWebView.postMessage on iOS/Android; parent.postMessage on Expo web);
//   - passes only the app's capture / open / theme messages into the iframe, addressed to the saved origin.
// The app checks the origin and the schema a second time (readMsg). Pictures are never stored on the phone.
import { api, BASE } from "@/src/api";

export type Space = { id: string; name: string };
export type Ready = { type: "ready"; spaces: Space[]; features: string[] };
export type State = { type: "state"; space: Space; title: string; link: string };
export type Design = { type: "design"; reqId: string; picture?: string; [k: string]: any };
export type Msg = Ready | State | Design;
export type HostEvent = { kind: "host" } | { kind: "load" } | { kind: "site"; msg: Msg };

const str = (x: unknown, n = 300): x is string => typeof x === "string" && x.length <= n;
const spaceOk = (s: any): s is Space => !!s && str(s.id, 80) && str(s.name, 120);
const FEATURES = ["open-space", "theme", "no-chrome"];

// The same checks as the web readMsg (origin first, then the v1 shape)
export function readMsg(d: any, origin: string): Msg | null {
  if (!origin || !d || typeof d !== "object" || d.vv !== "home" || d.v !== 1) return null;
  if (d.type === "ready") return Array.isArray(d.spaces) && d.spaces.length <= 60 && d.spaces.every(spaceOk)
    ? { type: "ready", spaces: d.spaces.map((s: Space) => ({ id: s.id, name: s.name })), features: Array.isArray(d.features) ? d.features.filter((f: unknown) => FEATURES.includes(f as string)) : [] } : null;
  if (d.type === "design") return typeof d.reqId === "string" ? { ...d, type: "design" } : null;
  if (d.type === "state") return spaceOk(d.space) && str(d.title, 200) && str(d.link, 4000) ? { type: "state", space: { id: d.space.id, name: d.space.name }, title: d.title, link: d.link } : null;
  return null;
}

// One raw string from the host page → a checked event (anything else is dropped)
export function readHost(raw: string, origin: string): HostEvent | null {
  let e: any;
  try { e = JSON.parse(raw); } catch { return null; }
  if (!e || typeof e !== "object") return null;
  if (e.kind === "host" || e.kind === "load") return { kind: e.kind };
  if (e.kind !== "site" || e.origin !== origin) return null;
  const msg = readMsg(e.data, origin);
  return msg ? { kind: "site", msg } : null;
}

export const has = (r: Ready | null, f: string) => !!r && r.features.includes(f);

// Our presentation's theme for the site's own chrome (never pictures, palette colours or swatches) — the web themeFor(), VV red accent
export const THEME = { paper: "#FCFBF8", surface: "#FFFFFF", ink: "#1F2A37", muted: "#5B6573", line: "#E1E4E8", accent: "#A2384B", accentText: "#FFFFFF", radius: 16,
  fontText: "Manrope", fontHeading: "Cormorant Garamond", fontCss: `${BASE}/api/home4/fonts.css` };

export const SANDBOX = "allow-scripts allow-same-origin allow-forms allow-popups allow-popups-to-escape-sandbox allow-pointer-lock allow-downloads";
const ALLOW = "fullscreen; clipboard-write; autoplay";
const attr = (s: string) => s.replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");

// The host page. `src` is the site (or a saved design link); `origin` is the saved link's origin.
export function hostHtml(src: string, origin: string) {
  return `<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<style>html,body{margin:0;padding:0;height:100%;overflow:hidden;background:#FCFBF8}iframe{display:block;border:0;width:100%;height:100%}</style></head>
<body><iframe id="vvsite" src="${attr(src)}" title="Home" sandbox="${SANDBOX}" allow="${ALLOW}" referrerpolicy="no-referrer-when-downgrade"></iframe>
<script>(function(){
var O=${JSON.stringify(origin)},f=document.getElementById('vvsite'),APP=['capture','open','theme'];
function out(m){var s=JSON.stringify(m);if(window.ReactNativeWebView){window.ReactNativeWebView.postMessage(s);}else if(window.parent!==window){window.parent.postMessage({vvhost:1,data:s},'*');}}
function send(m){if(!m||typeof m!=='object'||m.vv!=='home'||m.v!==1||APP.indexOf(m.type)<0||!f.contentWindow)return;f.contentWindow.postMessage(m,O);}
window.__vvSend=send;
window.addEventListener('message',function(e){
  if(f.contentWindow&&e.source===f.contentWindow){
    if(e.origin!==O)return;var d=e.data;
    if(!d||typeof d!=='object'||d.vv!=='home'||d.v!==1||typeof d.type!=='string')return;
    out({kind:'site',origin:e.origin,data:d});return;}
  if(!window.ReactNativeWebView&&e.source===window.parent&&e.data&&typeof e.data==='object'&&e.data.vvapp)send(e.data.vvapp);
});
f.addEventListener('load',function(){out({kind:'load'});});
out({kind:'host'});
})();</script></body></html>`;
}

// HOME H4 REQ-3107: a Home problem → a Ref in the Studio Error log (null if even that fails)
export const homeProblem = (sid: string, kind: string, url?: string | null) =>
  api(`/home4/${sid}/problem`, { method: "POST", body: { kind, url: url || null } }).then((r) => r.ref as string).catch(() => null);
export const withRef = (msg: string, ref: string | null) => (ref ? `${msg} · Ref ${ref}` : msg);
export const newReqId = () => `vv-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
