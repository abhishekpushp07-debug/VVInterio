// Exact web payloads for hearts (pages/insp2/InspirationChapter.jsx heart, pool1/PoolTab.jsx heartPick, insp1/BoardGallery.jsx heartBoard).
// All three are PATCH /families/{fid}/selection op "insp_heart" with a JSON string value; "off" note removes it.
import { api } from "@/src/api";

export type Fam = { id: string; name: string; unit_id?: string | null };
export const HEART_FAIL = "Couldn't save — try again";
export const captionOf = (x: any) => x.caption || `${x.category} · ${x.room}`;
// pages/insp2/specGroups.js provenance
export const provenance = (x: any) => x.origin_label || ({ "From this flat": "Made for this flat", "From this home": "Made for this home" } as Record<string, string>)[x.from]
  || (x.from?.startsWith("From tower") ? "Made for this tower" : x.from?.startsWith("From project") ? "Made for this project" : x.from || "");

async function send(fam: Fam, unit_id: string, version: number, on: boolean, value: object) {
  await api(`/families/${fam.id}/selection`, { method: "PATCH", body: { unit_id, version, op: "insp_heart", note: on ? undefined : "off", value: JSON.stringify(value) } });
}

async function hearts(fam: Fam) {
  const h = await api(`/insp2/families/${fam.id}/hearts`, { params: { unit_id: fam.unit_id } });
  if (h.version == null || !h.unit_id) throw new Error("Link a flat to this family to save hearts");
  return h;
}

export async function heartSpecific(fam: Fam, x: any, on: boolean) {
  const h = await hearts(fam);
  await send(fam, h.unit_id, h.version, on, { kind: "specific", id: x.id, title: captionOf(x), asset_id: x.asset_id });
}

export async function heartBoard(fam: Fam, b: any, on: boolean) {
  const f = await api(`/families/${fam.id}/favourites`, { params: { unit_id: fam.unit_id } });
  await send(fam, f.unit_id, f.version, on, { kind: "poster", id: b.render_id, title: `${b.title} · ${b.room || ""}`, asset_id: b.asset_id });
}

export async function heartPool(fam: Fam, x: any, on: boolean) {
  if (x.kind === "board") return heartBoard(fam, { ...x, room: x.room || "" }, on);
  const h = await hearts(fam);
  const v = x.source === "home" ? { kind: "specific", id: x.id } : { kind: "picture", id: x.key, picture_id: x.key.startsWith("pic:") ? x.id : undefined };
  await send(fam, h.unit_id, h.version, on, { ...v, title: x.title, asset_id: x.asset_id, img: x.asset_id ? undefined : x.large });
}

export const loadHeartKeys = (fam: Fam) => api(`/insp2/families/${fam.id}/hearts`, { params: { unit_id: fam.unit_id } }).then((r) => new Set<string>(r.keys)).catch(() => new Set<string>());
