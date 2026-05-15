"""
MXP Journal Service — Architecture Enterprise
=============================================
Service indépendant : FastAPI + uvicorn
Port : 8001
Repo : mxp-journal-service
Auth : délègue à mxp_dev_elite (central auth)
"""

from fastapi import FastAPI, Request, HTTPException, Header, UploadFile, File, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from typing import Optional
import sys, os, json, datetime

# Auth central
sys.path.insert(0, '/home/ubuntu/mxp_dev_elite')
try:
    from mxp.auth.service import get_user_from_token
    CENTRAL_AUTH = True
except Exception as e:
    print(f"[journal] Central auth not loaded: {e}")
    CENTRAL_AUTH = False

BASE_DIR = Path(__file__).resolve().parent.parent
RUNTIME_DIR = BASE_DIR / "runtime" / "journals"
RUNTIME_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="MXP Journal Service", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://app.mxp-performance.shop"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


# ─── AUTH HELPER ─────────────────────────────────────────────────────────────

def get_current_user(authorization: Optional[str] = None):
    if not CENTRAL_AUTH:
        return {"user_id": "demo", "email": "demo@mxp-performance.shop", "plan": "MXP_ELITE"}
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="missing_token")
    token = authorization.split(" ")[1]
    user = get_user_from_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="invalid_token")
    return user


# ─── PAGES HTML ──────────────────────────────────────────────────────────────


@app.get("/login", response_class=HTMLResponse)
async def login_page():
    return HTMLResponse(open(BASE_DIR / "templates" / "login.html").read())

@app.get("/journal", response_class=HTMLResponse)
async def journal_page():
    return HTMLResponse(open(BASE_DIR / "templates" / "journal.html").read())

@app.get("/journal-pro", response_class=HTMLResponse)
async def journal_pro_page():
    return HTMLResponse(open(BASE_DIR / "templates" / "journal_pro.html").read())


# ─── API JOURNAL ─────────────────────────────────────────────────────────────

@app.get("/api/journal/status")
async def journal_status(authorization: Optional[str] = Header(None)):
    user = get_current_user(authorization)
    user_id = user.get("user_id", "demo")
    journal_path = RUNTIME_DIR / f"{user_id}.json"
    has_journal = journal_path.exists()
    entries = 0
    if has_journal:
        try:
            data = json.loads(journal_path.read_text())
            entries = len(data.get("trades", []))
        except:
            pass
    return {
        "ok": True,
        "user_id": user_id,
        "has_journal": has_journal,
        "entries": entries,
        "plan": user.get("plan", "free")
    }

@app.post("/api/journal/upload")
async def journal_upload(
    file: UploadFile = File(...),
    account_id: str = Form(default=""),
    authorization: Optional[str] = Header(None)
):
    user = get_current_user(authorization)
    user_id = user.get("user_id", "demo")
    
    content = await file.read()
    
    # Sauvegarder le fichier brut
    upload_path = RUNTIME_DIR / f"{user_id}_upload_{file.filename}"
    upload_path.write_bytes(content)
    
    # Parser le CSV MT5
    try:
        trades = parse_mt5_csv(content.decode("utf-8", errors="ignore"))
        journal_data = {
            "user_id": user_id,
            "account_id": account_id or user_id,
            "filename": file.filename,
            "uploaded_at": datetime.datetime.utcnow().isoformat(),
            "trades": trades,
            "stats": compute_stats(trades)
        }
        journal_path = RUNTIME_DIR / f"{user_id}.json"
        journal_path.write_text(json.dumps(journal_data, ensure_ascii=False, indent=2))
        return {"ok": True, "trades": len(trades), "stats": journal_data["stats"]}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Parse error: {str(e)}")

@app.get("/api/journal/data")
async def journal_data(authorization: Optional[str] = Header(None)):
    user = get_current_user(authorization)
    user_id = user.get("user_id", "demo")
    journal_path = RUNTIME_DIR / f"{user_id}.json"
    if not journal_path.exists():
        return {"ok": True, "trades": [], "stats": {}, "has_data": False}
    data = json.loads(journal_path.read_text())
    return {"ok": True, **data, "has_data": True}

@app.get("/api/journal/stats")
async def journal_stats(authorization: Optional[str] = Header(None)):
    user = get_current_user(authorization)
    user_id = user.get("user_id", "demo")
    journal_path = RUNTIME_DIR / f"{user_id}.json"
    if not journal_path.exists():
        return {"ok": True, "stats": {}}
    data = json.loads(journal_path.read_text())
    return {"ok": True, "stats": data.get("stats", {})}

@app.delete("/api/journal/reset")
async def journal_reset(authorization: Optional[str] = Header(None)):
    user = get_current_user(authorization)
    user_id = user.get("user_id", "demo")
    journal_path = RUNTIME_DIR / f"{user_id}.json"
    if journal_path.exists():
        journal_path.unlink()
    return {"ok": True, "message": "Journal réinitialisé"}

@app.get("/api/journal/sync-status")
async def sync_status(authorization: Optional[str] = Header(None)):
    user = get_current_user(authorization)
    return {"ok": True, "status": "ready", "user": user.get("user_id")}

@app.get("/health")
async def health():
    return {
        "ok": True,
        "service": "MXP Journal Service",
        "version": "2.0.0",
        "central_auth": CENTRAL_AUTH,
        "architecture": "enterprise"
    }


# ─── HELPERS ─────────────────────────────────────────────────────────────────

def parse_mt5_csv(content: str) -> list:
    """Parse un export CSV MT5 en liste de trades."""
    trades = []
    lines = content.strip().split("\n")
    header = None
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip().strip('"') for p in line.split("\t")]
        if len(parts) < 8:
            parts = [p.strip().strip('"') for p in line.split(",")]
        if header is None:
            header = [h.lower().replace(" ", "_") for h in parts]
            continue
        if len(parts) >= len(header):
            trade = dict(zip(header, parts))
            trades.append(trade)
    return trades

def compute_stats(trades: list) -> dict:
    """Calcule les stats de base depuis les trades."""
    if not trades:
        return {}
    try:
        profits = []
        for t in trades:
            for key in ["profit", "p/l", "gain"]:
                if key in t:
                    try:
                        profits.append(float(t[key].replace(",", ".")))
                        break
                    except:
                        pass
        if not profits:
            return {"total_trades": len(trades)}
        wins = [p for p in profits if p > 0]
        losses = [p for p in profits if p < 0]
        return {
            "total_trades": len(trades),
            "total_pnl": round(sum(profits), 2),
            "win_rate": round(len(wins) / len(profits) * 100, 1) if profits else 0,
            "avg_win": round(sum(wins) / len(wins), 2) if wins else 0,
            "avg_loss": round(sum(losses) / len(losses), 2) if losses else 0,
            "best_trade": round(max(profits), 2) if profits else 0,
            "worst_trade": round(min(profits), 2) if profits else 0,
        }
    except Exception as e:
        return {"total_trades": len(trades), "error": str(e)}
