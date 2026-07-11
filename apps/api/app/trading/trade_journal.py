from __future__ import annotations

from datetime import datetime
from typing import Any

from app.state import audit_logs, paper_account, trade_journal
from app.trading.exceptions import OrderNotFoundError
from app.trading.schemas import JournalCreate, JournalUpdate


def audit(action: str, entity_type: str, entity_id: int | str | None, metadata: dict[str, Any]) -> None:
    audit_logs.append(
        {
            "id": len(audit_logs) + 1,
            "user_id": paper_account.get("user_id", 1),
            "action": action,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "metadata": metadata,
            "details": metadata,
            "created_at": datetime.now().isoformat(),
        }
    )


class TradeJournal:
    def list_entries(self) -> list[dict[str, Any]]:
        return sorted(trade_journal, key=lambda item: item["created_at"], reverse=True)

    def create_entry(self, payload: JournalCreate) -> dict[str, Any]:
        now = datetime.now().isoformat()
        entry = {
            "id": max((item["id"] for item in trade_journal), default=0) + 1,
            "account_id": paper_account["id"],
            "order_id": payload.order_id,
            "symbol": payload.symbol,
            "note": payload.note,
            "emotion": payload.emotion,
            "mistake_tags": payload.mistake_tags,
            "created_at": now,
            "updated_at": now,
        }
        trade_journal.append(entry)
        audit("TRADE_JOURNAL_CREATED", "trade_journal", entry["id"], entry)
        return entry

    def update_entry(self, journal_id: int, payload: JournalUpdate) -> dict[str, Any]:
        entry = next((item for item in trade_journal if item["id"] == journal_id), None)
        if entry is None:
            raise OrderNotFoundError("Journal kaydı bulunamadı")
        entry.update(
            note=payload.note,
            emotion=payload.emotion,
            mistake_tags=payload.mistake_tags,
            updated_at=datetime.now().isoformat(),
        )
        audit("TRADE_JOURNAL_UPDATED", "trade_journal", journal_id, entry)
        return entry

    def delete_entry(self, journal_id: int) -> dict[str, Any]:
        index = next((index for index, item in enumerate(trade_journal) if item["id"] == journal_id), None)
        if index is None:
            raise OrderNotFoundError("Journal kaydı bulunamadı")
        entry = trade_journal.pop(index)
        audit("TRADE_JOURNAL_DELETED", "trade_journal", journal_id, entry)
        return {"status": "deleted", "id": journal_id}
