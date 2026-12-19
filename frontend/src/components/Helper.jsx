import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Sparkles, X, Send, Trash2 } from "lucide-react";
import { api, BASE, media } from "../lib/api";
import { cn } from "../lib/utils";

const UNAVAILABLE = "Live Helper is unavailable right now — try again";

const Text = ({ text }) => (
  <p className="whitespace-pre-wrap text-[14px] leading-relaxed">{text.split(/(\[\[[^\]]+\]\])/).map((p, i) =>
    p.startsWith("[[") ? <span key={i} className="mx-0.5 rounded bg-brass-tint px-1 font-mono text-[11px] text-brass">{p.slice(2, -2)}</span> : p)}</p>
);

const Card = ({ c, onOpen }) => (
  <Link to={`/library/item/${encodeURIComponent(c.key)}`} onClick={onOpen} data-testid={`helper-card-${c.key}`}
    className="flex min-h-[64px] items-center gap-3 rounded-2xl border border-sand bg-white p-2 transition-shadow hover:shadow-md">
    <img src={media(c.hero_asset, "thumb")} alt="" className="h-14 w-14 shrink-0 rounded-xl bg-paper-2 object-cover" />
    <div className="min-w-0">
      <div className="truncate font-serif text-[17px] text-forest">{c.title}</div>
      <div className="truncate text-[11px] text-ink/55">{c.key} · {c.form} · {c.source_room || "—"}</div>
    </div>
  </Link>
);

export default function Helper() {
  const [open, setOpen] = useState(false);
  const [msgs, setMsgs] = useState([]);
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);
  const end = useRef(null);
  useEffect(() => { if (open) api.get("/helper/messages").then((r) => setMsgs((m) => (m.some((x) => x.local) ? m : r.data.messages))).catch(() => {}); }, [open]);
  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); }, [msgs, open]);
  const [scrolling, setScrolling] = useState(false);
  useEffect(() => {  // VVC2: on phones the button steps aside while the page scrolls, so it never covers a control
    let t; const on = () => { if (window.innerWidth >= 640) return; setScrolling(true); clearTimeout(t); t = setTimeout(() => setScrolling(false), 900); };
    window.addEventListener("scroll", on, { passive: true }); return () => { window.removeEventListener("scroll", on); clearTimeout(t); };
  }, []);

  const ask = async (e) => {
    e?.preventDefault();
    const text = q.trim();
    if (!text || busy) return;
    setQ(""); setBusy(true);
    setMsgs((m) => [...m, { role: "user", text, local: true }, { role: "assistant", text: "", cards: [], pending: true, local: true }]);
    const patch = (fn) => setMsgs((m) => { const c = [...m]; c[c.length - 1] = fn(c[c.length - 1]); return c; });
    try {
      const res = await fetch(`${BASE}/api/helper/ask`, { method: "POST", credentials: "include", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message: text }) });
      if (!res.ok || !res.body) throw new Error("bad");
      const reader = res.body.getReader();
      const dec = new TextDecoder();
      let buf = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const evs = buf.split("\n\n");
        buf = evs.pop();
        for (const ev of evs) {
          if (!ev.startsWith("data: ")) continue;
          const m = JSON.parse(ev.slice(6));
          if (m.delta) patch((x) => ({ ...x, text: x.text + m.delta }));
          if (m.done) patch((x) => ({ ...x, text: m.text, cards: m.cards, pending: false }));
          if (m.error) patch((x) => ({ ...x, text: m.error, error: true, pending: false }));
        }
      }
    } catch {
      patch((x) => ({ ...x, text: UNAVAILABLE, error: true, pending: false }));
    } finally { setBusy(false); }
  };
  const clear = async () => { await api.delete("/helper/messages"); setMsgs([]); };

  return (
    <>
      {!open && (
        <button type="button" onClick={() => setOpen(true)} data-testid="helper-open-btn"
          aria-label="Live Helper" data-hidden={scrolling ? "true" : "false"} className={cn("glass lg-noblur fixed bottom-5 right-5 z-40 flex min-h-[52px] min-w-[52px] items-center justify-center gap-2 rounded-full px-4 sm:px-5 text-sm font-semibold text-forest shadow-[0_12px_32px_rgba(31,42,55,0.18)] transition-[opacity,transform] duration-200", scrolling && "pointer-events-none translate-y-4 opacity-0")}>
          <Sparkles className="h-4 w-4 text-brass" /><span className="hidden sm:inline">Live Helper</span>
        </button>
      )}
      <aside role="complementary" aria-label="Live Helper" data-testid="helper-panel"
        className={cn("fixed inset-y-0 right-0 z-50 flex w-full flex-col border-l border-sand bg-paper/95 shadow-[-20px_0_60px_rgba(31,42,55,0.12)] backdrop-blur-2xl transition-transform duration-300 sm:w-[420px]",
          open ? "translate-x-0" : "pointer-events-none invisible translate-x-full")}>
        <header className="flex items-center justify-between border-b border-sand px-5 py-4">
          <div>
            <h2 className="display text-2xl">Live Helper</h2>
            <div className="text-xs text-ink/55">Suggests real catalogue designs only</div>
          </div>
          <div className="flex gap-1">
            <button type="button" onClick={clear} aria-label="Clear conversation" data-testid="helper-clear-btn" className="flex h-11 w-11 items-center justify-center rounded-xl text-ink/50 hover:bg-white"><Trash2 className="h-4 w-4" /></button>
            <button type="button" onClick={() => setOpen(false)} aria-label="Close Live Helper" data-testid="helper-close-btn" className="flex h-11 w-11 items-center justify-center rounded-xl text-forest hover:bg-white"><X className="h-5 w-5" /></button>
          </div>
        </header>
        <div className="flex-1 space-y-4 overflow-y-auto px-5 py-5" data-testid="helper-messages">
          {!msgs.length && <p className="font-serif text-xl italic leading-snug text-forest/70">Ask for a room, a finish or a mood — for example “Modern sofa for a small living room”.</p>}
          {msgs.map((m, i) => (
            <div key={i} className={cn("flex", m.role === "user" ? "justify-end" : "justify-start")} data-testid={`helper-msg-${m.role}`}>
              <div className={cn("max-w-[92%] space-y-2 rounded-2xl px-4 py-3", m.role === "user" ? "droplet-sky text-white" : m.error ? "border border-red-200 bg-red-50 text-red-800" : "glass text-ink")}>
                {m.pending && !m.text ? <span className="text-sm text-ink/50">Looking through the catalogue…</span> : <Text text={m.text} />}
                {m.cards?.map((c) => <Card key={c.key} c={c} />)}
              </div>
            </div>
          ))}
          <div ref={end} />
        </div>
        <form onSubmit={ask} className="flex gap-2 border-t border-sand p-4">
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ask Live Helper" aria-label="Ask Live Helper" data-testid="helper-input"
            className="glass h-12 min-w-0 flex-1 rounded-2xl px-4 text-[15px] outline-none ring-1 ring-forest/10" />
          <button type="submit" disabled={busy || !q.trim()} aria-label="Send" data-testid="helper-send-btn"
            className="glow-primary flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl"><Send className="h-4 w-4" /></button>
        </form>
      </aside>
    </>
  );
}
