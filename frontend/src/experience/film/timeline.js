// Shared by both 24 fps exports. Chapter order is tied to the edit, not the directory order.
export const edit = ["living", "dining", "kitchen", "guest", "balcony", "master", "ensuite", "common"];
export const parts = [
  { code: "r", label: "Room", offset: 0 },
  { code: "s", label: "Storage", offset: 9 },
  { code: "c", label: "Ceiling", offset: 13 },
];

export function at(seconds) {
  const t = Math.floor(seconds);
  return [Math.floor(t / 60), t % 60].map(n => String(n).padStart(2, "0")).join(":");
}

export const start = i => 10 + 20 * i;

export function readCue(params) {
  const i = edit.indexOf(params.get("room"));
  if (i < 0) return params.get("part") === "plan" ? 170 : 0;
  return start(i) + (parts.find(p => p.code === params.get("part"))?.offset || 0);
}

export function sceneAt(seconds) {
  if (seconds < 10) return 0;
  if (seconds >= 170) return 170;
  const base = start(Math.floor((seconds - 10) / 20));
  return base + (seconds >= base + 13 ? 13 : seconds >= base + 9 ? 9 : 0);
}

export function queryFor(seconds) {
  if (seconds >= 170) return { part: "plan" };
  if (seconds < 10) return {};
  const i = Math.floor((seconds - 10) / 20);
  const offset = sceneAt(seconds) - start(i);
  return { room: edit[i], ...(offset ? { part: offset === 9 ? "s" : "c" } : {}) };
}

// Native, user-activated captions give an alternative to the film's embedded labels.
export function captionsFor(rooms) {
  const cues = [[0, "[Instrumental music]\nMarine · Measured apartment plan"]];
  edit.forEach((slug, i) => {
    const r = rooms.find(room => room.slug === slug);
    if (!r) return;
    const t = start(i);
    cues.push([t, `${r.name} · ${r.area} ft²\n${r.dims}`],
      [t + 9, `${r.name} · Storage`], [t + 13, `${r.name} · Ceiling`],
      [t + 16.5, `${r.name} · Detail`]);
  });
  cues.push([170, "Marine · Furnished apartment plan"]);
  const stamp = t => "00:" + at(t) + (t % 1 ? ".500" : ".000");
  const vtt = cues.map(([t, text], i) => stamp(t) + " --> " +
    stamp(cues[i + 1]?.[0] ?? 180) + "\n" + text).join("\n\n");
  return "data:text/vtt;charset=utf-8," + encodeURIComponent("WEBVTT\n\n" + vtt + "\n");
}
