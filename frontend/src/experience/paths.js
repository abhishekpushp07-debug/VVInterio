// Public URLs follow the current host. Only the integrator changes the media prefix.
export const base = '/experience/marine';
// EXP1: media lives on external hosting. The base comes from the Owner setting (public site config) at runtime,
// with REACT_APP_EXPERIENCE_MEDIA_BASE as an optional default. URL = <mediaBase>/<file>, filenames unchanged.
let mediaBase = (process.env.REACT_APP_EXPERIENCE_MEDIA_BASE || '').trim().replace(/\/+$/, '');
export function setMediaBase(value) {if(value) {mediaBase = String(value).trim().replace(/\/+$/, ''); probe = null;}}
let probe = null;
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
export function media(name) {
  if(!/^[a-zA-Z0-9_-]+\.(jpg|glb|json|pdf|mp4|png)$/.test(name)) throw new Error('Invalid media name');
  if(!mediaBase) throw new Error('Media is being prepared');
  return mediaBase + '/' + name;
}
export function thumb(index) {return '/experience/thumbs/d'+index+'.jpg'}

