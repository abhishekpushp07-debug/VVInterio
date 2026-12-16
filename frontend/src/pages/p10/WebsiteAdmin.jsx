import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Plus, Trash2 } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { PageHead } from "../../components/glass";
import { useAuth } from "../../lib/auth";

const inp = "w-full min-w-0 rounded-xl glass px-3 py-2 text-sm";
const Bi = ({ label, v, set, area, id }) => <div className="grid gap-2 sm:grid-cols-2">{["en", "hi"].map((l) => <label key={l} className="grid gap-1 text-xs font-semibold text-ink/60">{label} · {l === "en" ? "English" : "हिन्दी"}
  {area ? <textarea className={`${inp} h-24`} value={v?.[l] || ""} onChange={(e) => set({ ...v, [l]: e.target.value })} data-testid={`web-${id}-${l}`} />
    : <input className={inp} value={v?.[l] || ""} onChange={(e) => set({ ...v, [l]: e.target.value })} data-testid={`web-${id}-${l}`} />}</label>)}</div>;

export const ShowOnWebsite = ({ id, value, onChange }) => {
  const [on, setOn] = useState(!!value);
  const flip = () => api.patch(`/site/projects/${id}`, { show_on_website: !on }).then((r) => { setOn(r.data.show_on_website); onChange && onChange(r.data.show_on_website); toast.success(r.data.show_on_website ? "Shown on website" : "Hidden from website"); }).catch((e) => toast.error(errMsg(e)));
  return <label className="inline-flex min-h-[44px] cursor-pointer items-center gap-2 text-sm font-semibold" data-testid={`show-on-website-${id}`}><input type="checkbox" checked={on} onChange={flip} className="h-5 w-5 accent-[#1C6E9E]" data-testid={`show-on-website-input-${id}`} />Show on website</label>;
};

function List({ title, rows, set, blank, render, id }) {
  return <section className="glass space-y-3 rounded-2xl p-4" data-testid={`web-${id}`}><div className="flex items-center justify-between"><h2 className="font-serif text-xl">{title}</h2>
    <button type="button" onClick={() => set([...rows, blank()])} className="glass inline-flex min-h-[40px] items-center gap-1 rounded-full px-3 text-xs font-semibold" data-testid={`web-${id}-add`}><Plus className="h-3.5 w-3.5" />Add</button></div>
    {rows.map((r, i) => <div key={i} className="space-y-2 rounded-xl bg-white/50 p-3">{render(r, (v) => set(rows.map((x, k) => (k === i ? v : x))), i)}
      <button type="button" onClick={() => set(rows.filter((_, k) => k !== i))} className="inline-flex items-center gap-1 text-xs font-semibold text-red-700" data-testid={`web-${id}-remove-${i}`}><Trash2 className="h-3.5 w-3.5" />Remove</button></div>)}</section>;
}

export default function WebsiteAdmin() {
  const { user } = useAuth() || {};
  const [c, setC] = useState(null);
  const [projects, setProjects] = useState([]);
  const [views, setViews] = useState(null);
  useEffect(() => {
    if (user?.role !== "Owner") return;
    api.get("/site/content").then((r) => setC(r.data)).catch((e) => toast.error(errMsg(e)));
    api.get("/site/projects").then((r) => setProjects(r.data.projects)).catch(() => {});
    api.get("/site/pageviews").then((r) => setViews(r.data)).catch(() => {});
  }, [user]);
  if (user && user.role !== "Owner") return <div className="glass rounded-2xl p-6 text-sm" data-testid="website-owner-only">Only the owner can edit the public website.</div>;
  if (!c) return <div className="text-sm text-ink/60">Loading…</div>;
  const up = (k) => (v) => setC({ ...c, [k]: v });
  const save = () => { const { settings, ...body } = c; api.put("/site/content", body).then(() => toast.success("Website updated")).catch((e) => toast.error(errMsg(e))); };
  const prices = (v) => api.patch("/site/settings", { public_prices: v }).then((r) => { setC({ ...c, settings: r.data }); toast.success(v ? "Public prices on" : "Public prices off"); }).catch((e) => toast.error(errMsg(e)));
  return <div className="space-y-6" data-testid="website-admin">
    <PageHead eyebrow="Owner · public website" title="Website" testid="website-head">Edit what visitors see on the public site. Changes appear immediately.</PageHead>
    <section className="glass flex flex-wrap items-center gap-6 rounded-2xl p-4"><label className="inline-flex min-h-[44px] items-center gap-2 text-sm font-semibold"><input type="checkbox" checked={c.settings.public_prices} onChange={(e) => prices(e.target.checked)} className="h-5 w-5 accent-[#1C6E9E]" data-testid="web-public-prices" />Show public prices ("from ₹… · GST extra")</label>
      <a href="/" target="_blank" rel="noreferrer" className="text-sm font-semibold text-[#17628D]" data-testid="web-open-site">Open public site</a></section>
    <ExperienceSetting settings={c.settings} onSaved={(x) => setC({ ...c, settings: x })} />
    <section className="glass space-y-1 rounded-2xl p-4" data-testid="web-projects"><h2 className="font-serif text-xl">Projects on the website</h2>{projects.map((p) => <div key={p.id} className="flex flex-wrap items-center justify-between gap-2 border-b border-white/60 py-1 text-sm"><span>{p.name} · {p.city}</span><ShowOnWebsite id={p.id} value={p.show_on_website} /></div>)}</section>
    <section className="glass space-y-3 rounded-2xl p-4"><Bi label="Headline" v={c.headline} set={up("headline")} id="headline" /><Bi label="Sub-headline" v={c.subheadline} set={up("subheadline")} area id="subheadline" /></section>
    <List title="Process steps" id="process" rows={c.process} set={up("process")} blank={() => ({ title: { en: "", hi: "" }, body: { en: "", hi: "" } })} render={(r, s, i) => <><Bi label={`Step ${i + 1} title`} v={r.title} set={(v) => s({ ...r, title: v })} id={`process-${i}-title`} /><Bi label="Text" v={r.body} set={(v) => s({ ...r, body: v })} id={`process-${i}-body`} /></>} />
    <List title="Branches" id="branches" rows={c.branches} set={up("branches")} blank={() => ({ name: "", address: "", hours: "", map_url: "" })} render={(r, s, i) => <div className="grid gap-2 sm:grid-cols-2">{["name", "address", "hours", "map_url"].map((k) => <input key={k} className={inp} placeholder={k.replace("_", " ")} value={r[k]} onChange={(e) => s({ ...r, [k]: e.target.value })} data-testid={`web-branch-${i}-${k}`} />)}</div>} />
    <List title="Testimonials" id="testimonials" rows={c.testimonials} set={up("testimonials")} blank={() => ({ quote: { en: "", hi: "" }, name: "", place: "" })} render={(r, s, i) => <><Bi label="Quote" v={r.quote} set={(v) => s({ ...r, quote: v })} area id={`testimonial-${i}`} /><div className="grid gap-2 sm:grid-cols-2"><input className={inp} placeholder="Name" value={r.name} onChange={(e) => s({ ...r, name: e.target.value })} data-testid={`web-testimonial-${i}-name`} /><input className={inp} placeholder="Place" value={r.place} onChange={(e) => s({ ...r, place: e.target.value })} /></div></>} />
    <section className="glass space-y-3 rounded-2xl p-4"><Bi label="Privacy" v={c.privacy} set={up("privacy")} area id="privacy" /><Bi label="Terms" v={c.terms} set={up("terms")} area id="terms" /></section>
    <button type="button" onClick={save} className="droplet-pill min-h-[48px] rounded-full px-6 text-sm font-semibold" data-testid="web-save">Save website</button>
    {views && <section className="glass rounded-2xl p-4" data-testid="web-pageviews"><h2 className="font-serif text-xl">Page views (no cookies)</h2>
      <div className="mt-2 grid gap-4 sm:grid-cols-2"><ul className="text-sm">{views.days.map((d) => <li key={d.day} className="flex justify-between border-b border-white/60 py-1"><span>{d.day}</span><b>{d.views}</b></li>)}</ul>
        <ul className="text-sm">{views.top.map((d) => <li key={d.path} className="flex justify-between gap-2 border-b border-white/60 py-1"><span className="break-all">{d.path}</span><b>{d.views}</b></li>)}</ul></div></section>}
  </div>;
}

// EXP1: Experience Centre — Off / Marine / All (default Off) + where its media is hosted
function ExperienceSetting({ settings, onSaved }) {
  const [base, setBase] = useState(settings.experience_media_base || "");
  const [tour, setTour] = useState(settings.experience_tour_url || "");
  const save = (body, msg) => api.patch("/site/settings", body).then((r) => { onSaved(r.data); toast.success(msg); }).catch((e) => toast.error(errMsg(e)));
  const mode = settings.experience_mode || "off";
  return <section className="glass space-y-3 rounded-2xl p-4" data-testid="web-experience">
    <h2 className="font-serif text-xl">Experience Centre</h2>
    <p className="text-sm text-ink/70" data-testid="web-exp-scope">Preview only. The live site always stays Off until the owner approves a release.</p>
    <div className="flex flex-wrap gap-2">{[["off", "Off"], ["marine", "Marine"], ["all", "All"]].map(([v, l]) => <button key={v} type="button" onClick={() => save({ experience_mode: v }, `Experience Centre: ${l}`)} aria-pressed={mode === v}
      className={`min-h-[44px] rounded-full px-5 text-sm font-semibold ${mode === v ? "bg-[#1C6E9E] text-white" : "bg-white/70 text-ink"}`} data-testid={`web-exp-${v}`}>{l}</button>)}</div>
    <p className="text-xs text-ink/60">Off hides every /experience page, its menu link and its sitemap entries.</p>
    <div className="flex flex-wrap items-end gap-2"><label className="block min-w-[280px] flex-1 text-sm font-semibold text-ink/70">Media library address (HTTPS root; files open from …/marine/&lt;file&gt;)
      <input value={base} onChange={(e) => setBase(e.target.value)} placeholder="https://media.example.com/v1" className="mt-1 block h-12 w-full rounded-2xl border border-white/70 bg-white/70 px-3 text-sm" data-testid="web-exp-media-base" /></label>
      <button type="button" onClick={() => save({ experience_media_base: base.trim() }, "Media address saved")} className="min-h-[44px] rounded-full bg-white/80 px-5 text-sm font-semibold" data-testid="web-exp-media-save">Save address</button></div>
    <div className="flex flex-wrap items-end gap-2"><label className="block min-w-[280px] flex-1 text-sm font-semibold text-ink/70">Hosted tour link (optional, https)
      <input value={tour} onChange={(e) => setTour(e.target.value)} placeholder="https://tour.example.com/" className="mt-1 block h-12 w-full rounded-2xl border border-white/70 bg-white/70 px-3 text-sm" data-testid="web-exp-tour-url" /></label>
      <button type="button" onClick={() => save({ experience_tour_url: tour.trim() }, tour.trim() ? "Hosted tour link saved" : "Hosted tour link cleared")} className="min-h-[44px] rounded-full bg-white/80 px-5 text-sm font-semibold" data-testid="web-exp-tour-save">Save link</button></div>
    {!settings.experience_media_base && settings.experience_tour_url && mode !== "off" && <p className="text-sm text-ink/70" data-testid="web-exp-tour-note">While there is no media address, /experience/marine shows this hosted tour with its 9 views.</p>}
    {!settings.experience_media_base && !settings.experience_tour_url && mode !== "off" && <p className="text-sm text-amber-900" data-testid="web-exp-no-media">No media address yet. The overview, rooms, drawings and planner work; media views say "This view is being prepared".</p>}
  </section>;
}
