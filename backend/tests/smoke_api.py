import json
import re
import sys
import urllib.request
import urllib.error

A = open('/app/frontend/.env').read().split('REACT_APP_BACKEND_URL=')[1].split()[0] + '/api'


def call(method, path, body=None, token=None):
    h = {'Content-Type': 'application/json', 'User-Agent': 'vv-smoke/1.0'}
    if token:
        h['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request(A + path, method=method, data=json.dumps(body).encode() if body is not None else None, headers=h)
    try:
        r = urllib.request.urlopen(req, timeout=60)
        return r.status, json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw or b'{}')
        except ValueError:
            return e.code, {'raw': raw[:100]}


def login(email, pw=__import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]):
    s, d = call('POST', '/auth/login', {'email': email, 'password': pw})
    return d.get('token')


if __name__ == '__main__':
    T = login('owner@vvinterio.test')
    g = lambda p: call('GET', p, token=T)[1]
    d = g('/library/items?q=boucl%C3%A9&page_size=3'); print('bouclé', d['total'], [i['title'] for i in d['items']])
    print('modern', g('/library/items?theme=modern')['total'], 'unassigned', g('/library/items?theme=unassigned')['total'])
    d = g('/library/items?room=Drawing%20Room&family=sofas'); print('drawing', d['total'], {i['source_room'] for i in d['items']}, [i['title'] for i in d['items']][:3])
    d = g('/library/families'); print('fams', len(d['families']), d['total'], sum(f['count'] for f in d['families']), [(f['name'], f['count']) for f in d['families'][:1]])
    d = g('/library/rooms'); print('rooms', len(d['rooms']), [r for r in d['rooms'] if not r['room']])
    d = g('/library/checklist'); print('check', len(d['groups']), d['questions'], d['groups'][0]['lines'][0]['question'], d['groups'][0]['lines'][0]['answer_options'], d['groups'][0]['lines'][0]['family_links'])
    d = g('/library/guides'); gg = d['guides'][0]; print('guides', len(d['guides']), gg['area'], gg['question'], [p['code'] + ':' + str(p['name']) for p in gg['linked']])
    d = g('/library/boards?collection=Warm%20neutrals'); print('boards', d['total'], len(g('/library/boards')['boards']), d['boards'][0]['name'], d['boards'][0]['roles'])
    for c in ['R002', 'R007', 'R012', 'R024', 'R033', 'T001']:
        d = g('/free/refs/' + c); print(c, d['name'], d['area'], d['labels'], d['ceiling_detail'], d['chip'], d.get('caption'))
    print('refs', g('/free/refs?kind=room')['total'], 'swatches', g('/free/refs?kind=swatch')['total'], 'models', len(g('/free/models')['models']))
    d = g('/library/items/sofas:1'); print({k: d[k] for k in ['title', 'source_room', 'form', 'finish', 'status', 'theme', 'audience']}, len(d['images']))
    spec = call('GET', '/openapi.json')[1]
    bad = []
    for p, ops in spec['paths'].items():
        for m in ops:
            if p in ('/api/auth/login', '/api/health'):
                continue
            s, body = call(m.upper(), re.sub(r'\{[^}]+\}', 'x', p[4:]), {} if m in ('post', 'put', 'patch') else None)
            if s != 401 or 'reference' not in body.get('error', {}):
                bad.append((m, p, s))
    print('sweep', sum(len(o) for o in spec['paths'].values()), 'routes; exposed:', bad)
    sys.exit(0)
