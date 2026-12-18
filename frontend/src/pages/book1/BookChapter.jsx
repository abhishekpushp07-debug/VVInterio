import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg, media } from "../../lib/api";
import { BookReader } from "./BookReader";
import ReviewChapter from "../p7/ReviewChapter";

// BOOK1: the Summary chapter as a book; staff can switch back to the old list Summary
export default function BookChapter({ fid, unitId, onPage, listProps }) {
  const [book, setBook] = useState(null);
  const [list, setList] = useState(false);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.get(`/book/families/${fid}`, { params: { unit_id: unitId } }).then((r) => setBook(r.data)).catch((e) => toast.error(errMsg(e))); }, [fid, unitId]);
  const download = async () => {
    setBusy(true);
    try {
      const r = await api.get(`/book/families/${fid}/pdf`, { params: { unit_id: unitId }, responseType: "blob" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(r.data); a.download = `${book.family} - Your beautiful home.pdf`; a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    } catch (e) { toast.error("The book could not be made. Please try again."); } finally { setBusy(false); }
  };
  if (list) return <div className="space-y-4"><div className="mx-auto flex max-w-[1180px] justify-end"><button type="button" onClick={() => { setList(false); }} className="rounded-full border border-[#C9BBA6] px-4 py-2 text-sm hover:bg-white" data-testid="book-view-btn">Book view</button></div>
    <ReviewChapter fid={fid} unitId={unitId} {...listProps} /></div>;
  if (!book) return <div className="mx-auto aspect-[297/210] max-w-[1180px] animate-pulse rounded-[6px] bg-[#EFE8DC]" data-testid="book-loading" />;
  return <BookReader book={book} img={(id) => media(id, "large")} himg={(h) => (h?.asset_id ? media(h.asset_id, "large") : h?.img || null)} onPage={onPage}
    onList={() => { setList(true); onPage?.(null); }} onDownload={download} downloading={busy} />;
}
