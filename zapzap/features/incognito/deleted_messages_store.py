"""Persistent local store for messages recovered from WhatsApp deletions."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import logging
from pathlib import Path
import time
from typing import Optional

from PyQt6.QtCore import QStandardPaths

from zapzap import __appname__
from zapzap.core.config.settings.incognito import incognito_settings_events


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DeletedMessageRecord:
    """Single recovered message retained when a sender revokes it."""

    message_id: str
    chat_jid: str
    sender_name: str
    body: str
    message_type: str
    timestamp: int
    account_id: str = ""

    @classmethod
    def from_dict(cls, data: dict) -> Optional[DeletedMessageRecord]:
        """Construct a validated record from persisted JSON data."""
        if not isinstance(data, dict):
            return None
        message_id = str(data.get("message_id") or "").strip()
        if not message_id:
            return None
        try:
            timestamp = int(data.get("timestamp") or 0)
        except (TypeError, ValueError):
            timestamp = 0
        return cls(
            message_id=message_id,
            chat_jid=str(data.get("chat_jid") or ""),
            sender_name=str(data.get("sender_name") or ""),
            body=str(data.get("body") or ""),
            message_type=str(data.get("message_type") or "chat"),
            timestamp=timestamp,
            account_id=str(data.get("account_id") or ""),
        )


class DeletedMessagesStore:
    """Persist up to 500 recovered deleted messages in JSON storage."""

    MAX_RECORDS = 500

    def __init__(self, storage_path: Path | str | None = None) -> None:
        if storage_path is not None:
            self._path = Path(storage_path)
        else:
            base = Path(
                QStandardPaths.writableLocation(
                    QStandardPaths.StandardLocation.AppLocalDataLocation
                )
            )
            self._path = base / __appname__ / "incognito" / "deleted_messages.json"

    @property
    def storage_path(self) -> Path:
        return self._path

    def _load(self) -> list[DeletedMessageRecord]:
        if not self._path.exists():
            return []
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Failed to read deleted messages store: %s", exc)
            return []
        if not isinstance(raw, list):
            return []
        records: list[DeletedMessageRecord] = []
        for item in raw:
            record = DeletedMessageRecord.from_dict(item)
            if record is not None:
                records.append(record)
        return records

    def _save(self, records: list[DeletedMessageRecord]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = [asdict(record) for record in records[: self.MAX_RECORDS]]
        self._path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def add_record(
        self,
        *,
        message_id: str,
        chat_jid: str = "",
        sender_name: str = "",
        body: str = "",
        message_type: str = "chat",
        timestamp: int | None = None,
        account_id: str = "",
    ) -> Optional[DeletedMessageRecord]:
        """Add a recovered deleted message, deduplicating by message_id."""
        normalized_id = str(message_id or "").strip()
        if not normalized_id:
            return None

        records = self._load()
        if any(existing.message_id == normalized_id for existing in records):
            return None

        ts = int(timestamp) if timestamp is not None else int(time.time())
        record = DeletedMessageRecord(
            message_id=normalized_id,
            chat_jid=str(chat_jid or ""),
            sender_name=str(sender_name or ""),
            body=str(body or ""),
            message_type=str(message_type or "chat"),
            timestamp=ts,
            account_id=str(account_id or ""),
        )
        records.insert(0, record)
        records = records[: self.MAX_RECORDS]
        self._save(records)
        incognito_settings_events.deleted_messages_changed.emit()
        return record

    def list_records(self, account_id: str | None = None) -> list[DeletedMessageRecord]:
        """Return stored records ordered newest first, optionally filtered by account."""
        records = self._load()
        if account_id is None:
            return records
        target = str(account_id)
        return [record for record in records if record.account_id == target]

    def count(self, account_id: str | None = None) -> int:
        """Return total number of stored recovered messages."""
        return len(self.list_records(account_id=account_id))

    def clear(self) -> None:
        """Delete all persisted recovered messages."""
        had_records = self._path.exists() and self.count() > 0
        if self._path.exists():
            try:
                self._path.unlink()
            except OSError as exc:
                logger.warning("Failed to remove deleted messages store: %s", exc)
                self._save([])
        if had_records:
            incognito_settings_events.deleted_messages_changed.emit()
