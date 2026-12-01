"""UI regression tests for Incognito settings page, quick panel, and dialog."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from qt_test_case import QtTestCase
from zapzap.core.config.settings.incognito import IncognitoSettings
from zapzap.core.config.settings_manager import SettingsManager
from zapzap.features.incognito.deleted_messages_dialog import DeletedMessagesDialog
from zapzap.features.incognito.deleted_messages_store import DeletedMessagesStore
from zapzap.features.incognito.quick_panel import IncognitoQuickPanel
from zapzap.features.settings.pages.incognito.controller import (
    IncognitoSettingsController,
)
from zapzap.features.settings.pages.incognito.model import IncognitoSettingsModel
from zapzap.features.settings.shell.settings_controller import SettingsController


class IncognitoSettingsUiTests(QtTestCase):
    def setUp(self):
        self._keys = [
            "incognito/enabled",
            "incognito/block_read_receipts",
            "incognito/hide_online_presence",
            "incognito/hide_typing_indicator",
            "incognito/save_deleted_messages",
            "incognito/show_device_types",
            "incognito/auto_receipt_on_reply",
            "incognito/safety_delay_seconds",
            "incognito/allow_status_download",
            "incognito/show_read_warning",
        ]
        for key in self._keys:
            SettingsManager.remove(key)
        self._tmpdir = tempfile.TemporaryDirectory()
        self.store = DeletedMessagesStore(
            Path(self._tmpdir.name) / "deleted.json"
        )
        self.settings = IncognitoSettings()

    def tearDown(self):
        for key in self._keys:
            SettingsManager.remove(key)
        self._tmpdir.cleanup()

    def test_settings_controller_loads_and_persists_all_controls(self):
        model = IncognitoSettingsModel(self.settings, self.store)
        page = IncognitoSettingsController(model=model)

        self.assertTrue(page.enabledCheckBox.isChecked())
        self.assertTrue(page.blockReadReceiptsCheckBox.isChecked())
        self.assertFalse(page.hideOnlineCheckBox.isChecked())
        self.assertFalse(page.hideTypingCheckBox.isChecked())

        page.hideOnlineCheckBox.setChecked(True)
        page.hideTypingCheckBox.setChecked(True)
        page.allowStatusDownloadCheckBox.setChecked(False)
        delay_idx = page.safetyDelayComboBox.findData(15)
        page.safetyDelayComboBox.setCurrentIndex(delay_idx)

        self.assertTrue(self.settings.hide_online_presence)
        self.assertTrue(self.settings.hide_typing_indicator)
        self.assertFalse(self.settings.allow_status_download)
        self.assertEqual(self.settings.safety_delay_seconds, 15)

        page.enabledCheckBox.setChecked(False)
        self.assertFalse(self.settings.enabled)
        self.assertFalse(page.block_read_receipts_row.isEnabled())
        self.assertFalse(page.hide_online_row.isEnabled())

    def test_quick_panel_syncs_and_toggles_settings(self):
        panel = IncognitoQuickPanel(
            settings=self.settings,
            deleted_store=self.store,
        )
        self.assertTrue(panel.row_enabled.switch.isChecked())
        panel.row_hide_online.switch.setChecked(True)
        self.assertTrue(self.settings.hide_online_presence)

        self.store.add_record(
            message_id="m-1",
            sender_name="Carol",
            body="Removed text",
        )
        self.assertIn("1", panel.btn_deleted.text())

    def test_deleted_messages_dialog_filters_records(self):
        self.store.add_record(
            message_id="m-1",
            chat_jid="111@s.whatsapp.net",
            sender_name="Alice",
            body="First secret",
        )
        self.store.add_record(
            message_id="m-2",
            chat_jid="222@s.whatsapp.net",
            sender_name="Bob",
            body="Second secret",
        )
        dialog = DeletedMessagesDialog(self.store)
        self.assertEqual(dialog.tree.topLevelItemCount(), 2)

        dialog.search_input.setText("Alice")
        self.assertEqual(dialog.tree.topLevelItemCount(), 1)
        self.assertEqual(dialog.tree.topLevelItem(0).text(0), "Alice")

    def test_settings_shell_lazy_loads_incognito_page(self):
        window = SimpleNamespace(
            request_quit=Mock(),
            close_settings=Mock(),
            open_donations=Mock(),
        )
        self.app.getWindow = Mock(return_value=window)
        self.addCleanup(delattr, self.app, "getWindow")

        shell = SettingsController()
        page = shell.open_page_id("incognito")
        self.assertIsInstance(page, IncognitoSettingsController)
        self.assertEqual(shell.current_page_id, "incognito")


if __name__ == "__main__":
    unittest.main()
