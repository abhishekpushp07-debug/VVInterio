import { GROUPS } from "./config";

// LG.21: which area's silk tint a staff page wears (sidebar group by longest matching path, then known detail prefixes)
const PATHS = GROUPS.flatMap((g) => g.items.filter((l) => !l.to.includes("?")).map((l) => [l.to, g.id])).sort((a, b) => b[0].length - a[0].length);
const EXTRA = [["/families", "sell"], ["/leads", "sell"], ["/projects", "sell"], ["/estimates", "sell"], ["/visits", "today"], ["/book", "sell"],
  ["/masters", "societies"], ["/societies", "societies"], ["/flat-types", "societies"], ["/recently-deleted", "societies"], ["/sites", "societies"], ["/layouts", "societies"],
  ["/library", "design"], ["/woa", "design"], ["/studio/designs", "design"], ["/indesign", "design"], ["/design-studio", "design"], ["/packages", "design"], ["/category", "design"],
  ["/studio", "setup"], ["/people", "setup"]];

export function areaFor(path) {
  const hit = (p) => path === p || path.startsWith(`${p}/`);
  return (PATHS.find(([p]) => p !== "/studio" && hit(p)) || EXTRA.find(([p]) => hit(p)) || [null, "today"])[1];
}
