"""Tests for persistent DeletedMessagesStore."""

import tempfile
import unittest
from pathlib import Path

from qt_test_case import QtTestCase
from zapzap.core.config.settings.incognito import incognito_settings_events
from zapzap.features.incognito.deleted_messages_store import DeletedMessagesStore


class DeletedMessagesStoreTests(QtTestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.store_path = Path(self._tmpdir.name) / "deleted_messages.json"
        self.store = DeletedMessagesStore(self.store_path)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_add_deduplicate_filter_and_clear(self):
        changes = []
        incognito_settings_events.deleted_messages_changed.connect(
            lambda: changes.append(True)
        )

        rec1 = self.store.add_record(
            message_id="msg-1",
            chat_jid="111@s.whatsapp.net",
            sender_name="Alice",
            body="Hello before delete",
            message_type="chat",
            timestamp=1700000000,
            account_id="acc-1",
        )
        self.assertIsNotNone(rec1)
        self.assertEqual(self.store.count(), 1)

        # Duplicate message_id is ignored
        dup = self.store.add_record(
            message_id="msg-1",
            chat_jid="111@s.whatsapp.net",
            sender_name="Alice",
            body="Duplicate",
            account_id="acc-1",
        )
        self.assertIsNone(dup)
        self.assertEqual(self.store.count(), 1)

        self.store.add_record(
            message_id="msg-2",
            chat_jid="222@s.whatsapp.net",
            sender_name="Bob",
            body="Second message",
            account_id="acc-2",
        )
        self.assertEqual(self.store.count(), 2)
        self.assertEqual(self.store.count(account_id="acc-1"), 1)
        self.assertEqual(self.store.list_records()[0].message_id, "msg-2")

        # Reload from disk
        reloaded = DeletedMessagesStore(self.store_path)
        self.assertEqual(reloaded.count(), 2)

        self.store.clear()
        self.assertEqual(self.store.count(), 0)
        self.assertEqual(len(changes), 3)

    def test_max_records_cap(self):
        for idx in range(DeletedMessagesStore.MAX_RECORDS + 15):
            self.store.add_record(
                message_id=f"id-{idx}",
                body=f"body-{idx}",
                timestamp=idx,
            )
        self.assertEqual(self.store.count(), DeletedMessagesStore.MAX_RECORDS)
        self.assertEqual(
            self.store.list_records()[0].message_id,
            f"id-{DeletedMessagesStore.MAX_RECORDS + 14}",
        )


if __name__ == "__main__":
    unittest.main()
