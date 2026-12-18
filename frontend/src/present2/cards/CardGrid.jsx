import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { Card, Details, Viewer } from "./Card";
import { HeartSheet } from "./HeartSheet";

// CARD1 — one InDesign sub-tab as image-only cards (♥ = select for rooms / whole home). Data: /api/card1/{sid}/cards/{tab}.
const cache = new Map();

export function CardGrid({ sid, tab, staff, patch }) {
  const [room, setRoom] = useState(null);
  const ck = `${sid}:${tab}:${room || ""}`;
  const [d, setD] = useState(cache.get(ck) || null);
  const [hearts, setHearts] = useState(cache.get(ck)?.hearts || {});
  const [view, setView] = useState(null);
  const [info, setInfo] = useState(null);
  const [sheet, setSheet] = useState(null);
  const lastY = useRef(0);
  const load = useCallback(() => api.get(`/card1/${sid}/cards/${tab}`, { params: { room: room || undefined } })
    .then((r) => { cache.set(ck, r.data); setD(r.data); setHearts(r.data.hearts); }).catch((e) => setD({ cards: [], spaces: [], message: errMsg(e) })), [sid, tab, room, ck]);
  useEffect(() => { if (cache.get(ck)) { setD(cache.get(ck)); setHearts(cache.get(ck).hearts); } load(); }, [load]); // eslint-disable-line react-hooks/exhaustive-deps
  const cards = useMemo(() => (d?.cards || []).map((c) => ({ ...c, hearted: !!hearts[c.key] })), [d, hearts]);
  const used = useMemo(() => new Set(Object.values(hearts).flatMap((h) => h.rooms)), [hearts]);
  const chipOf = (c) => (hearts[c.key] ? `♥ ${hearts[c.key].chip}` : c.show_default && !used.has(c.room_id) ? "Default" : null);
  const mirror = (c) => patch?.({ viewer: c ? { asset_id: c.asset_id, picture_id: !c.asset_id && c.key.startsWith("picture:pic:") ? c.key.slice(12) : undefined, caption: c.title, key: c.key } : {} });
  const open = (i) => { lastY.current = window.scrollY; setView(i); mirror(cards[i]); };
  const close = () => { setView(null); mirror(null); requestAnimationFrame(() => window.scrollTo(0, lastY.current)); };
  const done = (r, msg) => {
    setHearts(r.data.hearts);
    cache.set(ck, { ...(cache.get(ck) || d), hearts: r.data.hearts });
    if (msg) toast(msg, { duration: 10000, action: { label: "Undo", onClick: () => api.post(`/card1/${sid}/undo`, { undo_id: r.data.undo_id }).then((u) => setHearts(u.data.hearts)).catch((e) => toast.error(errMsg(e))) } });
  };
  const save = async (c, sel) => {
    const r = await api.post(`/card1/${sid}/heart`, { key: c.key, kind: c.kind, title: c.title, asset_id: c.asset_id, img: c.large || c.img, category_id: c.category_id, allow_several: c.allow_several, ...sel });
    setSheet(null);
    done(r, r.data.replaced.length ? "Replaced · Undo" : null);
  };
  const remove = async (c) => { const r = await api.post(`/card1/${sid}/unheart`, { key: c.key }); setSheet(null); done(r, "Removed · Undo"); };
  if (!d) return <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5" data-testid={`cards-loading-${tab}`}>{[0, 1, 2, 3, 4].map((i) => <div key={i} className="aspect-[4/5] animate-pulse rounded-[22px] bg-paper-2" />)}</div>;
  return <section className="space-y-5" data-testid={`cards-${tab}`}>
    {tab === "rooms" && d.spaces.length > 0 && <div className="flex gap-2 overflow-x-auto pb-1" data-testid="cards-room-chips">{d.spaces.map((s) => <button key={s.id} type="button" onClick={() => setRoom(s.id)}
      className={`min-h-[44px] whitespace-nowrap rounded-full px-4 text-sm font-semibold transition-colors ${(room || d.room) === s.id ? "bg-ink text-white" : "bg-white/60 text-ink/70"}`} data-testid={`cards-room-${s.id}`}>{s.name}</button>)}</div>}
    {d.message && <p className="pearl max-w-xl rounded-2xl p-5 text-sm text-ink/75" data-testid={`cards-message-${tab}`}>{d.message}</p>}
    {!d.message && !cards.length && <p className="text-sm text-ink/55" data-testid={`cards-empty-${tab}`}>Nothing here yet.</p>}
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5" data-testid={`cards-grid-${tab}`}>
      {cards.map((c, i) => <Card key={c.key} c={c} chip={chipOf(c)} onOpen={() => open(i)} onInfo={() => setInfo(c)} onHeart={() => setSheet(c)} />)}
    </div>
    {view !== null && <Viewer list={cards} index={view} onIndex={(i) => { setView(i); mirror(cards[i]); }} onClose={close} chipOf={chipOf} onHeart={(c) => setSheet(c)} />}
    {info && <Details c={{ ...info, hearted: !!hearts[info.key] }} staff={staff} onClose={() => setInfo(null)} onRefile={() => { setSheet(info); setInfo(null); }} />}
    {sheet && <HeartSheet c={sheet} spaces={d.spaces} current={tab === "rooms" ? room || d.room : sheet.room_id} saved={hearts[sheet.key]}
      onSave={(sel) => save(sheet, sel)} onRemove={() => remove(sheet).catch((e) => toast.error(errMsg(e)))} onClose={() => setSheet(null)} />}
  </section>;
}
