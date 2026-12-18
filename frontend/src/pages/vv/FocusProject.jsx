import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { PageHead } from "../../components/glass";
import { Switch } from "../../components/ui/switch";
import { useAuth } from "../../lib/auth";

export default function FocusProject() {
  const { user } = useAuth();
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/vv/focus").then((r) => setD(r.data)).catch(() => {}); }, []);
  if (user && user.role !== "Owner") return <p className="glass rounded-[22px] p-6 text-ink/70" data-testid="focus-no-access">Only the owner can change the focus project.</p>;
  if (!d) return null;
  const set = async (on) => {
    try { const r = await api.put("/vv/focus", { on }); setD(r.data); toast.success(`Focus project ${on ? "on" : "off"}`); } catch (e) { toast.error(errMsg(e)); }
  };
  return <div className="max-w-2xl">
    <PageHead eyebrow="Settings" title="Focus project" testid="focus-title" />
    <div className="glass flex items-start justify-between gap-6 rounded-[24px] p-6" data-testid="focus-card">
      <div>
        <div className="text-base font-semibold text-ink">Open on {d.name || "Veena Vatika"} first</div>
        <p className="mt-1.5 text-sm leading-relaxed text-ink/60">On: Studio home and the Present pickers start with this project. Off: everything works as before.</p>
        {!d.site_id && <p className="mt-2 text-xs text-ink/45" data-testid="focus-no-project">The project isn't created yet.</p>}
      </div>
      <Switch checked={d.on} onCheckedChange={set} disabled={user?.role !== "Owner"} data-testid="focus-switch" />
    </div>
  </div>;
}
