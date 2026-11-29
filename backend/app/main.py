"""Guitar Leaner FastAPI application."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import SessionLocal, init_db
from .routers.notes import notes_router, tabs_notes_router
from .routers.tabs import router as tabs_router
from .routers.imports import router as imports_router
from .routers.theory import router as theory_router
from .ascii_export import export_ascii
from .parse_ascii import parse_ascii
from .schemas import HealthOut, ParseIn, ParseOut
from .seed import ensure_official_seeds, seed_if_empty, upgrade_known_seeds
from .seed_theory import ensure_theory_seeds

CORS_ORIGINS = [
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "http://127.0.0.1:5174",
    "http://localhost:5174",
    "http://127.0.0.1:5175",
    "http://localhost:5175",
]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    if os.environ.get("TAB_SKIP_SEED") != "1":
        db = SessionLocal()
        try:
            seed_if_empty(db)
            upgrade_known_seeds(db)
            ensure_official_seeds(db)
            ensure_theory_seeds(db)
        finally:
            db.close()
    yield


app = FastAPI(
    title="Guitar Leaner API",
    description="Local practice-folio API for guitar tab sheets, margin notes, and music-theory articles.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(tabs_router)
app.include_router(imports_router)
app.include_router(theory_router)
app.include_router(tabs_notes_router)
app.include_router(notes_router)


@app.get("/api/health", response_model=HealthOut, tags=["health"])
def health() -> HealthOut:
    return HealthOut(status="ok", service="guitar-leaner")



@app.post("/api/parse", response_model=ParseOut, tags=["tabs"])
def parse_ascii_endpoint(payload: ParseIn) -> ParseOut:
    document = parse_ascii(
        payload.content,
        title=payload.title,
        artist=payload.artist,
        key=payload.key,
        play=payload.play or payload.key,
        capo=payload.capo,
        tuning=payload.tuning,
        credit=payload.credit,
    )
    content = payload.content
    if not content.strip():
        content = export_ascii(document)
    return ParseOut(content=content, document=document)
