import { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { Chip, PageHead, Photo, QuietButton } from "../../components/glass";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "../../components/ui/dialog";

const tone = (s) => (s.startsWith("Included") ? "forest" : s === "Replaced" ? "brass" : s === "Retained" ? "soft" : s === "Omitted" ? "danger" : "line");

export function ProjectPage() {
  const { id } = useParams();
  const [p, setP] = useState(null);
  const [alt, setAlt] = useState(null);
  const [extra, setExtra] = useState(null);
  const [dig, setDig] = useState(null);
  const [up, setUp] = useState(null);
  const load = useCallback(() => api.get(`/projects/${id}`).then((r) => setP(r.data)), [id]);
  useEffect(() => { load(); }, [load]);
  if (!p) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const safe = (fn) => async (...a) => { try { await fn(...a); } catch (e) { toast.error(errMsg(e)); } };
  const act = async (body, ok) => { try { setP((await api.post(`/projects/${id}/overrides`, body)).data); toast.success(ok); setAlt(null); } catch (e) { toast.error(errMsg(e)); } };
  const openAlt = safe(async (l) => {
    const pk = (await api.get("/packages", { params: { theme: p.theme, layout: p.layout_key } })).data.packages[0];
    const rev = (await api.get(`/packages/${pk.id}`, { params: { rev: p.package_rev } })).data.revision;
    const [room, slot] = l.key.split(":");
    const d = (await api.get(`/package-revs/${rev.id}/rooms/${room}/slots/${slot}/eligible`)).data;
    setAlt({ line: l, ...d, items: d.items.filter((i) => i.key !== l.default_item_key) });
  });
  const show = safe(async (path, title) => setExtra({ title, data: (await api.get(`/projects/${id}/${path}`)).data }));
  const freeze = safe(async () => { const d = (await api.post(`/projects/${id}/digest`)).data; setDig(d); load(); toast.success("Digest frozen"); });
  const setScope = safe(async (room_id, in_scope) => setP((await api.post(`/projects/${id}/scope`, { room_id, in_scope })).data));
  const fmt = (v) => (v && typeof v === "object" ? [v.status, v.title].filter(Boolean).join(" · ") : String(v ?? "—"));
  const upgrade = async (confirm) => { try { const r = (await api.post(`/projects/${id}/upgrade`, { rev: p.latest_package_rev, confirm })).data; if (r.applied) { toast.success("Upgraded"); setUp(null); load(); } else setUp(r); } catch (e) { toast.error(errMsg(e)); } };
  const res = p.resolution;
  return (
    <div className="space-y-8" data-testid="project-page">
      <PageHead eyebrow={`${p.unit_label} · ${res.theme_label}`} title={p.name} testid="project-title">
        <Chip tone="forest" data-testid="pinned-versions">{p.layout_key} rev {p.layout_rev} · package rev {p.package_rev}</Chip>
        <Chip tone="soft" data-testid="resolve-ms">resolved in {res.ms} ms</Chip>
      </PageHead>
      {p.flags.map((f, i) => <div key={i} className="rounded-2xl border border-brass/30 bg-brass-tint px-4 py-3 text-sm font-semibold text-brass" data-testid={`project-flag-${i}`}>{f.message}</div>)}
      {p.flags.length > 0 && <QuietButton onClick={() => api.post(`/projects/${id}/flags/clear`).then(load)} data-testid="clear-flags-btn">Mark reviewed</QuietButton>}
      <div className="flex flex-wrap gap-2">
        <QuietButton onClick={() => show("retained", "Retained pieces")} data-testid="retained-btn">Retained list</QuietButton>
        <QuietButton onClick={() => show("estimator-lines", "Estimator lines")} data-testid="estimator-btn">Estimator lines</QuietButton>
        <QuietButton onClick={freeze} data-testid="freeze-digest-btn">Freeze review digest</QuietButton>
        {p.upgrade_available && <QuietButton onClick={() => upgrade([])} data-testid="upgrade-btn">Upgrade to package rev {p.latest_package_rev}</QuietButton>}
      </div>
      {up && <div className="rounded-2xl border border-brass/30 bg-white p-4 text-sm" data-testid="upgrade-conflicts"><b>{up.message}</b>{up.conflicts.map((c) => <div key={c.key + c.type} data-testid={`conflict-${c.key}`}>• {c.key}: {c.message}</div>)}
        <QuietButton className="mt-2" onClick={() => upgrade(up.conflicts.map((c) => c.key))} data-testid="confirm-upgrade-btn">Confirm all and upgrade</QuietButton></div>}
      {dig && <div className="rounded-2xl border border-sand bg-white p-4 text-xs" data-testid="digest-panel"><b>Digest</b> <span className="font-mono" data-testid="digest-hash">{dig.sha256}</span> · {dig.frozen_label}</div>}
      <div className="grid gap-5 lg:grid-cols-2">{res.rooms.map((r) => (
        <section key={r.room_id} className={`rounded-[26px] border p-4 ${r.in_scope ? "border-sand bg-white/70" : "border-dashed border-sand bg-paper-2/50"}`} data-testid={`project-room-${r.room_id}`}>
          <div className="mb-3 flex items-center justify-between gap-2"><div><span className="font-mono text-xs text-ink/50">{r.room_id}</span> <span className="font-serif text-2xl text-forest">{r.name}</span></div>
            <label className="flex min-h-[44px] items-center gap-2 text-xs font-semibold"><input type="checkbox" checked={r.in_scope} onChange={(e) => setScope(r.room_id, e.target.checked)} data-testid={`scope-${r.room_id}`} />In scope</label></div>
          {!r.in_scope && <div className="text-sm text-ink/55" data-testid={`no-supply-${r.room_id}`}>Out of scope — no supply</div>}
          <div className="space-y-2">{r.lines.map((l) => (
            <div key={l.key} className="flex gap-3 rounded-2xl bg-white p-2" data-testid={`line-${l.key}`}>
              <div className="w-14 shrink-0"><Photo id={l.item?.hero_asset} variant="thumb" ratio="aspect-square" className="rounded-xl" view={l.item && { caption: l.item.title, actions: [{ label: "Open item", href: `/library/item/${l.item.key}` }] }} /></div>
              <div className="min-w-0 flex-1 text-sm">
                <div className="flex flex-wrap items-center gap-1"><b className="text-forest">{l.slot}</b><Chip tone={tone(l.status)} data-testid={`line-status-${l.key}`}>{l.status}</Chip><span className="font-mono text-[10px] text-ink/40">{l.key}</span></div>
                <div className="truncate text-ink/70">{l.item?.title || "—"} · {l.count_label} · supply <b data-testid={`line-supply-${l.key}`}>{l.supplied_pieces}</b></div>
                {l.components?.length > 0 && <div className="text-[11px] text-ink/50">Includes {l.components.map((c) => c.name).join(", ")} (part of this line)</div>}
                {r.in_scope && <div className="mt-1 flex flex-wrap gap-2 text-xs font-semibold">
                  <button type="button" className="min-h-[32px] text-brass underline" onClick={() => openAlt(l)} data-testid={`replace-${l.key}`}>Replace</button>
                  <button type="button" className="min-h-[32px] text-brass underline" onClick={() => act({ line_key: l.key, action: "omit" }, "Omitted")} data-testid={`omit-${l.key}`}>Omit</button>
                  <button type="button" className="min-h-[32px] text-brass underline" onClick={() => act({ line_key: l.key, action: "retain" }, "Marked retained")} data-testid={`retain-${l.key}`}>Client owns it</button>
                  {l.override && <button type="button" className="min-h-[32px] text-ink/60 underline" onClick={() => act({ line_key: l.key, action: "reset" }, "Back to included")} data-testid={`reset-${l.key}`}>Reset</button>}</div>}
              </div></div>))}
            {r.decorative.length > 0 && <div className="text-[11px] text-ink/45">Styling props (not estimated): {r.decorative.join(", ")}</div>}</div>
        </section>))}</div>
      <section><h2 className="display mb-3 text-3xl">Change log</h2><div className="space-y-1 text-sm" data-testid="change-log">{p.changes.map((c, i) => <div key={i} className="rounded-xl border border-sand bg-white/70 px-3 py-2" data-testid={`change-${i}`}><b>{c.what}</b> <span className="font-mono text-[11px] text-ink/45">{c.key}</span>: {fmt(c.before)} → <b>{fmt(c.after)}</b> · {c.actor} · {c.at_label}</div>)}{!p.changes.length && <div className="text-ink/55">No changes yet.</div>}</div></section>
      <Dialog open={!!alt} onOpenChange={(o) => !o && setAlt(null)}>
        <DialogContent className="max-h-[90vh] max-w-2xl overflow-y-auto border-0 bg-paper p-6" data-testid="replace-dialog">
          <DialogTitle className="display text-3xl">Replace {alt?.line.slot}</DialogTitle><DialogDescription>{alt?.items.length} other compatible designs approved for this theme.</DialogDescription>
          <div className="grid gap-2 sm:grid-cols-2">{alt?.items.map((i) => <button key={i.key} type="button" onClick={() => act({ line_key: alt.line.key, action: "replace", item_key: i.key }, "Replaced")} className="flex gap-2 rounded-xl border border-sand bg-white p-2 text-left" data-testid={`replace-with-${i.key}`}>
            <div className="w-14 shrink-0"><Photo id={i.hero_asset} variant="thumb" ratio="aspect-square" className="rounded-lg" view={{ caption: i.title, actions: [{ label: "Open item", href: `/library/item/${i.key}` }] }} /></div><span className="text-xs"><b className="text-forest">{i.title}</b><br />{i.spec?.width_mm} mm · {i.spec?.hand} · {i.spec?.material}</span></button>)}</div>
        </DialogContent>
      </Dialog>
      <Dialog open={!!extra} onOpenChange={(o) => !o && setExtra(null)}>
        <DialogContent className="max-h-[90vh] max-w-2xl overflow-y-auto border-0 bg-paper p-6" data-testid="extra-dialog">
          <DialogTitle className="display text-3xl">{extra?.title}</DialogTitle><DialogDescription>Live from this family selection's pinned revisions.</DialogDescription>
          {extra?.data.retained && <div className="space-y-1 text-sm">{extra.data.retained.map((x) => <div key={x.line_key} data-testid={`retained-${x.line_key}`}>{x.room} · {x.slot}: {x.item?.title} — {x.pieces} owned, new supply {x.new_supply}</div>)}{!extra.data.retained.length && "Nothing retained."}</div>}
          {extra?.data.lines && <div className="space-y-3 text-sm"><div className="space-y-1">{extra.data.lines.map((x) => <div key={x.line_key} data-testid={`est-line-${x.line_key}`}><span className="font-mono text-xs">{x.line_key}</span> {x.title} × {x.pieces} ({x.status})</div>)}</div>
            <div className="rounded-xl bg-white p-3 text-xs" data-testid="est-counts">{Object.entries(extra.data.counts).map(([k, c]) => <div key={k} data-testid={`est-count-${k.toLowerCase().replace(/[^a-z]+/g, "-")}`}>{k}: {c.included} included · {c.replaced} replaced · {c.retained} retained · {c.omitted} omitted → {c.supplied_pieces} supplied pieces</div>)}</div></div>}
        </DialogContent>
      </Dialog>
    </div>
  );
}
