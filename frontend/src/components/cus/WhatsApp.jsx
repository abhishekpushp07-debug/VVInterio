import { useState } from "react";
import { Link2, MessageCircle, X } from "lucide-react";
import { toast } from "sonner";
import { api, errMsg } from "../../lib/api";
import { QuietButton } from "../glass";

export const NO_MOBILE = "Add a mobile number first";

// Staff tap → the API builds the wa.me link and logs the tap; WhatsApp opens in a new tab. Nothing is sent by VV.
export async function openWa(path, body, onLogged) {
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

const istDay = (d) => new Date(d).toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
export function remindedText(iso) {
  if (!iso) return "";
  const days = Math.round((new Date(istDay(Date.now())) - new Date(istDay(iso))) / 864e5);
  return days <= 0 ? "Reminded today" : days === 1 ? "Reminded yesterday" : `Reminded ${days} days ago`;
}

export const PhoneHint = ({ missing }) => (missing ? <p className="text-sm text-ink/60" data-testid="wa-phone-missing">Add studio phone in Settings (Payments &amp; agreement) so reminders carry a number to call.</p> : null);

export function WaReminder({ fid, milestoneId, ok, onLogged, testid, label = "WhatsApp reminder", last }) {
  const [busy, setBusy] = useState(false);
  const [mine, setMine] = useState(null);
  const at = mine || last;
  const tap = async (e) => {
    e.stopPropagation();
    if (at && Date.now() - new Date(at).getTime() < 864e5 && !window.confirm("Reminded today already — open WhatsApp again?")) return;
    setBusy(true);
    const d = await openWa(`/cus4/families/${fid}/whatsapp/reminder`, { milestone_id: milestoneId || null }, onLogged);
    if (d) setMine(new Date().toISOString());
    setBusy(false);
  };
  return (
    <span className="inline-flex flex-col items-start">
      <QuietButton onClick={tap} disabled={!ok || busy} className="min-h-[44px]" data-testid={testid} title={ok ? "Opens WhatsApp with a polite message. Nothing is sent until you press send." : NO_MOBILE}>
        <MessageCircle className="h-4 w-4" />{label}
      </QuietButton>
      {!ok && <span className="mt-1 text-xs text-ink/55" data-testid={`${testid}-no-mobile`}>{NO_MOBILE}</span>}
      {ok && at && <span className="mt-1 text-xs text-ink/55" data-testid={`${testid}-last`}>{remindedText(at)}</span>}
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

export function ThankYouPrompt({ p, ok, onLogged, onClose }) {
  const send = async () => { const d = await openWa(`/cus4/payments/${p.id}/thanks`, {}, onLogged); if (d) onClose(); };
  return (
    <div className="glass mb-3 flex flex-wrap items-center gap-3 rounded-2xl p-4" data-testid="wa-thanks-prompt">
      <span className="text-sm text-ink">Payment {p.receipt_no} recorded. Say thank you?</span>
      <QuietButton onClick={send} disabled={!ok} className="min-h-[44px]" data-testid="wa-thanks-send" title={ok ? "Opens WhatsApp with a thank-you and the private receipt link" : NO_MOBILE}>
        <MessageCircle className="h-4 w-4" />Send thank-you on WhatsApp
      </QuietButton>
      {!ok && <span className="text-xs text-ink/55">{NO_MOBILE}</span>}
      <button type="button" onClick={onClose} className="ml-auto inline-flex h-11 w-11 items-center justify-center rounded-full text-ink/60 hover:bg-white/60" aria-label="Dismiss" data-testid="wa-thanks-dismiss"><X className="h-4 w-4" /></button>
    </div>
  );
}

// POL1 P1.2: a sent quotation → private 7-day link + WhatsApp tap; links listed with revoke
export function ShareQuote({ q, onLogged }) {
  const [links, setLinks] = useState(null);
  const loadLinks = () => api.get(`/quotations/${q.id}/links`).then((r) => setLinks(r.data.links)).catch((e) => toast.error(errMsg(e)));
  const share = async () => { const d = await openWa(`/quotations/${q.id}/links`, {}, onLogged); if (d) loadLinks(); };
  const revoke = async (lid) => {
    try { await api.post(`/quotations/${q.id}/links/${lid}/revoke`); toast.success("Link revoked"); loadLinks(); onLogged && onLogged(); } catch (e) { toast.error(errMsg(e)); }
  };
  const active = (links || []).filter((s) => s.active);
  return (
    <span className="inline-flex flex-wrap items-center gap-2" data-testid="quote-share">
      <QuietButton onClick={share} className="min-h-[44px]" data-testid="quote-wa" title="Opens WhatsApp with a private 7-day link to this sent quotation. Nothing is sent until you press send.">
        <MessageCircle className="h-4 w-4" />Send on WhatsApp
      </QuietButton>
      {q.frozen && <QuietButton onClick={loadLinks} className="min-h-[44px]" data-testid="quote-links"><Link2 className="h-4 w-4" />Links</QuietButton>}
      {links && !active.length && <span className="text-xs text-ink/55" data-testid="quote-links-none">No active links</span>}
      {active.map((s) => (
        <span key={s.id} className="inline-flex items-center gap-1 text-xs text-ink/65" data-testid={`quote-link-${s.id}`}>
          Active until {until(s.expires_at)} · <span className={s.opened_at ? "font-semibold text-emerald-800" : ""} data-testid={`quote-link-opened-${s.id}`}>{s.opened_at ? `Opened ${new Date(s.opened_at).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit", timeZone: "Asia/Kolkata" })}` : "Not opened yet"}</span>
          <QuietButton onClick={() => revoke(s.id)} className="min-h-[44px]" data-testid={`quote-link-revoke-${s.id}`}>Revoke</QuietButton>
        </span>))}
    </span>
  );
}
