import { router } from "expo-router";

import { api, errMsg } from "@/src/api";
import type { Tone } from "@/src/ui";

export const STATUS_TONE: Record<string, Tone> = { New: "blue", "In meeting": "blue", Selected: "amber", Confirmed: "neutral" };

// pages/p5/Families.jsx presentFamily (CUS1 REQ-1014/1015)
export async function startPresent(f: { id: string; flats?: unknown[] }, toast: (t: string, tone?: "info" | "error") => void) {
  try {
    if (!(f.flats || []).length) toast("Add their home to see what fits");
    const r = await api(`/families/${f.id}/present`, { method: "POST" });
    router.push(`/present/${r.id}`);
  } catch (e) {
    toast(errMsg(e), "error");
  }
}

// Hand-over objects to the player screen without putting long URLs in the route
let pending: any = null;
export const setPlayable = (x: any) => (pending = x);
export const getPlayable = () => pending;

// components/fm1/Walkthrough.jsx isFilm: a direct film file plays natively (seek), anything else is a walkthrough page
export const isFilm = (src?: string | null) => /\.(mp4|m4v|webm|mov)(\?|$)/i.test(src || "");

export type Playable = { kind: "film" | "tour"; title: string; src?: string; video_id?: string; rooms?: { name: string; src: string }[]; tour_id?: string; film_id?: string; poster?: string };
