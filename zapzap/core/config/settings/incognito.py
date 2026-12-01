"""Incognito privacy settings domain."""

from __future__ import annotations

from gettext import gettext as _
from typing import Any

from PyQt6.QtCore import QObject, pyqtSignal

from zapzap.core.config.settings.base import BaseSettings


class IncognitoSettingsEvents(QObject):
    """Notify live browser pages and UI components of incognito state changes."""

    options_changed = pyqtSignal()
    status_changed = pyqtSignal(bool)
    deleted_messages_changed = pyqtSignal()


incognito_settings_events = IncognitoSettingsEvents()


class IncognitoSettings(BaseSettings):
    """Semantic access to native WAIncognito privacy settings."""

    MAX_SAFETY_DELAY_SECONDS = 30

    _ENABLED = ("incognito/enabled", True)
    _BLOCK_READ_RECEIPTS = ("incognito/block_read_receipts", True)
    _HIDE_ONLINE_PRESENCE = ("incognito/hide_online_presence", False)
    _HIDE_TYPING_INDICATOR = ("incognito/hide_typing_indicator", False)
    _SAVE_DELETED_MESSAGES = ("incognito/save_deleted_messages", True)
    _SHOW_DEVICE_TYPES = ("incognito/show_device_types", True)
    _AUTO_RECEIPT_ON_REPLY = ("incognito/auto_receipt_on_reply", True)
    _SAFETY_DELAY_SECONDS = ("incognito/safety_delay_seconds", 0)
    _ALLOW_STATUS_DOWNLOAD = ("incognito/allow_status_download", True)
    _SHOW_READ_WARNING = ("incognito/show_read_warning", True)

    @staticmethod
    def clamp_safety_delay(value: int) -> int:
        """Clamp safety delay in seconds to [0, MAX_SAFETY_DELAY_SECONDS]."""
        try:
            numeric = int(value)
        except (TypeError, ValueError):
            numeric = 0
        return max(0, min(IncognitoSettings.MAX_SAFETY_DELAY_SECONDS, numeric))

    def _set_bool_and_notify(self, setting: tuple[str, bool], value: bool) -> None:
        normalized = bool(value)
        if self._get_bool(setting) != normalized:
            self._set_bool(setting, normalized)
            incognito_settings_events.options_changed.emit()

    @property
    def enabled(self) -> bool:
        return self._get_bool(self._ENABLED)

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._set_bool_and_notify(self._ENABLED, value)

    @property
    def block_read_receipts(self) -> bool:
        return self._get_bool(self._BLOCK_READ_RECEIPTS)

    @block_read_receipts.setter
    def block_read_receipts(self, value: bool) -> None:
        self._set_bool_and_notify(self._BLOCK_READ_RECEIPTS, value)

    @property
    def hide_online_presence(self) -> bool:
        return self._get_bool(self._HIDE_ONLINE_PRESENCE)

    @hide_online_presence.setter
    def hide_online_presence(self, value: bool) -> None:
        self._set_bool_and_notify(self._HIDE_ONLINE_PRESENCE, value)

    @property
    def hide_typing_indicator(self) -> bool:
        return self._get_bool(self._HIDE_TYPING_INDICATOR)

    @hide_typing_indicator.setter
    def hide_typing_indicator(self, value: bool) -> None:
        self._set_bool_and_notify(self._HIDE_TYPING_INDICATOR, value)

    @property
    def save_deleted_messages(self) -> bool:
        return self._get_bool(self._SAVE_DELETED_MESSAGES)

    @save_deleted_messages.setter
    def save_deleted_messages(self, value: bool) -> None:
        self._set_bool_and_notify(self._SAVE_DELETED_MESSAGES, value)

    @property
    def show_device_types(self) -> bool:
        return self._get_bool(self._SHOW_DEVICE_TYPES)

    @show_device_types.setter
    def show_device_types(self, value: bool) -> None:
        self._set_bool_and_notify(self._SHOW_DEVICE_TYPES, value)

    @property
    def auto_receipt_on_reply(self) -> bool:
        return self._get_bool(self._AUTO_RECEIPT_ON_REPLY)

    @auto_receipt_on_reply.setter
    def auto_receipt_on_reply(self, value: bool) -> None:
        self._set_bool_and_notify(self._AUTO_RECEIPT_ON_REPLY, value)

    @property
    def safety_delay_seconds(self) -> int:
        try:
            raw = self._get_int(self._SAFETY_DELAY_SECONDS)
        except (TypeError, ValueError):
            raw = 0
        return self.clamp_safety_delay(raw)

    @safety_delay_seconds.setter
    def safety_delay_seconds(self, value: int) -> None:
        clamped = self.clamp_safety_delay(value)
        if self.safety_delay_seconds != clamped:
            self._set_int(self._SAFETY_DELAY_SECONDS, clamped)
            incognito_settings_events.options_changed.emit()

    @property
    def allow_status_download(self) -> bool:
        return self._get_bool(self._ALLOW_STATUS_DOWNLOAD)

    @allow_status_download.setter
    def allow_status_download(self, value: bool) -> None:
        self._set_bool_and_notify(self._ALLOW_STATUS_DOWNLOAD, value)

    @property
    def show_read_warning(self) -> bool:
        return self._get_bool(self._SHOW_READ_WARNING)

    @show_read_warning.setter
    def show_read_warning(self, value: bool) -> None:
        self._set_bool_and_notify(self._SHOW_READ_WARNING, value)

    def to_runtime_options(self) -> dict[str, Any]:
        """Return runtime options formatted for the WebEngine incognito engine."""
        active = self.enabled
        return {
            "enabled": active,
            "readConfirmationsHook": active and self.block_read_receipts,
            "onlineUpdatesHook": active and self.hide_online_presence,
            "typingUpdatesHook": active and self.hide_typing_indicator,
            "saveDeletedMsgs": active and self.save_deleted_messages,
            "showDeviceTypes": active and self.show_device_types,
            "autoReceiptOnReplay": active and self.auto_receipt_on_reply,
            "safetyDelay": self.safety_delay_seconds if active else 0,
            "allowStatusDownload": active and self.allow_status_download,
            "showReadWarning": self.show_read_warning,
        }

    def active_feature_summary(self) -> list[str]:
        """Return concise labels describing currently enabled incognito protections."""
        if not self.enabled:
            return []
        features: list[str] = []
        if self.block_read_receipts:
            features.append(_("Read receipts blocked"))
        if self.hide_online_presence:
            features.append(_("Online presence hidden"))
        if self.hide_typing_indicator:
            features.append(_("Typing indicator hidden"))
        if self.save_deleted_messages:
            features.append(_("Deleted messages saved"))
        if self.show_device_types:
            features.append(_("Device types shown"))
        if self.allow_status_download:
            features.append(_("Status download enabled"))
        return features
