import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, media } from "../lib/api";
import { BookReader } from "../pages/book1/BookReader";
import { Badge, Versions, downloadVersion, usePdfOn, useHub } from "./ChooseHub";
import { DraftTools, YourChoices } from "./BookDraft";

// PRE5 — Summary for VV flats: the latest confirmed version's book (frozen) with "Download book (PDF)" and earlier versions; before Confirm, a calm note.
export function VvSummary({ sid, onPage, onDraftPage, fid, unitId, family, fallback }) {
  const { d } = useHub(sid);
  const [book, setBook] = useState(null);
  const [busy, setBusy] = useState(false);
  const pdf = usePdfOn();
  const n = pdf && d?.version?.n;
  useEffect(() => { if (n) api.get(`/card1/${sid}/versions/${n}`).then((r) => setBook(r.data)).catch(() => setBook({ failed: true })); }, [sid, n]);
  if (!d) return <div className="mx-auto mt-8 aspect-[297/210] max-w-[1180px] animate-pulse rounded-[6px] bg-[#EFE8DC]" data-testid="vv-summary-loading" />;
  if (!d.vv) return fallback;
  if (!pdf) return <main className="mt-8 space-y-8" data-testid="vv-summary"><YourChoices sid={sid} /></main>;  // MEET3: no book / draft / PDF in the meeting while "PDF in meeting" is off
  const tools = <><YourChoices sid={sid} /><DraftTools sid={sid} fid={fid} unitId={unitId} family={family} onDraftPage={onDraftPage} /></>;  // BOOK2: any time, before or after Confirm
  if (!n) return <main className="mt-8 space-y-8" data-testid="vv-summary-pending">{tools}
    <p className="mx-auto max-w-[1180px] text-sm text-[#7A7065]" data-testid="vv-summary-pending-note">Confirm in Heart to make a version — until then the book is a Draft.</p></main>;
  const dl = async () => { setBusy(true); try { await downloadVersion(sid, n, book?.family); } catch { toast.error("Couldn't download — try again"); } finally { setBusy(false); } };
  return <main className="mt-8 space-y-6" data-testid="vv-summary">
    {tools}
    <div className="mx-auto flex max-w-[1180px] flex-wrap items-center justify-end gap-2"><Badge v={d.version} /><Versions sid={sid} d={d} name={book?.family} /></div>
    {book?.failed ? <p className="mx-auto max-w-[1180px] rounded-3xl bg-white/70 px-6 py-8 text-center text-sm text-ink/65" data-testid="version-book-error">Couldn't open the book — refresh to try again</p>
      : book ? <BookReader book={book} img={(id) => media(id, "large")} himg={(h) => (h?.asset_id ? media(h.asset_id, "large") : h?.img || null)} onPage={onPage} onDownload={pdf ? dl : undefined} downloading={busy} downloadLabel="Download book (PDF)" />
      : <div className="mx-auto grid aspect-[297/210] max-w-[1180px] animate-pulse place-items-center rounded-[6px] bg-[#EFE8DC] text-sm text-ink/55" data-testid="version-book-loading">Opening the book…</div>}
  </main>;
}

// SEL1: older families confirm too — Summary opens on their latest version's frozen book (Download + earlier versions)
export function OlderVersion({ sid, onPage }) {
  const { d } = useHub(sid);
  const [book, setBook] = useState(null);
  const [busy, setBusy] = useState(false);
  const pdf = usePdfOn();
  const n = pdf && d?.older && d.version?.n;
  useEffect(() => { if (n) api.get(`/card1/${sid}/versions/${n}`).then((r) => setBook(r.data)).catch(() => setBook({ failed: true })); }, [sid, n]);
  if (!n) return null;
  const dl = async () => { setBusy(true); try { await downloadVersion(sid, n, book?.family); } catch { toast.error("Couldn't download — try again"); } finally { setBusy(false); } };
  return <section className="mb-10 space-y-4" data-testid="older-version">
    <div className="mx-auto flex max-w-[1180px] flex-wrap items-center justify-end gap-2"><Badge v={d.version} /><Versions sid={sid} d={d} name={book?.family} /></div>
    {book?.failed ? <p className="mx-auto max-w-[1180px] rounded-3xl bg-white/70 px-6 py-8 text-center text-sm text-ink/65" data-testid="version-book-error">Couldn't open the book — refresh to try again</p>
      : book ? <BookReader book={book} img={(id) => media(id, "large")} himg={(h) => (h?.asset_id ? media(h.asset_id, "large") : h?.img || null)} onPage={onPage} onDownload={pdf ? dl : undefined} downloading={busy} downloadLabel="Download book (PDF)" />
      : <div className="mx-auto grid aspect-[297/210] max-w-[1180px] animate-pulse place-items-center rounded-[6px] bg-[#EFE8DC] text-sm text-ink/55" data-testid="version-book-loading">Opening the book…</div>}
  </section>;
}
