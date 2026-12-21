// INSP6: World of Aesthetics category search (names + synonyms) and the main-items-first order — same lists and rules as frontend/src/lib/catsearch.js.
const MAIN: [string, string[]][] = [
  ["sofa", ["sofa", "sofas", "couch", "couches", "sectional", "sectionals", "settee"]],
  ["tv", ["tv", "tv unit", "tv cabinet", "tv panel", "tv console", "television", "media wall"]],
  ["bed", ["bed", "beds", "bed frame"]],
  ["headboard", ["headboard", "headboards"]],
  ["ceiling", ["false ceiling", "ceiling", "ceilings"]],
  ["kitchen", ["kitchen", "kitchens", "modular kitchen"]],
  ["wardrobe", ["wardrobe", "wardrobes", "almirah", "almirahs", "closet"]],
  ["dining", ["dining", "dining table", "dining chair"]],
  ["pooja", ["pooja", "puja", "mandir", "temple"]],
  ["study", ["study", "desk", "desks", "study table"]],
  ["crockery", ["crockery", "crockery unit"]],
  ["shoe", ["shoe", "shoes", "shoe rack", "shoe cabinet"]],
];
const MORE: [string, string[]][] = [  // synonyms for the rest (search only; order unchanged)
  ["vanity", ["vanity", "bathroom vanity", "basin"]], ["mirror", ["mirror", "mirrors"]], ["rug", ["rug", "rugs", "carpet", "dhurrie"]], ["curtain", ["curtain", "curtains", "blind", "blinds", "drapes"]],
  ["light", ["light", "lights", "lighting", "lamp", "lamps", "chandelier", "pendant"]], ["chair", ["chair", "chairs", "armchair", "recliner"]], ["coffee", ["coffee table", "centre table", "center table"]],
  ["bedside", ["bedside", "nightstand", "side table"]], ["wall", ["wall", "panel", "panelling", "cladding", "wallpaper"]], ["art", ["art", "painting", "frame", "frames"]],
  ["decor", ["decor", "vase", "vases", "accessories"]], ["plant", ["plant", "plants", "planter"]], ["foyer", ["foyer", "entryway", "console"]], ["bar", ["bar", "bar unit", "bar cart"]],
];
const ALL = [...MAIN, ...MORE];
const words = (s: unknown) => String(s || "").toLowerCase().match(/[a-z0-9]+/g) || [];
const keyOf = (name: string) => { const t = new Set(words(name)); return ALL.find(([k]) => t.has(k) || (k === "ceiling" && t.has("ceilings")))?.[0]; };

export function mainRank(name: string) {
  const t = new Set(words(name));
  const i = MAIN.findIndex(([, syn]) => syn.some((w) => !w.includes(" ") && t.has(w)));
  return i < 0 ? MAIN.length : i;
}

export const orderMain = <T,>(list: T[], nameOf: (x: T) => string) => list.map((x, i) => [x, i] as const)
  .sort((a, b) => mainRank(nameOf(a[0])) - mainRank(nameOf(b[0])) || a[1] - b[1]).map(([x]) => x);

export function matchCat(name: string, q: string) {
  const s = String(q || "").toLowerCase().trim().replace(/\s+/g, " ");
  if (!s) return true;
  const n = String(name || "").toLowerCase();
  if (n.includes(s)) return true;
  const hit = ALL.filter(([, syn]) => syn.some((w) => w.startsWith(s) || s === w || s.startsWith(`${w} `))).map(([k]) => k);
  if (!hit.length) return false;
  const t = new Set(words(name));
  const k = keyOf(name);
  return hit.some((h) => h === k || t.has(h) || ALL.find(([x]) => x === h)![1].some((w) => !w.includes(" ") && t.has(w)));
}

export const filterCats = <T extends { name: string }>(list: T[], q: string) => orderMain(list.filter((x) => matchCat(x.name, q)), (x) => x.name);
