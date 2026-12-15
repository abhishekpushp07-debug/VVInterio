// Public URLs follow the current host. Only the integrator changes the media prefix.
export const base = '/experience/marine';
// EXP2 resolver: one Owner-controlled HTTPS library root per environment (public site config, optional
// REACT_APP_EXPERIENCE_MEDIA_BASE default). URL = <mediaBase>/marine/<file>. Invalid or empty base = no media.
import INDEX from './media.json';
// EXP2 / 001B: files are chosen by stable key (stableVariantId) or an original selector and resolve to the CURRENT listed file.
const KEYS = INDEX.files;
const ALIASES = INDEX.aliases;
export const COLLECTION = 'marine';
export function normalizeBase(value) {
  const raw = String(value || '').trim().replace(/\/+$/, '');
  if (!raw) return '';
  try {
    const u = new URL(raw);
    if (u.protocol !== 'https:' || u.username || u.password || u.search || u.hash || raw.includes('?') || raw.includes('#')) return '';
    if (u.pathname.includes('//')) return '';
    return raw.replace(/\/marine$/i, ''); // the collection segment is added exactly once by media()
  } catch { return ''; }
}
let mediaBase = normalizeBase(process.env.REACT_APP_EXPERIENCE_MEDIA_BASE);
let probe = null;
export function setMediaBase(value) {
  const next = normalizeBase(value);
  if (next !== mediaBase) { mediaBase = next; probe = null; }
}
// One probe per root. A late answer from an earlier root never touches the current root's state (host-switch race).
export function mediaReachable() {
  if (!mediaBase) return Promise.resolve(false);
  if (!probe || probe.root !== mediaBase) {
    const root = mediaBase;
    const p = new Promise(done => {
      const img = new Image();
      const t = setTimeout(() => finish(false), 4000);
      function finish(ok) {
        clearTimeout(t); img.onload = img.onerror = null;
        if (probe === p && !ok) probe = null;
        done(ok && root === mediaBase);
      }
      img.onload = () => finish(true);
      img.onerror = () => finish(false);
      img.src = urlFor(root, 'marine-room-living-pano-poster');
    });
    p.root = root;
    probe = p;
  }
  return probe;
}
export function hasMedia() {return !!mediaBase;}
export const mediaOn = hasMedia;
export function keyFor(keyOrFile) { return KEYS[keyOrFile] ? keyOrFile : ALIASES[keyOrFile]; }
export function currentFile(keyOrFile) { return KEYS[keyFor(keyOrFile)]; }
function urlFor(root, keyOrFile) {
  const key = keyFor(keyOrFile);
  if (!key) throw new Error('Unlisted media');
  return root ? root + '/' + COLLECTION + '/' + KEYS[key] : '';
}
// Returns '' while no library root is set, so callers render the pending state and make no request.
export function media(keyOrFile) { return urlFor(mediaBase, keyOrFile); }
export const roomMedia = (slug, kind) => ({
  day: `marine-room-${slug}-pano-day`, night: `marine-room-${slug}-pano-night`, poster: `marine-room-${slug}-pano-poster`,
  ceiling: `marine-room-${slug}-ceiling-original`, storage: `marine-room-${slug}-storage-original`, gallery: `marine-room-${slug}-gallery-original`,
})[kind];
export function thumb(index) {return '/experience/thumbs/d'+index+'.jpg'}

