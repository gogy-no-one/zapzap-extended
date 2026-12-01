"""Native WebEngine script assembly and lifecycle manager for WAIncognito."""

from __future__ import annotations

import base64
import json
import logging
from pathlib import Path
from typing import Any

from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEngineScript


logger = logging.getLogger(__name__)


_PHONE_SVG = (
    '<svg viewBox="4 4 24 24" xmlns="http://www.w3.org/2000/svg">'
    '<path fill="currentColor" d="M21.999 4h-12c-1.104 0-1.999 0.896-1.999 2v20'
    "c0 1.104 0.895 2 1.999 2h12c1.105 0 2.001-0.896 2.001-2v-20"
    "c0-1.104-0.896-2-2.001-2zM13 5h5l0.062 1h-5.062v-1zM15.979 26.5"
    "c-0.552 0-1-0.447-1-1s0.448-1 1-1c0.553 0 1 0.447 1 1s-0.448 1-1 1z"
    'M21.999 23h-12l0.021-16h11.979v16z"></path></svg>'
)

_COMPUTER_SVG = (
    '<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">'
    '<g fill="none" stroke="currentColor" stroke-width="1.91" stroke-miterlimit="10">'
    '<line x1="8.18" y1="22.5" x2="9.14" y2="17.73"/>'
    '<line x1="5.32" y1="22.5" x2="18.68" y2="22.5"/>'
    '<rect x="1.5" y="1.5" width="21" height="16.23" rx="1.91"/>'
    '<line x1="15.75" y1="22.5" x2="14.8" y2="17.73"/>'
    '<line x1="1.5" y1="13.91" x2="22.5" y2="13.91"/>'
    "</g></svg>"
)

_DOWNLOAD_SVG = (
    '<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">'
    '<path fill="#ffffff" d="M12 3a1 1 0 0 1 1 1v9.59l3.3-3.3a1 1 0 1 1 1.4 1.42'
    "l-5 5a1 1 0 0 1-1.4 0l-5-5a1 1 0 1 1 1.4-1.42L11 13.59V4a1 1 0 0 1 1-1z"
    'M5 18a1 1 0 0 1 1-1h12a1 1 0 1 1 0 2H6a1 1 0 0 1-1-1z"/></svg>'
)


def _svg_data_uri(svg_markup: str) -> str:
    encoded = base64.b64encode(svg_markup.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


class IncognitoManager:
    """Assemble and inject native WAIncognito scripts into Qt WebEngine profiles."""

    EARLY_SCRIPT_NAME = "zapzap_incognito_early"
    UI_SCRIPT_NAME = "zapzap_incognito_ui"

    EARLY_SCRIPT_FILES = (
        "comms_worker_fix.js",
        "ws_hook.js",
        "lib/pbf.3.0.5.min.js",
        "lib/libsignal-protocol-ee5b8ba.min.js",
        "lib/pako.js",
        "parsing/binary_reader.js",
        "parsing/binary_writer.js",
        "parsing/node_reader_writer.js",
        "parsing/protobuf/WhisperTextProtocol.js",
        "parsing/protobuf/WAProto.js",
        "utils.js",
        "ui_class_names.js",
        "multi_device.js",
        "node_handler.js",
        "interception.js",
    )

    UI_SCRIPT_FILES = (
        "lib/velocity.min.js",
        "injected_ui.js",
        "status_download.js",
        "zapzap_incognito_bridge.js",
    )

    MODULERAID_SCRIPT_FILE = "lib/moduleraid.js"
    CSS_FILE = "incognito.css"

    @classmethod
    def scripts_dir(cls) -> Path:
        return Path(__file__).resolve().parent / "scripts"

    @classmethod
    def _read_script(cls, relative_path: str) -> str:
        path = cls.scripts_dir() / relative_path
        return path.read_text(encoding="utf-8")

    @classmethod
    def build_assets_payload(cls) -> dict[str, str]:
        return {
            "phoneSvg": _PHONE_SVG,
            "computerSvg": _COMPUTER_SVG,
            "downloadSvgUrl": _svg_data_uri(_DOWNLOAD_SVG),
        }

    @classmethod
    def build_early_script_source(cls, options: dict[str, Any]) -> str:
        """Build the DocumentCreation script containing protocol hooks & crypto."""
        preamble = (
            f"window.__zapzapIncognitoInitialOptions = {json.dumps(options)};\n"
            f"window.__zapzapIncognitoAssets = {json.dumps(cls.build_assets_payload())};\n"
        )
        chunks = [cls._read_script(rel) for rel in cls.EARLY_SCRIPT_FILES]
        return preamble + "\n;\n".join(chunks)

    @classmethod
    def build_ui_script_source(cls) -> str:
        """Build the DocumentReady script containing styles, UI handlers, and bridge."""
        css_text = cls._read_script(cls.CSS_FILE)
        css_injector = (
            "(() => {\n"
            f"  const css = {json.dumps(css_text)};\n"
            '  let style = document.getElementById("zapzap-incognito-style");\n'
            "  if (!style) {\n"
            '    style = document.createElement("style");\n'
            '    style.id = "zapzap-incognito-style";\n'
            "    (document.head || document.documentElement).appendChild(style);\n"
            "  }\n"
            "  style.textContent = css;\n"
            "})();"
        )
        chunks = [css_injector] + [cls._read_script(rel) for rel in cls.UI_SCRIPT_FILES]
        moduleraid = cls._read_script(cls.MODULERAID_SCRIPT_FILE)
        delayed_moduleraid = (
            "setTimeout(() => {\n"
            "  try {\n"
            f"{moduleraid}\n"
            "  } catch (e) {\n"
            '    console.warn("ZapZap Incognito: moduleRaid init error", e);\n'
            "  }\n"
            "}, 10);"
        )
        chunks.append(delayed_moduleraid)
        return "\n;\n".join(chunks)

    @classmethod
    def _remove_existing(cls, profile: QWebEngineProfile, name: str) -> None:
        scripts = profile.scripts()
        for existing in list(scripts.find(name)):
            scripts.remove(existing)

    @classmethod
    def install_scripts(
        cls,
        profile: QWebEngineProfile,
        options: dict[str, Any],
    ) -> None:
        """Install or refresh native WAIncognito scripts on a WebEngine profile."""
        if profile is None:
            return

        try:
            early_source = cls.build_early_script_source(options)
            ui_source = cls.build_ui_script_source()
        except OSError:
            logger.exception("Failed to read WAIncognito script assets")
            return

        cls._remove_existing(profile, cls.EARLY_SCRIPT_NAME)
        cls._remove_existing(profile, cls.UI_SCRIPT_NAME)

        early_script = QWebEngineScript()
        early_script.setName(cls.EARLY_SCRIPT_NAME)
        early_script.setInjectionPoint(
            QWebEngineScript.InjectionPoint.DocumentCreation
        )
        early_script.setRunsOnSubFrames(False)
        early_script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
        early_script.setSourceCode(early_source)
        profile.scripts().insert(early_script)

        ui_script = QWebEngineScript()
        ui_script.setName(cls.UI_SCRIPT_NAME)
        ui_script.setInjectionPoint(
            QWebEngineScript.InjectionPoint.DocumentReady
        )
        ui_script.setRunsOnSubFrames(False)
        ui_script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
        ui_script.setSourceCode(ui_source)
        profile.scripts().insert(ui_script)

    @staticmethod
    def build_live_update_js(options: dict[str, Any]) -> str:
        """Return JS to push updated incognito options to an already-loaded page."""
        return (
            "window.__zapzapIncognito && "
            f"window.__zapzapIncognito.updateOptions({json.dumps(options)});"
        )
