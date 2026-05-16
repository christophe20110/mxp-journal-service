"""
MXP Journal Service — Architecture Enterprise
=============================================
Service indépendant : FastAPI + uvicorn
Port : 8001
"""

import sys
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from storage.journal_repository import JournalRepository
from routes.journal_routes import create_journal_router


# ─────────────────────────────────────────────────────────────────────────────
# CENTRAL AUTH
# ─────────────────────────────────────────────────────────────────────────────

sys.path.insert(0, "/home/ubuntu/mxp_dev_elite")

try:
    from mxp.auth.service import get_user_from_token
    CENTRAL_AUTH = True
except Exception as e:
    print(f"[journal] Central auth not loaded: {e}")
    CENTRAL_AUTH = False


# ─────────────────────────────────────────────────────────────────────────────
# PATHS
# ─────────────────────────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).resolve().parent.parent

RUNTIME_DIR = BASE_DIR / "runtime" / "journals"

repository = JournalRepository(RUNTIME_DIR)


# ─────────────────────────────────────────────────────────────────────────────
# APP
# ─────────────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="MXP Journal Service",
    version="3.0.0",
    description="MXP Journal standalone enterprise service",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://app.mxp-performance.shop",
        "https://mxp-performance.shop",
        "http://localhost:3000",
        "http://localhost:8000",
        "http://localhost:8001",
        "http://127.0.0.1:8000",
        "http://127.0.0.1:8001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

static_dir = BASE_DIR / "static"

if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


# ─────────────────────────────────────────────────────────────────────────────
# AUTH HELPER
# ─────────────────────────────────────────────────────────────────────────────

def get_current_user(authorization: Optional[str] = None) -> dict:
    """
    Récupère l'utilisateur courant via l'auth centrale MXP.
    """
    if not CENTRAL_AUTH:
        return {
            "user_id": "demo",
            "email": "demo@mxp-performance.shop",
            "plan": "MXP_ELITE",
        }

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="missing_token")

    token = authorization.split(" ", 1)[1].strip()

    if not token:
        raise HTTPException(status_code=401, detail="empty_token")

    user = get_user_from_token(token)

    if not user:
        raise HTTPException(status_code=401, detail="invalid_token")

    return user


# ─────────────────────────────────────────────────────────────────────────────
# HTML PAGES
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def root_page():
    template = BASE_DIR / "templates" / "journal.html"

    if template.exists():
        return HTMLResponse(template.read_text(encoding="utf-8"))

    return HTMLResponse(
        """
        <html>
            <head><title>MXP Journal Service</title></head>
            <body style="background:#050510;color:white;font-family:Arial;padding:40px;">
                <h1>MXP Journal Service</h1>
                <p>Service actif.</p>
                <p><a href="/health" style="color:#8b5cf6;">Healthcheck</a></p>
            </body>
        </html>
        """
    )


@app.get("/journal", response_class=HTMLResponse)
async def journal_page():
    template = BASE_DIR / "templates" / "journal.html"

    if not template.exists():
        raise HTTPException(status_code=404, detail="journal_template_missing")

    return HTMLResponse(template.read_text(encoding="utf-8"))


@app.get("/journal-pro", response_class=HTMLResponse)
async def journal_pro_page():
    template = BASE_DIR / "templates" / "journal_pro.html"

    if not template.exists():
        raise HTTPException(status_code=404, detail="journal_pro_template_missing")

    return HTMLResponse(template.read_text(encoding="utf-8"))


# ─────────────────────────────────────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────────────────────────────────────

journal_router = create_journal_router(repository, get_current_user)

app.include_router(journal_router)


# ─────────────────────────────────────────────────────────────────────────────
# HEALTH
# ─────────────────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {
        "ok": True,
        "service": "MXP Journal Service",
        "version": "3.0.0",
        "central_auth": CENTRAL_AUTH,
        "architecture": "enterprise",
        "modules": {
            "routes": True,
            "parser_service": True,
            "stats_service": True,
            "journal_repository": True,
        },
    }
