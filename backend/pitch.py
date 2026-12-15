"""Cycle 10.3 · Move-in plan (F-64) + Payment comfort (F-65). Staff-only; never on TV / public / family page."""
import calendar
import re
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from core import IST, AppError, current_user, db, now_iso
from routes_studio import roles_only

router = APIRouter(prefix="/api", tags=["pitch boosters"])
from pres4 import sales  # noqa: E402
STAFF = roles_only(["Owner", "Consultant", "Designer", "Front desk"], "Only studio staff can open pitch tools")
OWNER = roles_only(["Owner"], "Only the owner can change pitch settings")
PHASES = [("design", "Design"), ("measurement", "Measurement"), ("production", "Production"), ("installation", "Installation"), ("handover", "Handover")]
DEFAULTS = {"id": "default", "weeks": {"design": 2, "measurement": 1, "production": 5, "installation": 2, "handover": 1},
            "milestones": [{"label": "Booking", "pct": 10}, {"label": "Design sign-off", "pct": 40}, {"label": "Production", "pct": 40}, {"label": "Handover", "pct": 10}],
            "emi_rate_pct": 12.0, "emi_months": [6, 12, 24]}
EMI_LABEL = "Indicative — subject to lender approval"


async def settings():
    s = await db.pitch_settings.find_one({"id": "default"}, {"_id": 0})
    return {**DEFAULTS, **(s or {})}


@router.get("/pitch-settings", summary="Move-in durations (weeks), payment milestones (%), indicative EMI rate")
async def get_settings(user=Depends(current_user)):
    return await settings()


class Milestone(BaseModel):
    label: str = Field(min_length=1, max_length=40)
    pct: int = Field(ge=1, le=100)


class SettingsIn(BaseModel):
    weeks: dict[str, int]
    milestones: list[Milestone] = Field(min_length=1, max_length=8)
    emi_rate_pct: float = Field(ge=0, le=36)


@router.put("/pitch-settings", summary="Owner: durations (0–26 weeks each), milestones summing to 100 %, indicative EMI rate (0–36 %)")
async def put_settings(b: SettingsIn, user=Depends(OWNER)):
    if set(b.weeks) != {k for k, _ in PHASES} or any(not 0 <= v <= 26 for v in b.weeks.values()):
        raise AppError(400, "Give 0–26 weeks for design, measurement, production, installation and handover", fields=["weeks"])
    if sum(m.pct for m in b.milestones) != 100:
        raise AppError(400, "Milestones must add up to 100 %", fields=["milestones"])
    await db.pitch_settings.update_one({"id": "default"}, {"$set": {**b.model_dump(), "updated_at": now_iso(), "updated_by": user["name"]}}, upsert=True)
    return await settings()


async def family(fid):
    f = await db.projects.find_one({"id": fid, "kind": "family"}, {"_id": 0})
    if not f:
        raise AppError(404, "Family not found")
    return f


def plan(move_in: str, weeks: dict, today: date):
    phases, t = [], today
    for k, label in PHASES:
        end = t + timedelta(weeks=weeks[k])
        phases.append({"key": k, "label": label, "weeks": weeks[k], "start": t.isoformat(), "end": end.isoformat()})
        t = end
    total = sum(weeks.values())
    out = {"phases": phases, "total_weeks": total, "handover": t.isoformat(), "move_in": move_in or None, "tight": False, "message": None}
    if move_in:
        y, m = map(int, move_in.split("-"))
        month_end = date(y, m, calendar.monthrange(y, m)[1])
        latest = month_end - timedelta(weeks=total)
        out.update(month_end=month_end.isoformat(), latest_start=latest.isoformat(), slack_days=(month_end - t).days)
        if t > month_end or (month_end - t).days < 14:
            book_by = max(today, latest)
            out.update(tight=True, book_by=book_by.isoformat(), over_by_days=max(0, (t - month_end).days),
                       message=f"Tight — book by {book_by.strftime('%d %b %Y')} to make it")
    return out


@router.get("/families/{fid}/move-in-plan", summary="Timeline from today (design → measurement → production → installation → handover); 'Tight — book by <date> to make it'")
async def move_in_plan(fid: str, user=Depends(STAFF)):
    f = await family(fid)
    mv = (f.get("family") or {}).get("move_in") or ""
    if mv and not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", mv):
        raise AppError(400, "Move-in month must be YYYY-MM")
    return plan(mv, (await settings())["weeks"], datetime.now(timezone.utc).astimezone(IST).date())


def emi(principal_paise: int, rate_pct: float, n: int) -> int:
    r = rate_pct / 1200
    if not r:
        return round(principal_paise / n)
    return round(principal_paise * r * (1 + r) ** n / ((1 + r) ** n - 1))


class ComfortIn(BaseModel):
    enabled: bool
    amount_paise: Optional[int] = Field(default=None, ge=0, le=10**12)


@router.put("/families/{fid}/payment-comfort", summary="Consultant toggle: show payment comfort for this family (optional amount override)")
async def toggle(fid: str, b: ComfortIn, user=Depends(sales)):
    await family(fid)
    await db.projects.update_one({"id": fid}, {"$set": {"payment_comfort": {"enabled": b.enabled, "amount_paise": b.amount_paise, "by": user["name"], "at": now_iso()}}})
    return await comfort(fid, user)


@router.get("/families/{fid}/payment-comfort", summary="Milestone split + indicative EMI 6 / 12 / 24 months on the top of the engine price range (staff only)")
async def comfort(fid: str, user=Depends(sales)):  # PRES4: amounts come from the engine price → sales staff only
    f = await family(fid)
    pc = f.get("payment_comfort") or {"enabled": False}
    s = await settings()
    out = {"enabled": pc.get("enabled", False), "label": EMI_LABEL, "rate_pct": s["emi_rate_pct"], "source": "Owner defaults (no quote payment plan yet)"}
    if not out["enabled"]:
        return out
    amount, basis = pc.get("amount_paise"), "Amount entered by the consultant"
    if not amount:
        import selprice
        try:
            e = await selprice.engine(await selprice.context(fid, None))
        except AppError:
            e = None
        amount, basis = ((e or {}).get("total") or {}).get("high") or 0, "Top of the engine price range (GST extra)"
    out.update(amount_paise=amount, basis=basis,
               milestones=[{"label": m["label"], "pct": m["pct"], "amount_paise": round(amount * m["pct"] / 100)} for m in s["milestones"]],
               emi=[{"months": n, "monthly_paise": emi(amount, s["emi_rate_pct"], n)} for n in s["emi_months"]] if amount else [])
    return out
