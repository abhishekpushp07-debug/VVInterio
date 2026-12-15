// Public URLs follow the current host. Only the integrator changes the media prefix.
export const base = '/experience/marine';
// EXP2 resolver: one Owner-controlled HTTPS library root per environment (public site config, optional
// REACT_APP_EXPERIENCE_MEDIA_BASE default). URL = <mediaBase>/marine/<file>. Invalid or empty base = no media.
const FILES = new Set(["Marine-1080p.mp4", "Marine-720p.mp4", "Marine_360_Plan.pdf", "Marine_Plan.pdf", "Marine_Start_Here.pdf", "VV_Interio_Marine_Details.pdf", "VV_Interio_Marine_Interiors.pdf", "c0.jpg", "c1.jpg", "c2.jpg", "c3.jpg", "c4.jpg", "c5.jpg", "c6.jpg", "c7.jpg", "d0.jpg", "d1.jpg", "d2.jpg", "d3.jpg", "d4.jpg", "d5.jpg", "d6.jpg", "d7.jpg", "gallery0.jpg", "gallery1.jpg", "gallery2.jpg", "gallery3.jpg", "gallery4.jpg", "gallery5.jpg", "gallery6.jpg", "gallery7.jpg", "n0.jpg", "n1.jpg", "n2.jpg", "n3.jpg", "n4.jpg", "n5.jpg", "n6.jpg", "n7.jpg", "plan.jpg", "poster0.jpg", "poster1.jpg", "poster2.jpg", "poster3.jpg", "poster4.jpg", "poster5.jpg", "poster6.jpg", "poster7.jpg", "residence.glb", "route.json", "s0.jpg", "s1.jpg", "s2.jpg", "s3.jpg", "s4.jpg", "s5.jpg", "s6.jpg", "s7.jpg", "sky.jpg", "walk.glb", "walkmap.png"]);
export const COLLECTION = 'marine';
export function normalizeBase(value) {
  const raw = String(value || '').trim().replace(/\/+$/, '');
  if (!raw) return '';
  try {
    const u = new URL(raw);
    if (u.protocol !== 'https:' || u.username || u.password || u.search || u.hash || raw.includes('?') || raw.includes('#')) return '';
    if (u.pathname.includes('//')) return '';
    return raw;
  } catch { return ''; }
}
let mediaBase = normalizeBase(process.env.REACT_APP_EXPERIENCE_MEDIA_BASE);
let probe = null;
export function setMediaBase(value) {
  const next = normalizeBase(value);
  if (next !== mediaBase) { mediaBase = next; probe = null; }
}
export function mediaReachable() {
  if (!mediaBase) return Promise.resolve(false);
  if (!probe) probe = new Promise(done => {
    const img = new Image();
    const t = setTimeout(() => finish(false), 4000);
    function finish(ok) { clearTimeout(t); img.onload = img.onerror = null; if (!ok) probe = null; done(ok); }
    img.onload = () => finish(true);
    img.onerror = () => finish(false);
    img.src = media('poster0.jpg');
  });
  return probe;
}
export function hasMedia() {return !!mediaBase;}
export const mediaOn = hasMedia;
// Returns '' while no library root is set, so callers render the pending state and make no request.
export function media(name) {
  if(!FILES.has(name)) throw new Error('Unlisted media name');
  return mediaBase ? mediaBase + '/' + COLLECTION + '/' + name : '';
}
export function thumb(index) {return '/experience/thumbs/d'+index+'.jpg'}

