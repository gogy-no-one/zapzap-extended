"""Unit tests for IncognitoSettings domain and runtime option projection."""

import unittest

from qt_test_case import QtTestCase
from zapzap.core.config.settings.incognito import (
    IncognitoSettings,
    incognito_settings_events,
)
from zapzap.core.config.settings_manager import SettingsManager


class IncognitoSettingsTests(QtTestCase):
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

    def tearDown(self):
        for key in self._keys:
            SettingsManager.remove(key)

    def test_defaults_and_runtime_options(self):
        settings = IncognitoSettings()
        self.assertTrue(settings.enabled)
        self.assertTrue(settings.block_read_receipts)
        self.assertFalse(settings.hide_online_presence)
        self.assertFalse(settings.hide_typing_indicator)
        self.assertTrue(settings.save_deleted_messages)
        self.assertTrue(settings.show_device_types)
        self.assertTrue(settings.auto_receipt_on_reply)
        self.assertEqual(settings.safety_delay_seconds, 0)
        self.assertTrue(settings.allow_status_download)
        self.assertTrue(settings.show_read_warning)

        opts = settings.to_runtime_options()
        self.assertEqual(
            opts,
            {
                "enabled": True,
                "readConfirmationsHook": True,
                "onlineUpdatesHook": False,
                "typingUpdatesHook": False,
                "saveDeletedMsgs": True,
                "showDeviceTypes": True,
                "autoReceiptOnReplay": True,
                "safetyDelay": 0,
                "allowStatusDownload": True,
                "showReadWarning": True,
            },
        )

    def test_master_toggle_disables_all_runtime_hooks(self):
        settings = IncognitoSettings()
        settings.hide_online_presence = True
        settings.hide_typing_indicator = True
        settings.safety_delay_seconds = 10
        settings.enabled = False

        opts = settings.to_runtime_options()
        self.assertFalse(opts["enabled"])
        self.assertFalse(opts["readConfirmationsHook"])
        self.assertFalse(opts["onlineUpdatesHook"])
        self.assertFalse(opts["typingUpdatesHook"])
        self.assertFalse(opts["saveDeletedMsgs"])
        self.assertFalse(opts["showDeviceTypes"])
        self.assertFalse(opts["autoReceiptOnReplay"])
        self.assertEqual(opts["safetyDelay"], 0)
        self.assertFalse(opts["allowStatusDownload"])
        self.assertEqual(settings.active_feature_summary(), [])

    def test_safety_delay_clamping_and_signals(self):
        settings = IncognitoSettings()
        emissions = []
        incognito_settings_events.options_changed.connect(
            lambda: emissions.append(True)
        )

        settings.safety_delay_seconds = -5
        self.assertEqual(settings.safety_delay_seconds, 0)

        settings.safety_delay_seconds = 99
        self.assertEqual(settings.safety_delay_seconds, 30)
        self.assertEqual(len(emissions), 1)

        # Setting same value should not re-emit
        settings.safety_delay_seconds = 30
        self.assertEqual(len(emissions), 1)

        settings.hide_online_presence = True
        self.assertEqual(len(emissions), 2)
        self.assertIn("Online presence hidden", settings.active_feature_summary())


if __name__ == "__main__":
    unittest.main()
