// Public URLs follow the current host. Only the integrator changes the media prefix.
export const base = '/experience/marine';
// EXP1: media lives on external hosting. The base comes from the Owner setting (public site config) at runtime,
// with REACT_APP_EXPERIENCE_MEDIA_BASE as an optional default. URL = <mediaBase>/<file>, filenames unchanged.
let mediaBase = (process.env.REACT_APP_EXPERIENCE_MEDIA_BASE || '').trim().replace(/\/+$/, '');
export function setMediaBase(value) {if(value) mediaBase = String(value).trim().replace(/\/+$/, '');}
export function hasMedia() {return !!mediaBase;}
export function media(name) {
  if(!/^[a-zA-Z0-9_-]+\.(jpg|glb|json|pdf|mp4|png)$/.test(name)) throw new Error('Invalid media name');
  if(!mediaBase) throw new Error('Media is being prepared');
  return mediaBase + '/' + name;
}
export function thumb(index) {return '/experience/thumbs/d'+index+'.jpg'}

