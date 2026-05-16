"""
MXP Journal - Repository
Gère le stockage fichier du Journal.
"""

import json
from pathlib import Path
from typing import Dict, Optional


class JournalRepository:
    def __init__(self, runtime_dir: Path):
        self.runtime_dir = runtime_dir
        self.uploads_dir = runtime_dir / "uploads"
        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        self.uploads_dir.mkdir(parents=True, exist_ok=True)

    def journal_path(self, user_id: str) -> Path:
        return self.runtime_dir / f"{user_id}.json"

    def exists(self, user_id: str) -> bool:
        return self.journal_path(user_id).exists()

    def read(self, user_id: str) -> Optional[Dict]:
        path = self.journal_path(user_id)
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def write(self, user_id: str, data: Dict) -> None:
        path = self.journal_path(user_id)
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def delete(self, user_id: str) -> bool:
        path = self.journal_path(user_id)
        if path.exists():
            path.unlink()
            return True
        return False

    def save_upload(self, user_id: str, filename: str, content: bytes, timestamp: str) -> Path:
        upload_path = self.uploads_dir / f"{user_id}_{timestamp}_{filename}"
        upload_path.write_bytes(content)
        return upload_path

    def count_entries(self, user_id: str) -> int:
        data = self.read(user_id)
        if not data:
            return 0
        return len(data.get("trades", []))
