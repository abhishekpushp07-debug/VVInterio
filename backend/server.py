import logging
import os
import uuid

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.exceptions import RequestValidationError  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402
from starlette.exceptions import HTTPException as StarletteHTTPException  # noqa: E402
from starlette.middleware.cors import CORSMiddleware  # noqa: E402

import jobs  # noqa: E402
import media  # noqa: E402
import helper  # noqa: E402
import routes_library  # noqa: E402
import routes_studio  # noqa: E402
import routes_calc  # noqa: E402
import sites  # noqa: E402
import packages  # noqa: E402
import seed_p4  # noqa: E402
import seed_p4b  # noqa: E402
import societies  # noqa: E402
import looks  # noqa: E402
import masters  # noqa: E402
import families  # noqa: E402
import selection  # noqa: E402
import woa  # noqa: E402
import moods  # noqa: E402
import selprice  # noqa: E402
import selreview  # noqa: E402
import brand  # noqa: E402
import editorial  # noqa: E402
import research  # noqa: E402
import growth  # noqa: E402
import lookfilm  # noqa: E402
import rights  # noqa: E402
import public_site  # noqa: E402
import leads  # noqa: E402
import visits  # noqa: E402
import branches  # noqa: E402
import pitch  # noqa: E402
import paid_ai  # noqa: E402
import eng0  # noqa: E402
import fit  # noqa: E402
import meetings  # noqa: E402
import pres2  # noqa: E402
import insp1  # noqa: E402
import cardmove  # noqa: E402
import cat1  # noqa: E402
import spec1  # noqa: E402
import pdf1  # noqa: E402
import insp2  # noqa: E402
import pool1  # noqa: E402
import book1  # noqa: E402
import vibe1  # noqa: E402
import pres3  # noqa: E402
import pres4  # noqa: E402
import mas1  # noqa: E402
import whyvv  # noqa: E402
import proof  # noqa: E402
import offers  # noqa: E402
import microsite  # noqa: E402
import quiz  # noqa: E402
import demo  # noqa: E402
import nav  # noqa: E402
import boot  # noqa: E402
import pictures  # noqa: E402
import pictures_pack  # noqa: E402
import prod_pack  # noqa: E402
import posters  # noqa: E402
import mb23  # noqa: E402
import fm1  # noqa: E402
import fm2  # noqa: E402
import fm2b  # noqa: E402
import sim1  # noqa: E402
import vv1  # noqa: E402
import vvc1  # noqa: E402
import vvc2  # noqa: E402
import gal1  # noqa: E402
import ind2  # noqa: E402
import hrt1  # noqa: E402
import book2  # noqa: E402
import mod1  # noqa: E402
import pat1  # noqa: E402
import prod1  # noqa: E402
import pdf2  # noqa: E402
import sync1  # noqa: E402
import present2  # noqa: E402
import exp6  # noqa: E402
import cus1  # noqa: E402
import cus2  # noqa: E402
import cus3  # noqa: E402
import cus4  # noqa: E402
import fm2br  # noqa: E402
import asset1  # noqa: E402
import share  # noqa: E402
import followups  # noqa: E402
import quotes  # noqa: E402
import quote_links  # noqa: E402
import review_queue  # noqa: E402
import designs  # noqa: E402
import routes_owner  # noqa: E402
import routes_staff  # noqa: E402
from core import AppError, client  # noqa: E402
from seed import seed, seed_plan_v4  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("vv")

app = FastAPI(title="VV Interio Studio API", version="phase-4", openapi_url="/api/openapi.json",
              docs_url="/api/docs", redoc_url=None,
              description="Staff API plus the public price calculator under /api/public/* (no sign-in). All other routes except /api/auth/login, /api/health and this contract require "
                          "the httpOnly session cookie (or Bearer token). Errors: {error:{status,code,message,reference}}.")


async def _uitest_key_ok(key):
    from datetime import datetime, timezone
    from core import db as _db
    row = await _db.settings.find_one({"id": {"$regex": "^uitest_key:"}, "key": key}, {"_id": 0})  # one row per check run
    return bool(row and len(key) >= 24 and row.get("key") == key and row.get("expires_at", "") > datetime.now(timezone.utc).isoformat())


@app.middleware("http")
async def supa1_test_tag(request: Request, call_next):  # SUPA1: local test runs (127.0.0.1 only) write under tscheck/ in Supabase
    import supa1
    host = (request.headers.get("x-forwarded-host") or request.headers.get("host") or "").split(":")[0]
    sfx = (os.environ.get("EXPERIENCE_PREVIEW_HOST_SUFFIX") or "").strip('"')
    supa1.ENVF.set("preview" if sfx and host.endswith(sfx) else "local" if host in ("localhost", "127.0.0.1") else "live")
    import twg
    twg.ON.set(bool(request.client and request.client.host in ("127.0.0.1", "::1") and request.method != "GET"))  # local requests are tests
    if request.headers.get("x-vv-uitest-key") and supa1.ENVF.get() == "preview" and await _uitest_key_ok(request.headers["x-vv-uitest-key"]):
        supa1.TEST.set(True)  # HJ4: a preview browser check (key from a local test script, 1 h) uses the fake store + uitest rows, like a local test
    if request.headers.get("x-vv-test") == "tscheck" and request.client and request.client.host in ("127.0.0.1", "::1"):
        supa1.TEST.set(True)
        if request.headers.get("x-vv-test-now"):  # SUPA2 test clock
            from datetime import datetime
            supa1.NOW.set(datetime.fromisoformat(request.headers["x-vv-test-now"]))
        supa1.TEST_DOWN.set(request.headers.get("x-vv-test-supabase") == "down")
        supa1.TEST_NS.set(request.headers.get("x-vv-test-ns") or "")
    return await call_next(request)


@app.middleware("http")
async def correlation(request: Request, call_next):
    request.state.ref = "VV-" + uuid.uuid4().hex[:12].upper()
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = request.state.ref
    return response


def err(request: Request, status: int, message: str, code: str, fields=None):
    ref = getattr(request.state, "ref", "VV-" + uuid.uuid4().hex[:12].upper())
    body = {"error": {"status": status, "code": code, "message": message, "reference": ref}}
    if fields:
        body["error"]["fields"] = fields
    return JSONResponse(body, status_code=status, headers={"X-Correlation-ID": ref})


@app.exception_handler(AppError)
async def app_error(request: Request, e: AppError):
    return err(request, e.status, e.message, e.code, e.fields)


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, e: StarletteHTTPException):
    msg = {404: "Not found", 405: "Method not allowed"}.get(e.status_code, "Request refused")
    return err(request, e.status_code, msg, {404: "not_found", 405: "method_not_allowed"}.get(e.status_code, "error"))


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, e: RequestValidationError):
    fields = sorted({str(x["loc"][-1]) for x in e.errors() if x.get("loc")})
    return err(request, 422, "Some fields are missing or invalid", "invalid", fields)


ORIGINS = [o for o in os.environ.get("CORS_ORIGINS", "").split(",") if o and o != "*"]


@app.exception_handler(Exception)
async def server_error(request: Request, e: Exception):
    resp = getattr(e, "response", None)
    if resp is not None and getattr(resp, "status_code", None) == 404 and "/objects/" in str(getattr(resp, "url", "")):  # REL3: a stored file that is gone is a calm 404, not a 500
        log.warning("stored file missing ref=%s url=%s", getattr(request.state, "ref", "?"), resp.url)
        r = err(request, 404, "This file is missing from storage", "file_missing")
    else:
        log.exception("unhandled error ref=%s", getattr(request.state, "ref", "?"))
        r = err(request, 500, "Something went wrong. Quote the reference to support", "server_error")
    origin = request.headers.get("origin")
    if origin and (not ORIGINS or origin in ORIGINS):  # TST1 REQ-2015: unhandled 500s are answered outside CORSMiddleware
        r.headers.update({"Access-Control-Allow-Origin": origin, "Access-Control-Allow-Credentials": "true", "Vary": "Origin"})
    return r


@app.get("/api/health", tags=["platform"], summary="Health check (public). LIVE2: origin_ok — the page that called (Origin / Referer) is on the same host as this API")
async def health(request: Request):
    from urllib.parse import urlparse
    host = (request.headers.get("x-forwarded-host") or request.headers.get("host") or "").split(",")[0].strip().lower()
    page = request.headers.get("origin") or request.headers.get("referer") or ""
    page_host = urlparse(page).netloc.lower() if page else None
    return {"ok": True, "host": host, "page_host": page_host, "origin_ok": None if page_host is None else page_host == host}


@app.middleware("http")
async def live2_session_renew(request: Request, call_next):  # LIVE2: sliding session — current_user leaves a renewed token on request.state
    response = await call_next(request)
    r = getattr(request.state, "renew", None)
    if r:
        from core import COOKIE
        response.set_cookie(COOKIE, r[0], httponly=True, secure=True, samesite="lax", max_age=r[1], path="/")
    return response


@app.get("/health", include_in_schema=False)
async def health_root():
    return {"ok": True}


app.include_router(routes_staff.auth)
app.include_router(routes_staff.private)
app.include_router(routes_studio.router)
app.include_router(routes_library.router)
import hj1  # noqa: E402
app.include_router(hj1.router)
import hj2  # noqa: E402
app.include_router(hj2.router)
import hj3  # noqa: E402
app.include_router(hj3.router)
import hj4  # noqa: E402
app.include_router(hj4.router)
import pinterest_src  # noqa: E402
app.include_router(pinterest_src.router)
import fresh1  # noqa: E402
app.include_router(fresh1.router)
import hj2b  # noqa: E402
app.include_router(hj2b.router)
import roomplan  # noqa: E402
app.include_router(roomplan.router)
import lib1  # noqa: E402
import sto3  # noqa: E402
app.include_router(lib1.router)
app.include_router(sto3.router)
import woa_lib1  # noqa: E402
app.include_router(woa_lib1.router)
import lib1_live  # noqa: E402
app.include_router(lib1_live.router)
import vb1  # noqa: E402
app.include_router(vb1.router)
import note1  # noqa: E402
app.include_router(note1.router)
import note2  # noqa: E402
app.include_router(note2.router)
import design3  # noqa: E402
app.include_router(design3.router)
import ind3  # noqa: E402
app.include_router(ind3.router)
import ind4  # noqa: E402
app.include_router(ind4.router)
import drm1  # noqa: E402
import clientlog  # noqa: E402
app.include_router(drm1.router)
app.include_router(clientlog.router)
import live1  # noqa: E402
app.include_router(live1.router)
import vb2 as _vb2  # noqa: E402
app.include_router(_vb2.router)
import meet3  # noqa: E402
import insp6  # noqa: E402
app.include_router(meet3.router)
app.include_router(insp6.router)
import fix1  # noqa: E402
app.include_router(fix1.router)
app.include_router(helper.router)
app.include_router(routes_owner.router)
app.include_router(media.router)
app.include_router(media.public_router)
app.include_router(routes_calc.public)
app.include_router(routes_calc.staff)
app.include_router(sites.router)
app.include_router(packages.router)
app.include_router(societies.router)
app.include_router(looks.router)
app.include_router(masters.router)
app.include_router(families.router)
app.include_router(selection.router)
app.include_router(woa.router)
app.include_router(moods.router)
app.include_router(selprice.router)
app.include_router(selreview.router)
app.include_router(brand.router)
app.include_router(editorial.router)
app.include_router(research.router)
app.include_router(growth.router)
app.include_router(lookfilm.router)
app.include_router(rights.router)
app.include_router(public_site.router)
import web2  # noqa: E402
app.middleware("http")(web2.lockdown)  # WEB2: closed public APIs answer 404 with no data
app.include_router(leads.router)
app.include_router(visits.router)
app.include_router(branches.router)
app.include_router(pitch.router)
app.include_router(paid_ai.router)
app.include_router(eng0.router)
app.include_router(fit.router)
app.include_router(fit.pub)
app.include_router(meetings.router)
app.include_router(pres2.router)
app.include_router(insp1.router)
app.include_router(cardmove.router)
app.include_router(cat1.router)
app.include_router(spec1.router)
app.include_router(pdf1.router)
app.include_router(insp2.router)
app.include_router(pool1.router)
app.include_router(book1.router)
app.include_router(vibe1.router)
app.include_router(pres3.router)
app.include_router(pres4.router)
app.include_router(mas1.router)
app.include_router(whyvv.router)
app.include_router(proof.router)
app.include_router(offers.router)
app.include_router(microsite.router)
app.include_router(quiz.router)
app.include_router(demo.router)
app.include_router(nav.router)
app.include_router(boot.router)
app.include_router(pictures.router)
app.include_router(posters.router)
app.include_router(posters.static_router)
app.include_router(mb23.router)
app.include_router(fm1.router)
app.include_router(fm2.router)
app.include_router(fm2b.router)
app.include_router(fm2b.pub)
app.include_router(sim1.router)
app.include_router(vv1.router)
app.include_router(vvc1.router)
app.include_router(vvc2.router)
app.include_router(gal1.router)
app.include_router(ind2.router)
app.include_router(hrt1.router)
app.include_router(book2.router)
app.include_router(mod1.router)
app.include_router(pat1.router)
app.include_router(prod1.router)
app.include_router(pdf2.router)
app.include_router(sync1.router)
import supa1  # noqa: E402
app.include_router(supa1.router)
import supa2  # noqa: E402
app.include_router(supa2.router)
import card1  # noqa: E402
app.include_router(card1.router)
import pre4  # noqa: E402
app.include_router(pre4.router)
import pre5  # noqa: E402
app.include_router(pre5.router)
import copy1  # noqa: E402
app.include_router(copy1.router)
app.include_router(present2.router)
app.include_router(exp6.router)
app.include_router(cus1.router)
app.include_router(cus2.router)
app.include_router(cus3.router)
app.include_router(cus4.router)
app.include_router(fm2br.router)
app.include_router(asset1.router)
app.include_router(share.router)
app.include_router(followups.router)  # FOL1: before quotes so /quotations/follow-ups is not read as a quotation id
app.include_router(quotes.router)
app.include_router(quote_links.router)
app.include_router(review_queue.router)
app.include_router(designs.router)
app.include_router(designs.public_router)
import pkg1  # noqa: E402
app.include_router(pkg1.router)
import edit1  # noqa: E402
app.include_router(edit1.router)
import home1  # noqa: E402
app.include_router(home1.router)
import home2  # noqa: E402
app.include_router(home2.router)
import home4  # noqa: E402
app.include_router(home4.router)
import home6  # noqa: E402
app.include_router(home6.router)
import errlog  # noqa: E402
errlog.install(app)
app.include_router(errlog.router)

app.add_middleware(CORSMiddleware, allow_credentials=True,
                   allow_origins=ORIGINS or ["*"],
                   allow_methods=["*"], allow_headers=["*"])


@app.on_event("startup")
async def startup():
    __import__("asyncio").get_running_loop().create_task(lib1_live.worker())  # LIB1-LIVE: live only (idle in preview)
    import lib1_import
    import vb2
    __import__("asyncio").get_running_loop().create_task(vb2.warm())  # VB2: check the board cover pictures in the background
    __import__("asyncio").get_running_loop().create_task(lib1_import.resume_running())  # LIVE1: an import running at shutdown carries on
    # Deploy-safe: nothing here may block or crash; every step runs in the background, isolated, status at /api/boot/status
    import rel1
    boot.start([("REL1 hot-query indexes", rel1.ensure_indexes), ("HJ1 categories + indexes", hj1.ensure), ("seed bundle (empty DB only)", boot.import_bundle), ("pictures content pack (insert by id)", pictures_pack.import_pack), ("production pack: fit cards + Owner flat type (insert by id)", prod_pack.import_pack), ("picture jobs after restart", pictures.reset_stale_jobs), ("poster render queue after restart", posters.requeue_after_restart), ("accounts, boards, guides, ledger", seed), ("rate book", routes_calc.ensure_rate_book),
                ("phase 4 seeds", seed_p4.seed_phase4), ("phase 4B seeds", seed_p4b.seed_phase4b), ("v4 ledger", seed_plan_v4),
                ("resume import jobs", jobs.resume_after_restart), ("editorial boards", editorial.seed), ("designs catalogue (ID2)", designs.boot), ("resume editorial", editorial.resume_on_startup),
                ("research topics", research.seed), ("Beautiful personal homes (CUS1)", cus1.boot), ("resume growth", growth.resume_on_startup), ("resume look films", lookfilm.resume_on_startup),
                ("lead scheduler", leads.setup), ("visit scheduler", visits.setup), ("image store probe", boot.storage_probe), ("InDesign looks for every flat type (HOT1)", looks.prepare_all), ("Fitted options for every flat type (FIT1)", fit.build_all), ("picture queue worker (FM2b)", fm2b.start_worker), ("CAT1 categories and tags (seed, insert only)", cat1.seed), ("CAT1 tag links (writes only tag_usage)", cat1.boot_migrate), ("PDF1 resume queued PDF jobs", pdf1.boot_resume), ("POOL1 indexes", pool1.ensure_indexes)])


@app.on_event("shutdown")
async def shutdown():
    client.close()
