"""Tests for native WAIncognito WebEngine script bundle assembly."""

import json
import unittest

from PyQt6.QtWebEngineCore import QWebEngineProfile

from qt_test_case import QtTestCase
from zapzap.core.config.settings.incognito import IncognitoSettings
from zapzap.features.incognito.incognito_manager import IncognitoManager


class IncognitoManagerTests(QtTestCase):
    def test_assembled_scripts_contain_no_browser_extension_apis(self):
        opts = IncognitoSettings().to_runtime_options()
        early = IncognitoManager.build_early_script_source(opts)
        ui = IncognitoManager.build_ui_script_source()
        combined = early + "\n" + ui

        for forbidden in (
            "chrome.runtime",
            "browser.runtime",
            "chrome.storage",
            "browser.storage",
            "chrome-extension://",
            "moz-extension://",
        ):
            self.assertNotIn(forbidden, combined)

        self.assertIn("window.__zapzapIncognitoInitialOptions", early)
        self.assertIn("window.__zapzapIncognitoAssets", early)
        self.assertIn("downloadSvgUrl", early)
        self.assertIn("data:image/svg+xml;base64,", early)
        self.assertIn("zapzap-incognito-style", ui)
        self.assertIn("window.__zapzapIncognito", ui)

    def test_install_scripts_replaces_existing_entries(self):
        profile = QWebEngineProfile("incognito-test-profile")
        try:
            opts = IncognitoSettings().to_runtime_options()
            IncognitoManager.install_scripts(profile, opts)
            self.assertEqual(
                len(profile.scripts().find(IncognitoManager.EARLY_SCRIPT_NAME)),
                1,
            )
            self.assertEqual(
                len(profile.scripts().find(IncognitoManager.UI_SCRIPT_NAME)),
                1,
            )

            opts["enabled"] = False
            IncognitoManager.install_scripts(profile, opts)
            self.assertEqual(
                len(profile.scripts().find(IncognitoManager.EARLY_SCRIPT_NAME)),
                1,
            )
            self.assertEqual(
                len(profile.scripts().find(IncognitoManager.UI_SCRIPT_NAME)),
                1,
            )
        finally:
            profile.deleteLater()

    def test_build_live_update_js_embeds_valid_json(self):
        opts = {"enabled": True, "safetyDelay": 15}
        js = IncognitoManager.build_live_update_js(opts)
        self.assertTrue(js.startswith("window.__zapzapIncognito && "))
        payload = js.split("updateOptions(", 1)[1].rsplit(");", 1)[0]
        self.assertEqual(json.loads(payload), opts)


if __name__ == "__main__":
    unittest.main()
