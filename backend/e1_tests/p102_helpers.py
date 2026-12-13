import random
import uuid
import httpx

BASE = "http://localhost:8001/api"


def phone():
    return "9" + str(random.randint(100000000, 999999999))


def name(slug):
    return f"tscheck-{slug}-{uuid.uuid4().hex[:6]}"


def anon(ip=None):
    h = {"x-real-ip": ip or f"10.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}"}
    return httpx.Client(base_url=BASE, headers=h, timeout=60)


def free_slots(vtype="showroom", skip_days=3):
    """Random free public slot on a future open day (avoid today/tomorrow)."""
    d = anon().get("/public/visits/slots", params={"type": vtype}).json()
    days = [x for x in d["days"][skip_days:] if x["slots"]]
    day = random.choice(days)
    return day, day["slots"]


def outbox(c, needle):
    return [m for m in c.get("/outbox").json()["messages"] if needle in (m.get("subject", "") + m.get("body", ""))]
