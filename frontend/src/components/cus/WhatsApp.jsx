import { useState } from "react";
import { Link2, MessageCircle } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { QuietButton } from "../glass";

export const NO_MOBILE = "Add a mobile number first";

// Staff tap → the API builds the wa.me link and logs the tap; WhatsApp opens in a new tab. Nothing is sent by VV.
async function openWa(path, body, onLogged) {
  const w = window.open("about:blank", "_blank");
  try {
    const { data } = await api.post(path, body);
    if (w) { w.opener = null; w.location.href = data.url; } else window.location.href = data.url;
    onLogged && onLogged(data);
    return data;
  } catch (e) {
    w && w.close();
    toast.error(errMsg(e));
    return null;
  }
}

export function WaReminder({ fid, milestoneId, ok, onLogged, testid, label = "WhatsApp reminder" }) {
  const [busy, setBusy] = useState(false);
  const tap = async (e) => { e.stopPropagation(); setBusy(true); await openWa(`/cus4/families/${fid}/whatsapp/reminder`, { milestone_id: milestoneId || null }, onLogged); setBusy(false); };
  return (
    <span className="inline-flex flex-col items-start">
      <QuietButton onClick={tap} disabled={!ok || busy} className="min-h-[44px]" data-testid={testid} title={ok ? "Opens WhatsApp with a polite message. Nothing is sent until you press send." : NO_MOBILE}>
        <MessageCircle className="h-4 w-4" />{label}
      </QuietButton>
      {!ok && <span className="mt-1 text-xs text-ink/55" data-testid={`${testid}-no-mobile`}>{NO_MOBILE}</span>}
    </span>
  );
}

const until = (iso) => new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "short", timeZone: "Asia/Kolkata" });

export function ShareReceipt({ p, ok, onLogged }) {
  const [links, setLinks] = useState(null);
  const loadLinks = () => api.get(`/cus4/payments/${p.id}/shares`).then((r) => setLinks(r.data.shares)).catch((e) => toast.error(errMsg(e)));
  const share = async () => { const d = await openWa(`/cus4/payments/${p.id}/share`, {}, onLogged); if (d) loadLinks(); };
  const revoke = async (sid) => {
    try { const r = await api.post(`/cus4/payments/${p.id}/shares/${sid}/revoke`); setLinks(r.data.shares); toast.success("Link revoked"); onLogged && onLogged(); } catch (e) { toast.error(errMsg(e)); }
  };
  const active = (links || []).filter((s) => s.active);
  return (
    <span className="inline-flex flex-wrap items-center gap-2">
      <QuietButton onClick={share} disabled={!ok} className="min-h-[44px]" data-testid={`receipt-wa-${p.receipt_no}`} title={ok ? "Opens WhatsApp with the receipt and a private 7-day link" : NO_MOBILE}>
        <MessageCircle className="h-4 w-4" />Share on WhatsApp
      </QuietButton>
      <QuietButton onClick={loadLinks} className="min-h-[44px]" data-testid={`receipt-links-${p.receipt_no}`}><Link2 className="h-4 w-4" />Links</QuietButton>
      {links && !active.length && <span className="text-xs text-ink/55" data-testid={`receipt-links-none-${p.receipt_no}`}>No active links</span>}
      {active.map((s) => (
        <span key={s.id} className="inline-flex items-center gap-1 text-xs text-ink/65" data-testid={`receipt-link-${s.id}`}>
          Active until {until(s.expires_at)}
          <QuietButton onClick={() => revoke(s.id)} className="min-h-[44px]" data-testid={`receipt-link-revoke-${s.id}`}>Revoke</QuietButton>
        </span>))}
    </span>
  );
}
