import { api } from "../../lib/api";

// HOME H4 REQ-3107: a Home problem the browser sees → a Ref in the Studio Error log (null if even that fails)
export const homeProblem = (sid, kind, url) => (sid ? api.post(`/home4/${sid}/problem`, { kind, url: url || null }).then((r) => r.data.ref).catch(() => null) : Promise.resolve(null));
export const withRef = (msg, ref) => (ref ? `${msg} · Ref ${ref}` : msg);
