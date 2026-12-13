import { useState } from "react";
import { api, errMsg } from "../lib/api";

const inp = "h-11 w-20 rounded-xl border border-sand bg-white/80 px-3 text-sm";

export const CheckFit = ({ itemKey }) => {
  const [l, setL] = useState("10");
  const [w, setW] = useState("8");
  const [r, setR] = useState(null);
  const [err, setErr] = useState("");
  const run = () => (!(Number(l) >= 1 && Number(l) <= 60 && Number(w) >= 1 && Number(w) <= 60)
    ? (setR(null), setErr("Enter room length and width between 1 and 60 ft"))
    : api.post("/growth/check-fit", { key: itemKey, room_l_ft: Number(l), room_w_ft: Number(w) })
    .then((x) => { setR(x.data); setErr(""); }).catch((e) => { setR(null); setErr(errMsg(e)); }));
  return (
    <div className="mt-6 rounded-2xl border border-sand bg-white/50 p-4" data-testid="check-fit">
      <p className="text-sm font-semibold text-forest">Check fit <span className="font-normal text-ink/60">· planning only</span></p>
      <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
        <input className={inp} value={l} onChange={(e) => setL(e.target.value)} inputMode="decimal" aria-label="Room length (ft)" data-testid="check-fit-length" />
        <span>×</span>
        <input className={inp} value={w} onChange={(e) => setW(e.target.value)} inputMode="decimal" aria-label="Room width (ft)" data-testid="check-fit-width" />
        <span>ft</span>
        <button onClick={run} className="min-h-[44px] rounded-full bg-forest px-5 text-sm font-semibold text-white transition-opacity hover:opacity-90" data-testid="check-fit-run">Check fit</button>
      </div>
      {r && <p className="mt-3 text-sm" data-testid="check-fit-result"><b>{r.verdict}</b>{r.footprint_cm.length > 0 && ` — ${r.footprint_cm.join(" × ")} cm footprint, ${r.clearance_cm} cm clearance`} ({r.basis}). {r.label}.</p>}
      {r?.note && <p className="mt-1 text-xs text-ink/70" data-testid="check-fit-note">{r.note}</p>}
      {err && <p className="mt-3 text-sm text-red-700" data-testid="check-fit-error">{err}</p>}
    </div>
  );
};
