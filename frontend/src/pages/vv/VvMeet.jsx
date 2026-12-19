import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import Present from "../p5/Present";

// VVC2 REQ-2097/2098: the meeting inside a red Veena Vatika bar — "Veena Vatika · <family> · <tower flat>" + Back to profile.
export default function VvMeet() {
  const { sid } = useParams();
  const nav = useNavigate();
  const [m, setM] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api.get(`/vv/meet/${sid}`).then((r) => setM(r.data)).catch((e) => setErr(errMsg(e))); }, [sid]);
  if (err) return <p className="m-6 rounded-2xl bg-white p-6" data-testid="vv-meet-error">{err}</p>;
  if (!m) return null;
  const profile = `/vv/customers/${m.family_id}?project=${m.project}`;
  return <div className="vv min-h-screen" data-testid="vv-meet">
    <div className="flex min-h-[56px] flex-wrap items-center gap-3 bg-[var(--vv-red)] px-4 py-2 text-white lg:px-10" data-testid="vv-meet-bar">
      <button onClick={() => nav(profile)} className="flex min-h-[44px] items-center gap-2 rounded-full bg-white/15 px-4 text-sm font-semibold hover:bg-white/25" data-testid="vv-meet-back"><ArrowLeft className="h-4 w-4" />Back to profile</button>
      <span className="min-w-0 break-words text-sm font-semibold md:text-base" data-testid="vv-meet-title">Veena Vatika · {m.family} · {m.flat}</span>
    </div>
    <Present vv={{ profile }} />
  </div>;
}
