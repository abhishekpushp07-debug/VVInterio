import { useEffect, useRef, useState } from "react";
import { Check, CircleHelp, Loader2, X } from "lucide-react";
import { api } from "../../lib/api";
import { HOME_ALLOW, HOME_SANDBOX, has, readMsg, themeFor } from "../../home/vvConnect";
import { VvQuiet } from "./kit";

// HOME H6 REQ-3146: "Test my site" — every VV Connect rule checked live in a small frame, ✓ / ✗ with a plain fix line; nothing is saved
const RULES = [
  ["frame", "Opens inside the meeting", "Ask ChatGPT to allow this site to be shown inside another page (no X-Frame-Options / frame-ancestors block)."],
  ["ready", "Says hello (ready)", "Paste the VV Connect instruction into ChatGPT for this site — it never sent 'ready'."],
  ["spaces", "Lists its rooms", "In 'ready', send every room as {id, name}."],
  ["features", "Has the tabs & theme update", "Use Copy update on this box and paste it into ChatGPT for this site."],
  ["state", "Reports the design on screen", "Send 'state' with space, title and link every time the design changes."],
  ["capture", "Answers the ♥ capture", "Reply to 'capture' within 6 s with the same reqId and a picture."],
  ["size", "Picture is a good size", "Send a JPEG, PNG or WebP picture at least 640 px wide and under 8 MB."],
  ["swatches", "Finishes have swatches", "Add a small swatch picture (data:image…) to the finishes in the capture reply."],
  ["openLink", "Opens a design from its link", "On {type:'open', link}, show that design."],
  ["openSpace", "Opens a room from our tabs", "On {type:'open', space}, switch to that room (part of the update)."],
  ["theme", "Wears our theme", "On {type:'theme'}, use our colours and fonts for buttons, tabs and panels — never for the pictures."],
];
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

function useSiteMessages(frame, origin) {
  const q = useRef([]);
  useEffect(() => {
    const on = (e) => { const m = readMsg(e, origin, frame.current); if (m) q.current.push(m); if (m?.type === "state" && e.data?.themed === true) q.current.push({ type: "themed" }); };
    window.addEventListener("message", on);
    return () => window.removeEventListener("message", on);
  }, [frame, origin]);
  const next = async (ok, ms) => { const t = Date.now(); while (Date.now() - t < ms) { const i = q.current.findIndex(ok); if (i >= 0) return q.current.splice(i, 1)[0]; await wait(80); } return null; };
  return { q, next };
}

async function frameCheck(url) {  // own 25 s timeout + one retry; "can't tell" only if the server truly has no answer
  let fc = null;
  for (let i = 0; i < 2; i += 1) {
    fc = await api.get("/home6/frame-check", { params: { url }, timeout: 25000 }).then((r) => r.data).catch(() => fc);
    if (fc && (!fc.allowed || fc.framable !== null)) return fc;
  }
  return fc;
}

async function run(url, origin, frame, { q, next }, set) {
  const put = (k, v) => set((r) => ({ ...r, [k]: v }));
  const send = (m) => frame.current?.contentWindow?.postMessage({ vv: "home", v: 1, ...m }, origin);
  void frameCheck(url).then((fc) => put("frame", !fc ? "unknown" : !fc.allowed ? { fail: fc.why } : fc.framable === false ? "fail" : fc.framable ? "ok" : "unknown"));  // in parallel, never cut short by the frame rows
  const ready = await next((m) => m.type === "ready", 10000);
  put("ready", ready ? "ok" : "fail");
  if (!ready) { for (const [k] of RULES.slice(2)) put(k, "fail"); return; }
  put("spaces", ready.spaces?.length ? "ok" : "fail");
  put("features", ["open-space", "theme", "no-chrome"].every((f) => has(ready, f)) ? "ok" : "fail");
  const st = await next((m) => m.type === "state", 5000);
  put("state", st ? "ok" : "fail");
  send({ type: "capture", reqId: `test-${Date.now()}` });
  const d = await next((m) => m.type === "design", 6500);
  put("capture", d ? "ok" : "fail");
  if (d) {
    const im = await new Promise((res) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => res(null); i.src = d.picture; });
    const bytes = Math.round((d.picture.length - d.picture.indexOf(",") - 1) * 0.75);
    put("size", im && im.naturalWidth >= 640 && bytes <= 8 * 1024 * 1024 ? "ok" : "fail");
    put("swatches", (d.finishes || []).some((f) => typeof f?.swatch === "string" && f.swatch.startsWith("data:image/")) ? "ok" : "fail");
  } else { put("size", "fail"); put("swatches", "fail"); }
  const other = ready.spaces?.find((x) => x.id !== st?.space?.id);
  if (has(ready, "open-space") && other) { q.current = []; send({ type: "open", space: other.id }); const s2 = await next((m) => m.type === "state" && m.space?.id === other.id, 4000); put("openSpace", s2 ? "ok" : "fail"); }
  else put("openSpace", "fail");
  if (st?.link) { q.current = []; send({ type: "open", link: st.link }); const s3 = await next((m) => m.type === "state" && m.link === st.link, 4000); put("openLink", s3 ? "ok" : "fail"); }
  else put("openLink", "unknown");
  if (has(ready, "theme")) { send({ type: "theme", theme: themeFor(frame.current) }); put("theme", (await next((m) => m.type === "themed", 3000)) ? "ok" : "unknown"); }
  else put("theme", "fail");
}

export function TestMySite({ link }) {
  const frame = useRef(null);
  const [res, setRes] = useState(null);
  const msgs = useSiteMessages(frame, link.origin);
  const [n, setN] = useState(0);
  useEffect(() => { if (n) run(link.url, link.origin, frame, msgs, setRes); }, [n]);  // eslint-disable-line react-hooks/exhaustive-deps
  const start = () => { msgs.q.current = []; setRes({}); setN((x) => x + 1); };
  const done = res && RULES.every(([k]) => res[k]);
  return <div className="mt-4 border-t border-ink/10 pt-4" data-testid="vv-home-test">
    <VvQuiet onClick={start} disabled={!!res && !done} className="min-h-[40px]" data-testid="vv-home-test-btn">{res && !done ? <Loader2 className="h-4 w-4 animate-spin motion-reduce:animate-none" /> : <Check className="h-4 w-4" />}Test my site</VvQuiet>
    {res && <><iframe key={n} ref={frame} src={link.url} title="Test my site" sandbox={HOME_SANDBOX} allow={HOME_ALLOW} className="mt-3 h-[200px] w-[320px] rounded-xl border-0 ring-1 ring-ink/10" data-testid="vv-home-test-iframe" />
      <ul className="mt-3 space-y-2" data-testid="vv-home-test-results">{RULES.map(([k, label, fix]) => { const v = res[k]; const r = v?.fail ? "fail" : v || "running";
        return <li key={k} className="flex gap-2 text-sm" data-testid={`vv-home-test-${k}`} data-result={r}>
          <span className="mt-0.5 shrink-0">{r === "ok" ? <Check className="h-4 w-4 text-[#2F7D4F]" /> : r === "fail" ? <X className="h-4 w-4 text-[#B3261E]" /> : r === "unknown" ? <CircleHelp className="h-4 w-4 text-ink/45" /> : <Loader2 className="h-4 w-4 animate-spin text-ink/40 motion-reduce:animate-none" />}</span>
          <span><span className="font-semibold text-ink">{label}</span>{r === "unknown" && <span className="text-ink/55"> — can't tell</span>}
            {r === "fail" && <span className="block text-ink/65" data-testid={`vv-home-test-${k}-fix`}>{v?.fail || fix}</span>}</span></li>; })}</ul></>}
  </div>;
}
