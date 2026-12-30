import logging
import os
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from app.database import engine, Base, ensure_schema
from app import models  # noqa: F401  # register all ORM models before create_all

Base.metadata.create_all(bind=engine)
ensure_schema()

# Run data enrichment on startup (idempotent — only adds missing words / updates null POS)
try:
    from scripts.enrich_words import enrich
    enrich()
except Exception:
    pass

app = FastAPI(title="CET Vocabulary API")
logger = logging.getLogger(__name__)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    # Log the full stack trace server-side, but never return exception details
    # or tracebacks to the client (they can contain SQL, paths and secrets).
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )

cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
# Capacitor WebView (APK) serves from a localhost origin with its own scheme.
# Add these so the Android app can call the API (CORS would otherwise block it).
cors_origins += ["https://localhost", "http://localhost", "capacitor://localhost"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from app.routes import auth, words, progress, quiz, leaderboard, admin, feedback, wrong_answers, favorites, exam

app.include_router(auth.router)
app.include_router(words.router)
app.include_router(progress.router)
app.include_router(quiz.router)
app.include_router(leaderboard.router)
app.include_router(admin.router)
app.include_router(feedback.router)
app.include_router(wrong_answers.router)
app.include_router(favorites.router)
app.include_router(exam.router)

# Seed exam data on startup (idempotent)
try:
    from scripts.seed_exams import seed
    seed()
except Exception:
    pass

# Seed CET-6 words on startup (idempotent)
try:
    from scripts.seed_cet6 import seed as seed_cet6
    seed_cet6()
except Exception:
    pass

# Correct malformed CET-4 words on startup (idempotent)
try:
    from scripts.seed_fix_words import seed as seed_fix_words
    seed_fix_words()
except Exception:
    pass

# Backfill CET-4 phonetics on startup (idempotent)
try:
    from scripts.seed_cet4_phonetics import seed as seed_cet4_phonetics
    seed_cet4_phonetics()
except Exception:
    pass

# Import the Anki-derived CET-4 / CET-6 word bank once per database (idempotent,
# guarded by a data_migrations row; existing word IDs and progress are kept).
try:
    from app.services.word_bank_sync import sync_word_bank_v2, repair_word_bank_v2
    sync_word_bank_v2()
except Exception:
    logger.exception("Word bank v2 sync failed")

# One-time repair for duplicate rows the legacy enrich hook added during the
# first v2 rollout, plus a safe POS backfill so that hook stays dormant.
try:
    repair_word_bank_v2()
except Exception:
    logger.exception("Word bank v2 repair failed")


@app.get("/api/health")
def health_check():
    return {"status": "ok"}


# Serve frontend static files — must be after API routes
# Nixpacks build copies output to backend/static/; local dev uses pre-built files
static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
if not os.path.isdir(static_dir):
    static_dir = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist")
if os.path.isdir(static_dir):
    _STATIC_MEDIA_TYPES = {
        ".woff2": "font/woff2",
        ".woff": "font/woff",
        ".ttf": "font/ttf",
        ".webmanifest": "application/manifest+json",
    }

    def _resolve_static(full_path: str) -> str | None:
        """Resolve a request path inside static_dir, rejecting traversal."""
        root = os.path.realpath(static_dir)
        candidate = os.path.realpath(os.path.join(root, full_path))
        if candidate != root and not candidate.startswith(root + os.sep):
            return None
        return candidate

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        # API 404s should not be caught here
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        # If the path matches a real file, serve it
        file_path = _resolve_static(full_path)
        if file_path and os.path.isfile(file_path):
            media_type = _STATIC_MEDIA_TYPES.get(os.path.splitext(file_path)[1].lower())
            if media_type:
                return FileResponse(file_path, media_type=media_type)
            return FileResponse(file_path)
        # Index directory requests (e.g. /admin/ -> /admin/index.html)
        if file_path and os.path.isdir(file_path) and os.path.isfile(os.path.join(file_path, "index.html")):
            return FileResponse(os.path.join(file_path, "index.html"))
        # SPA fallback: all unmatched paths serve index.html
        index = os.path.join(static_dir, "index.html")
        if os.path.isfile(index):
            return FileResponse(index)
        raise HTTPException(status_code=404, detail="Not Found")
