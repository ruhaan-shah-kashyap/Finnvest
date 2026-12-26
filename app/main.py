import os
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from fastapi.middleware.cors import CORSMiddleware
from . import config
from .database import Base, engine, SessionLocal
from .seed import seed
from .public_site import router as public_router
from .privacy_policy import response_policy
from .health_checks import readiness, liveness
from .routers import auth, profile, lessons, badges, friends, simulation, chat, store, tracker, daily, video_library, preview, voice, notes


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    yield


app = FastAPI(title="Finnvest API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS,
                   allow_methods=["*"], allow_headers=["*"])

@app.middleware('http')
async def privacy_headers(request, call_next):
    response = await call_next(request)
    for name, value in response_policy(
        request.url.path, bool(request.headers.get('authorization')),
        request.query_params.get('v'), request.method, response.status_code
    ).items():
        response.headers[name] = value
    return response


for r in (auth, profile, lessons, badges, friends, simulation, chat, store, tracker, daily, video_library, preview, voice, notes):
    app.include_router(r.router)


app.include_router(public_router)

@app.middleware('http')
async def chat_switch(request, call_next):
    # FINNVEST_CHAT=off disables Finny's chat on hosts that cannot run the model.
    if os.environ.get('FINNVEST_CHAT', '').lower() == 'off' and request.method == 'POST' and request.url.path.startswith('/chat'):
        return JSONResponse({'detail': 'Finny chat is coming soon. Lessons, videos and practice are all available.'}, 503)
    return await call_next(request)


@app.get("/livez", include_in_schema=False)
def live():
    return liveness()


@app.get("/healthz", include_in_schema=False)
def health():
    return readiness(SessionLocal, text("SELECT 1"))


@app.get("/api")
def root():
    return {"app": "Finnvest", "docs": "/docs"}


# Finnvest browser frontend (API routes remain unchanged).
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/app-ui", StaticFiles(directory=FRONTEND_DIR), name="frontend")

@app.get("/play", include_in_schema=False)
def play():
    return FileResponse(FRONTEND_DIR / "index.html", headers={"Cache-Control": "no-store"})
