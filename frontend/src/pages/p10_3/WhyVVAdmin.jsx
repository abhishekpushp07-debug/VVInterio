import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Plus, Trash2 } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { Chip, PageHead, PrimaryButton, QuietButton } from "../../components/glass";

const field = "glass w-full rounded-xl px-3 py-2 text-sm";

export default function WhyVVAdmin() {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/why-vv").then((r) => setD((cur) => cur || r.data)).catch((e) => toast.error(errMsg(e))); }, []);
  if (!d) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const setB = (i, k, v) => setD({ ...d, blocks: d.blocks.map((b, j) => (j === i ? { ...b, [k]: v } : b)) });
  const setR = (i, k, v) => setD({ ...d, comparison: d.comparison.map((r, j) => (j === i ? { ...r, [k]: v } : r)) });
  const save = async () => { try { setD((await api.put("/why-vv", { blocks: d.blocks.map(({ key, title, body, items }) => ({ key, title, body, items })), comparison: d.comparison })).data); toast.success("Why VV saved"); } catch (e) { toast.error(errMsg(e)); } };
  return (
    <div className="space-y-6" data-testid="why-vv-admin">
      <PageHead eyebrow="Studio" title="Why VV" testid="why-vv-admin-title"><PrimaryButton onClick={save} data-testid="why-vv-save">Save</PrimaryButton></PageHead>
      <p className="text-sm text-ink/60">Blocks still saying "Edit me" stay off the public page. Write only what you can stand behind — no warranty numbers or brand partnerships unless they are real.</p>
      {d.blocks.map((b, i) => (
        <section key={b.key} className="glass space-y-2 rounded-3xl p-5" data-testid={`why-edit-${b.key}`}>
          <div className="flex items-center gap-2"><input value={b.title} onChange={(e) => setB(i, "title", e.target.value)} aria-label="Title" className={`${field} font-semibold`} data-testid={`why-title-${b.key}`} />
            <Chip tone={b.edited ? "ok" : "brass"} data-testid={`why-state-${b.key}`}>{b.edited ? "On public page" : "Edit me"}</Chip></div>
          <textarea value={b.body} onChange={(e) => setB(i, "body", e.target.value)} aria-label={`${b.title} text`} className={`${field} min-h-[90px]`} data-testid={`why-body-${b.key}`} />
          <input value={b.items.join(" | ")} onChange={(e) => setB(i, "items", e.target.value.split("|").map((x) => x.trimStart()))} placeholder="Bullet points separated by |" aria-label="Bullet points" className={field} data-testid={`why-items-${b.key}`} />
        </section>))}
      <section className="glass space-y-2 rounded-3xl p-5" data-testid="why-edit-comparison"><h2 className="display text-2xl">Factory-made vs local carpentry</h2>
        {d.comparison.map((r, i) => <div key={i} className="grid gap-2 sm:grid-cols-[1fr_1fr_1fr_44px]">{["aspect", "factory", "local"].map((k) => <input key={k} value={r[k]} onChange={(e) => setR(i, k, e.target.value)} placeholder={k} aria-label={k} className={field} data-testid={`why-row-${i}-${k}`} />)}
          <button type="button" onClick={() => setD({ ...d, comparison: d.comparison.filter((_, j) => j !== i) })} aria-label="Remove row" className="h-11 rounded-xl text-red-800 hover:bg-white/60"><Trash2 className="mx-auto h-4 w-4" /></button></div>)}
        <QuietButton onClick={() => setD({ ...d, comparison: [...d.comparison, { aspect: "", factory: "", local: "" }] })} data-testid="why-row-add"><Plus className="h-4 w-4" />Row</QuietButton></section>
    </div>
  );
}
