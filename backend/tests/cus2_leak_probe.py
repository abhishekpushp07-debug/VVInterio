# CUS2 — money must not appear on the meeting (/present), TV state; check family profile API per role
import os
import sys

import requests

B = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
FID = sys.argv[1]


def login(e):
    s = requests.Session()
    r = s.post(f"{B}/api/auth/login", json={"email": e, "password": "VVstudio#2026"})
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


o = login("owner@vvinterio.test")
for who in ("designer@vvinterio.test", "frontdesk@vvinterio.test"):
    t = login(who).get(f"{B}/api/families/{FID}").text
    print(who, "profile API has ₹:", "₹" in t, "| 'Payment ' in timeline:", "Payment " in t, "| receipt no:", "VV-R-2026" in t)
r = o.post(f"{B}/api/families/{FID}/present", json={})
print("present start:", r.status_code)
sid = (r.json().get("id") or r.json().get("sid") or (r.json().get("session") or {}).get("id")) if r.ok else None
if sid:
    p = o.get(f"{B}/api/present/{sid}").text
    print("present payload has ₹:", "₹" in p, "| paise total 122100000:", "122100000" in p, "| receipt:", "VV-R-" in p, "| 'deal':", '"deal"' in p)
    tv = o.post(f"{B}/api/present/{sid}/tv", json={})
    code = tv.json().get("code") if tv.ok else None
    print("tv code:", tv.status_code, code)
    if code:
        c = requests.post(f"{B}/api/public/tv/claim", json={"code": code})
        tok = c.json().get("token")
        st = requests.get(f"{B}/api/public/tv/state", headers={"Authorization": f"Bearer {tok}"}, params={"token": tok}).text
        print("tv state:", c.status_code, "has ₹:", "₹" in st, "receipt:", "VV-R-" in st, "Payment:", "Payment " in st)
        o.post(f"{B}/api/present/{sid}/tv/end")
    o.post(f"{B}/api/present/{sid}/end", json={})
