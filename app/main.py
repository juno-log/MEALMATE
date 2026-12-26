import json
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from starlette.background import BackgroundTasks
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from starlette.middleware.gzip import GZipMiddleware
from redis import RedisError

from .menu import Choice, places, recommend

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT.parent / ".env")
from . import sessions
from .accounts import router
from . import admin, chat, restaurants, local_model, operations as ops

app = FastAPI(title="MEALMATE", version="0.9.4", lifespan=local_model.lifespan)
app.include_router(router)
app.include_router(admin.router)
app.include_router(chat.router)
app.include_router(restaurants.router)
cache = sessions.store


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc):
    # Never echo passwords or PKCE codes from Pydantic input errors.
    return JSONResponse({"detail": "입력 형식과 길이를 확인하세요."}, status_code=422)


@app.exception_handler(RedisError)
async def redis_error(request: Request, exc):
    return JSONResponse({"detail": "세션 저장소 연결 실패. 잠시 후 다시 시도해 주세요."}, status_code=503)


@app.middleware("http")
async def protect(request: Request, call_next):
    path = request.url.path
    private = path.startswith(("/api/", "/admin"))
    write = request.method not in ("GET", "HEAD", "OPTIONS")
    if private and write:
        wrong_origin = request.headers.get("origin") != sessions.ORIGIN
        missing_marker = request.headers.get("x-meal-request") != "1"
        legacy = path == "/api/recommend" and "origin" not in request.headers
        if request.headers.get("sec-fetch-site") == "cross-site" or (
                not legacy and (wrong_origin or missing_marker)):
            return secure_headers(JSONResponse({"detail": "요청 출처를 확인하세요."}, status_code=403), path)
        length = request.headers.get("content-length")
        limit = 8_000_000 if path == "/api/admin/ranking" else 256_000
        if length and (not length.isascii() or not length.isdigit() or len(length)>10 or int(length)>limit):
            return secure_headers(JSONResponse({"detail": "요청 크기를 줄여 주세요."}, status_code=413), path)
    collect = path.startswith('/api/') and not path.startswith('/api/admin')
    pending = []
    token = ops.pending_counts.set(pending if collect else None)
    try:
        response = await call_next(request)
    finally:
        ops.pending_counts.reset(token)
    if collect:
        tasks = BackgroundTasks()
        if response.background:
            tasks.add_task(response.background)
        for payload in pending:
            tasks.add_task(ops.telemetry, 'count', **payload)
        tasks.add_task(ops.count, 'api')
        if response.status_code >= 400:
            tasks.add_task(ops.count, 'errors')
            tasks.add_task(ops.failure, getattr(request.scope.get('route'),'path','/api/*'), response.status_code)
        response.background = tasks
    return secure_headers(response, path)


def secure_headers(response, path):
    if path.startswith(("/api/", "/admin")) or path == "/" or path.endswith(".html"):
        response.headers["Cache-Control"] = "no-store"
    elif path.endswith((".js", ".css")):
        response.headers["Cache-Control"] = "no-cache"
    elif path == "/design.png":
        response.headers["Cache-Control"] = "public, max-age=3600"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Permissions-Policy"] = "geolocation=(self), camera=(), microphone=()"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    if not path.startswith(("/docs", "/redoc")):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; object-src 'none'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
        )
    return response


@app.post("/api/recommend")
def suggest(choice: Choice):
    ops.count('recommend')
    return recommend(choice)


@app.get("/api/places",deprecated=True,summary="이전 버전 예시 목록")
def search(platform: Literal["네이버", "구글"], minutes: Literal["10", "20", "30", "45"],
           mode: Literal["도보", "버스", "지하철"], sort: Literal["rating", "count", "시간"]):
    ops.count('search')
    key = f"{admin.CACHE}{ops.revision()}:{platform}:{minutes}:{mode}:{sort}"
    if cache is not None:
        try:
            if hit := cache.get(key):
                return json.loads(hit)
        except (RedisError, ValueError):
            pass
    result = places(platform, int(minutes), mode, sort)
    if cache is not None:
        try:
            cache.setex(key, 300, json.dumps(result))
        except RedisError:
            pass
    return result


class StaticAssets(StaticFiles):
    async def __call__(self, scope, receive, send):
        serve = super().__call__
        if scope["path"].endswith((".css", ".js")):
            serve = GZipMiddleware(serve, minimum_size=800, compresslevel=5)
        await serve(scope, receive, send)


app.mount("/", StaticAssets(directory=ROOT / "static", html=True), name="web")
