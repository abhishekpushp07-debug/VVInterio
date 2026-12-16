import { ExternalLink, Monitor, MoreHorizontal, NotebookPen, Settings2, Share2, StickyNote } from "lucide-react";
import { useState } from "react";
import { NoteDialog, ShareDialog } from "./ShareNote";
import { DropdownMenu, DropdownMenuCheckboxItem, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger } from "../ui/dropdown-menu";

// SIM2 REQ-987: staff-only tools live behind "⋯" so each chapter keeps ≤3 main buttons
export function StaffMenu({ s, fid, unitId, patch, showTv, staff }) {
  const item = "min-h-[44px] cursor-pointer gap-2";
  const [dlg, setDlg] = useState(null);
  return <><DropdownMenu modal={false}>
    <DropdownMenuTrigger asChild><button type="button" aria-label="Staff tools" className="glass inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-full text-ink transition-transform duration-200 hover:-translate-y-0.5" data-testid="present-staff-menu"><MoreHorizontal className="h-5 w-5" /></button></DropdownMenuTrigger>
    <DropdownMenuContent align="end" className="z-50 w-64 rounded-2xl border border-white/70 bg-white/95 text-ink shadow-xl backdrop-blur-xl" data-testid="present-staff-menu-content">
      <DropdownMenuLabel className="text-xs text-ink/55">Staff tools</DropdownMenuLabel>
      <DropdownMenuItem className={item} onSelect={showTv} data-testid="show-on-tv-btn"><Monitor className="h-4 w-4" />Show on TV</DropdownMenuItem>
      {s.prices_control && <DropdownMenuCheckboxItem className="min-h-[44px] cursor-pointer" checked={!!s.show_prices} onCheckedChange={(x) => patch({ show_prices: x })} data-testid="present-show-prices">Show prices</DropdownMenuCheckboxItem>}
      <DropdownMenuCheckboxItem className="min-h-[44px] cursor-pointer" checked={!!s.phone_only} onCheckedChange={(x) => patch({ phone_only: x })} data-testid="present-phone-only">Phone only (hide the side panel)</DropdownMenuCheckboxItem>
      <DropdownMenuSeparator />
      <DropdownMenuItem className={item} onSelect={() => setDlg("share")} data-testid="present-share"><Share2 className="h-4 w-4" />Share with the family</DropdownMenuItem>
      <DropdownMenuItem className={item} onSelect={() => setDlg("note")} data-testid="present-note"><StickyNote className="h-4 w-4" />Meeting note</DropdownMenuItem>
      <DropdownMenuItem className={item} onSelect={() => window.open(`/families/${fid}`, "_blank")} data-testid="present-staff-notes"><NotebookPen className="h-4 w-4" />Family notes &amp; timeline<ExternalLink className="ml-auto h-3.5 w-3.5" /></DropdownMenuItem>
      {staff && unitId && <DropdownMenuItem className={item} onSelect={() => window.open(`/add/flats/${unitId}`, "_blank")} data-testid="present-staff-advanced"><Settings2 className="h-4 w-4" />Flat setup (advanced)<ExternalLink className="ml-auto h-3.5 w-3.5" /></DropdownMenuItem>}
    </DropdownMenuContent>
  </DropdownMenu>
  <ShareDialog open={dlg === "share"} onOpenChange={(o) => setDlg(o ? "share" : null)} fid={fid} unitId={unitId} />
  <NoteDialog open={dlg === "note"} onOpenChange={(o) => setDlg(o ? "note" : null)} fid={fid} unitId={unitId} /></>;
}
