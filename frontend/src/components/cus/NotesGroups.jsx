import { useEffect, useState } from "react";
import { api } from "../../lib/api";

// NOTE2 — notes grouped step › room (points numbered, item notes beside their item); used by the Summary, the profile Overview and Confirmed selections
export function NotesGroups({ groups, testid = "note2-groups" }) {
  return <div className="space-y-4" data-testid={testid}>{groups.map((g) => <div key={g.step} data-testid={`${testid}-step-${g.step}`}>
    <p className="font-serif text-xl text-ink">{g.label}</p>
    {g.rooms.map((c) => <div key={c.room} className="mt-1.5 pl-1" data-testid={`${testid}-${g.step}-${c.room}`}>
      <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-ink/50">{c.name}</p>
      {c.points.length > 0 && <ol className="mt-1 list-decimal space-y-0.5 pl-5 text-sm text-ink">{c.points.map((p, i) => <li key={i} className="whitespace-pre-wrap">{p}</li>)}</ol>}
      {c.items.length > 0 && <ul className="mt-1 space-y-0.5 text-sm text-ink">{c.items.map((i) => <li key={i.key} data-testid={`${testid}-item`}><span className="font-semibold">{i.title}</span> — <span className="whitespace-pre-wrap">{i.text}</span></li>)}</ul>}
    </div>)}
  </div>)}</div>;
}

export function FamilyNotes({ fid, className = "glass rounded-[26px] p-5" }) {  // profile Overview: the live notes (staff only — the API refuses others)
  const [d, setD] = useState(null);
  useEffect(() => { api.get(`/note2/families/${fid}`).then((r) => setD(r.data)).catch(() => setD({ flats: [] })); }, [fid]);
  const flats = (d?.flats || []).filter((f) => f.groups.length);
  if (!flats.length) return null;
  return <section className={className} data-testid="note2-profile-live">
    <h2 className="mb-2 text-base font-semibold md:text-lg">Meeting notes</h2>
    {flats.map((f) => <NotesGroups key={f.unit_id} groups={f.groups} testid={`note2-profile-${f.unit_id}`} />)}
  </section>;
}
