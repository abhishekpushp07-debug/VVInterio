import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, media } from "../lib/api";
import { BookReader } from "../pages/book1/BookReader";
import { PicksStrip } from "./PicksStrip";
import { Badge, Versions, downloadVersion, useHub } from "./ChooseHub";

// PRE5 — Summary for VV flats: the latest confirmed version's book (frozen) with "Download book (PDF)" and earlier versions; before Confirm, a calm note.
export function VvSummary({ sid, onPage, fallback }) {
  const { d } = useHub(sid);
  const [book, setBook] = useState(null);
  const [busy, setBusy] = useState(false);
  const n = d?.version?.n;
  useEffect(() => { if (n) api.get(`/card1/${sid}/versions/${n}`).then((r) => setBook(r.data)).catch(() => setBook(null)); }, [sid, n]);
  if (!d) return <div className="mx-auto mt-8 aspect-[297/210] max-w-[1180px] animate-pulse rounded-[6px] bg-[#EFE8DC]" data-testid="vv-summary-loading" />;
  if (!d.vv) return fallback;
  if (!n) return <main className="mt-8 space-y-6" data-testid="vv-summary-pending"><PicksStrip sid={sid} testid="p3-picks-summary" />
    <div className="grid min-h-[280px] place-items-center rounded-[20px] border border-dashed border-[#C9BBA6]"><p className="px-6 text-center font-serif text-2xl italic text-[#7A7065] sm:text-3xl" data-testid="vv-summary-pending-note">Your selections will appear here after confirmation</p></div></main>;
  const dl = async () => { setBusy(true); try { await downloadVersion(sid, n, book?.family); } catch { toast.error("Couldn't download — try again"); } finally { setBusy(false); } };
  return <main className="mt-8 space-y-4" data-testid="vv-summary">
    <PicksStrip sid={sid} testid="p3-picks-summary" />
    <div className="mx-auto flex max-w-[1180px] flex-wrap items-center justify-end gap-2"><Badge v={d.version} /><Versions sid={sid} d={d} name={book?.family} /></div>
    {book ? <BookReader book={book} img={(id) => media(id, "large")} himg={(h) => (h?.asset_id ? media(h.asset_id, "large") : h?.img || null)} onPage={onPage} onDownload={dl} downloading={busy} downloadLabel="Download book (PDF)" />
      : <div className="mx-auto aspect-[297/210] max-w-[1180px] animate-pulse rounded-[6px] bg-[#EFE8DC]" />}
  </main>;
}
