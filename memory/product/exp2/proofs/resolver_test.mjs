// EXP2 / 001B resolver + host-switch race proof (node, no network). Run: node /app/memory/product/exp2/proofs/resolver_test.mjs
import fs from 'fs';
import os from 'os';
import path from 'path';

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'vxres-'));
const src = fs.readFileSync('/app/frontend/src/experience/paths.js', 'utf8')
  .replace("import INDEX from './media.json';", "import fs from 'fs'; const INDEX = JSON.parse(fs.readFileSync(process.env.VX_INDEX, 'utf8'));");
fs.writeFileSync(path.join(dir, 'paths.mjs'), src);
const results = [];
const check = (name, ok, got) => { results.push({ name, ok: !!ok, got }); console.log(ok ? 'PASS' : 'FAIL', '|', name, '|', JSON.stringify(got)); };

// controllable fake Image: each load waits for a manual release
const pending = [];
globalThis.Image = class { set src(u) { this._u = u; pending.push(this); } get src() { return this._u; } };
const release = (match, ok) => { const i = pending.findIndex(x => x._u.includes(match)); const [img] = pending.splice(i, 1); (ok ? img.onload : img.onerror)?.(); };

async function load(indexFile) {
  process.env.VX_INDEX = indexFile;
  return import(path.join(dir, 'paths.mjs') + '?v=' + Math.random());
}

const real = '/app/frontend/src/experience/media.json';
let P = await load(real);
check('empty base → no URL (zero requests)', P.media('marine-room-guest-pano-night') === '' && !P.hasMedia(), P.media('marine-room-guest-pano-night'));
const probeEmpty = await P.mediaReachable();
check('empty base → probe makes no request', probeEmpty === false && pending.length === 0, pending.length);
P.setMediaBase('https://media.example.com/v1/');
check('stable key → current file, /marine once, prefix kept', P.media('marine-room-guest-pano-night') === 'https://media.example.com/v1/marine/n3.jpg', P.media('marine-room-guest-pano-night'));
check('original selector (room + light) → same file', P.media(P.roomMedia('guest', 'night')) === P.media('marine-room-guest-pano-night'), P.roomMedia('guest', 'night'));
check('films, 3D, downloads by key', ['marine-film-1080p', 'marine-film-720p', 'marine-model-cutaway-cutaway', 'marine-pdf-measured-plan-pdf'].map(k => P.currentFile(k)).join(',') === 'Marine-1080p.mp4,Marine-720p.mp4,residence.glb,Marine_Plan.pdf',
  ['marine-film-1080p', 'marine-film-720p', 'marine-model-cutaway-cutaway', 'marine-pdf-measured-plan-pdf'].map(k => P.currentFile(k)));
let threw = false; try { P.media('n9.jpg'); } catch { threw = true; }
check('unlisted name rejected', threw, 'n9.jpg');
for (const bad of ['http://x.com', 'https://u:p@x.com', 'https://x.com/a?b=1', 'https://x.com/#f', '/relative', 'https://x.com//a']) {
  P.setMediaBase(bad);
  check(`invalid base '${bad}' → treated as empty`, !P.hasMedia(), P.media('marine-film-720p'));
}

// version chain for guest night (in-memory index only; never published)
const idx = JSON.parse(fs.readFileSync(real, 'utf8'));
const chain = [['n3.jpg', []], ['n3.v2.jpg', ['n3.jpg']], ['n3.v3.jpg', ['n3.jpg', 'n3.v2.jpg']]];
for (const [rev, [file, prev]] of chain.entries()) {
  const x = structuredClone(idx);
  x.revision = 2 + rev;
  x.files['marine-room-guest-pano-night'] = file;
  for (const f of [file, ...prev]) x.aliases[f] = 'marine-room-guest-pano-night';
  const f = path.join(dir, `idx${rev}.json`);
  fs.writeFileSync(f, JSON.stringify(x));
  const Q = await load(f);
  Q.setMediaBase('https://media.example.com/v1');
  const want = `https://media.example.com/v1/marine/${file}`;
  check(`rev ${x.revision}: stable key → ${file}`, Q.media('marine-room-guest-pano-night') === want, Q.media('marine-room-guest-pano-night'));
  check(`rev ${x.revision}: old names ${prev.join(',') || '-'} resolve to current`, prev.every(p => Q.media(p) === want), prev.map(p => Q.media(p)));
  check(`rev ${x.revision}: other 60 keys unchanged`, Object.keys(idx.files).filter(k => k !== 'marine-room-guest-pano-night').every(k => Q.currentFile(k) === idx.files[k]), 60);
}

// host-switch race: old host answers late, must not replace the new host
P = await load(real);
P.setMediaBase('https://old.example.com/v1');
const oldProbe = P.mediaReachable();
P.setMediaBase('https://new.example.com/v2');
const newProbe = P.mediaReachable();
check('switch: new URLs use the new root', P.media('marine-room-guest-pano-night') === 'https://new.example.com/v2/marine/n3.jpg', P.media('marine-room-guest-pano-night'));
release('new.example.com', false);  // new host fails first
check('new host failure reported', (await newProbe) === false, false);
release('old.example.com', true);   // stale success from old host arrives late
check('late OLD success is ignored (resolves false, URLs stay on new root)', (await oldProbe) === false && P.media('marine-film-1080p').startsWith('https://new.example.com/v2/marine/'), P.media('marine-film-1080p'));
const again = P.mediaReachable();
check('new root re-probed (stale answer did not cache success)', pending.some(x => x._u.startsWith('https://new.example.com/v2/marine/')), pending.map(x => x._u));
release('new.example.com', true);
check('new host success accepted', (await again) === true, true);

fs.writeFileSync('/app/memory/product/exp2/proofs/resolver_test.json', JSON.stringify(results, null, 1));
console.log(results.filter(r => r.ok).length + '/' + results.length + ' passed');
