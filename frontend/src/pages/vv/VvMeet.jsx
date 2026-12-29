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
    <div className="flex h-14 flex-nowrap items-center gap-2 bg-[var(--vv-red)] px-3 text-white sm:h-auto sm:min-h-[56px] sm:flex-wrap sm:gap-3 sm:px-4 sm:py-2 lg:px-10 has-[#vv-meet-bar-slot:not(:empty)]:flex-nowrap" data-testid="vv-meet-bar">  {/* HRT1: one 56 px row on phones */}
      <button onClick={() => nav(profile)} aria-label="Back to profile" className="flex min-h-[44px] shrink-0 items-center gap-2 rounded-full bg-white/15 px-3 text-sm font-semibold hover:bg-white/25 sm:px-4" data-testid="vv-meet-back"><ArrowLeft className="h-4 w-4" /><span className="max-sm:hidden">Back to profile</span><span className="sm:hidden">Profile</span></button>
      <span className="min-w-0 truncate text-sm font-semibold sm:whitespace-normal sm:break-words md:text-base [[data-testid=vv-meet-bar]:has(#vv-meet-bar-slot:not(:empty))_&]:whitespace-nowrap" data-testid="vv-meet-title">Veena Vatika · {m.family} · {m.flat}</span>
      <div id="vv-meet-bar-slot" className="ml-auto flex shrink-0 items-center gap-2 empty:hidden" />  {/* HOME REQ-3075: the Home title + full screen sit here on a 1024 tablet */}
    </div>
    <Present vv={{ profile }} />
  </div>;
}
