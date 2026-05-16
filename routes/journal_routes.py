"""
MXP Journal - API Routes
Routes métier du Journal.
"""

import datetime
import re
from typing import Optional

from fastapi import APIRouter, Header, UploadFile, File, Form, HTTPException

from services.parser_service import parse_mt5_csv, safe_filename
from services.stats_service import compute_stats
from storage.journal_repository import JournalRepository


router = APIRouter(tags=["journal"])


def safe_user_id(user: dict) -> str:
    raw = str(user.get("user_id") or user.get("email") or "demo")
    return re.sub(r"[^a-zA-Z0-9_.@-]", "_", raw)


def create_journal_router(repository: JournalRepository, get_current_user):
    @router.get("/api/journal/status")
    async def journal_status(authorization: Optional[str] = Header(None)):
        user = get_current_user(authorization)
        user_id = safe_user_id(user)

        has_journal = repository.exists(user_id)
        entries = repository.count_entries(user_id) if has_journal else 0

        return {
            "ok": True,
            "user_id": user_id,
            "has_journal": has_journal,
            "entries": entries,
            "plan": user.get("plan", "free"),
        }

    @router.post("/api/journal/upload")
    async def journal_upload(
        file: UploadFile = File(...),
        account_id: str = Form(default=""),
        authorization: Optional[str] = Header(None),
    ):
        user = get_current_user(authorization)
        user_id = safe_user_id(user)

        filename = safe_filename(file.filename or "upload.csv")
        content = await file.read()

        if not content:
            raise HTTPException(status_code=400, detail="empty_file")

        timestamp = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        upload_path = repository.save_upload(user_id, filename, content, timestamp)

        try:
            decoded = content.decode("utf-8", errors="ignore")
            trades = parse_mt5_csv(decoded)
            stats = compute_stats(trades)

            journal_data = {
                "user_id": user_id,
                "account_id": account_id or user_id,
                "filename": filename,
                "uploaded_at": datetime.datetime.utcnow().isoformat(),
                "source": "mt5_csv",
                "trades": trades,
                "stats": stats,
                "raw_upload_path": str(upload_path),
            }

            repository.write(user_id, journal_data)

            return {
                "ok": True,
                "user_id": user_id,
                "filename": filename,
                "trades": len(trades),
                "stats": stats,
            }

        except Exception as e:
            raise HTTPException(status_code=400, detail=f"parse_error: {str(e)}")

    @router.get("/api/journal/data")
    async def journal_data(authorization: Optional[str] = Header(None)):
        user = get_current_user(authorization)
        user_id = safe_user_id(user)

        data = repository.read(user_id)

        if not data:
            return {
                "ok": True,
                "user_id": user_id,
                "trades": [],
                "stats": {},
                "has_data": False,
            }

        return {
            "ok": True,
            **data,
            "has_data": True,
        }

    @router.get("/dashboard-data")
    async def dashboard_data_alias(authorization: Optional[str] = Header(None)):
        return await journal_data(authorization)

    @router.get("/api/journal/stats")
    async def journal_stats(authorization: Optional[str] = Header(None)):
        user = get_current_user(authorization)
        user_id = safe_user_id(user)

        data = repository.read(user_id)

        if not data:
            return {
                "ok": True,
                "user_id": user_id,
                "stats": {},
            }

        return {
            "ok": True,
            "user_id": user_id,
            "stats": data.get("stats", {}),
        }

    @router.delete("/api/journal/reset")
    async def journal_reset(authorization: Optional[str] = Header(None)):
        user = get_current_user(authorization)
        user_id = safe_user_id(user)

        repository.delete(user_id)

        return {
            "ok": True,
            "user_id": user_id,
            "message": "Journal réinitialisé",
        }

    @router.get("/api/journal/sync-status")
    async def sync_status(authorization: Optional[str] = Header(None)):
        user = get_current_user(authorization)
        user_id = safe_user_id(user)

        return {
            "ok": True,
            "status": "ready",
            "user": user_id,
        }

    return router
