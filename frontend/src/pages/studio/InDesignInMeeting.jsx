import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { Toggle } from "../../components/kit";

// HOME H1: Owner switch "InDesign in meeting" (default OFF) — hides only the InDesign chapter; boards, vibes, hearts, versions and PDFs stay as they are
export function InDesignInMeeting({ testid = "indesign-in-meeting-setting" }) {
  const [on, setOn] = useState(null);
  useEffect(() => { api.get("/home1/settings").then((r) => setOn(r.data.indesign_in_meeting)).catch(() => {}); }, []);
  const set = async (v) => { try { const r = await api.patch("/home1/settings", { indesign_in_meeting: v }); setOn(r.data.indesign_in_meeting); toast.success(v ? "InDesign is back in meetings" : "InDesign is hidden in meetings"); } catch (e) { toast.error(errMsg(e)); } };
  if (on === null) return null;
  return <section className="glass flex flex-wrap items-center gap-4 rounded-[22px] p-5" data-testid={testid}>
    <Toggle checked={on} onChange={set} label="InDesign in meeting" testid={`${testid}-toggle`} />
    <div className="min-w-0 flex-1"><div className="font-semibold">InDesign in meeting</div>
      <p className="text-sm text-ink/60">Off: meetings show Home (the model's own design site) and no InDesign chapter. On: InDesign (Home ♥ boards and World of Vibes) shows again next to Home. Nothing in InDesign is changed or lost either way.</p></div>
  </section>;
}
