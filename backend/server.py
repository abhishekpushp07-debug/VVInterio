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


@app.exception_handler(Exception)
async def server_error(request: Request, e: Exception):
    log.exception("unhandled error ref=%s", getattr(request.state, "ref", "?"))
    return err(request, 500, "Something went wrong. Quote the reference to support", "server_error")


@app.get("/api/health", tags=["platform"], summary="Health check (public)")
async def health():
    return {"ok": True}


app.include_router(routes_staff.auth)
app.include_router(routes_staff.private)
app.include_router(routes_studio.router)
app.include_router(routes_library.router)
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

app.add_middleware(CORSMiddleware, allow_credentials=True,
                   allow_origins=[o for o in os.environ.get("CORS_ORIGINS", "").split(",") if o and o != "*"] or ["*"],
                   allow_methods=["*"], allow_headers=["*"])


@app.on_event("startup")
async def startup():
    await seed()
    await routes_calc.ensure_rate_book()
    await seed_p4.seed_phase4()
    await seed_p4b.seed_phase4b()
    await seed_plan_v4()
    await jobs.resume_after_restart()


@app.on_event("shutdown")
async def shutdown():
    client.close()
