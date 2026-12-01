"""Model for the Incognito settings page."""

from __future__ import annotations

from typing import Optional

from zapzap.core.config.settings.incognito import IncognitoSettings
from zapzap.features.incognito.deleted_messages_store import DeletedMessagesStore


class IncognitoSettingsModel:
    """Delegate incognito preferences and deleted-message history access."""

    def __init__(
        self,
        settings: Optional[IncognitoSettings] = None,
        deleted_store: Optional[DeletedMessagesStore] = None,
    ) -> None:
        self._settings = settings if settings is not None else IncognitoSettings()
        self._deleted_store = (
            deleted_store if deleted_store is not None else DeletedMessagesStore()
        )

    @property
    def settings(self) -> IncognitoSettings:
        return self._settings

    @property
    def deleted_store(self) -> DeletedMessagesStore:
        return self._deleted_store

    @property
    def enabled(self) -> bool:
        return self._settings.enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._settings.enabled = value

    @property
    def block_read_receipts(self) -> bool:
        return self._settings.block_read_receipts

    @block_read_receipts.setter
    def block_read_receipts(self, value: bool) -> None:
        self._settings.block_read_receipts = value

    @property
    def auto_receipt_on_reply(self) -> bool:
        return self._settings.auto_receipt_on_reply

    @auto_receipt_on_reply.setter
    def auto_receipt_on_reply(self, value: bool) -> None:
        self._settings.auto_receipt_on_reply = value

    @property
    def show_read_warning(self) -> bool:
        return self._settings.show_read_warning

    @show_read_warning.setter
    def show_read_warning(self, value: bool) -> None:
        self._settings.show_read_warning = value

    @property
    def safety_delay_seconds(self) -> int:
        return self._settings.safety_delay_seconds

    @safety_delay_seconds.setter
    def safety_delay_seconds(self, value: int) -> None:
        self._settings.safety_delay_seconds = value

    @property
    def hide_online_presence(self) -> bool:
        return self._settings.hide_online_presence

    @hide_online_presence.setter
    def hide_online_presence(self, value: bool) -> None:
        self._settings.hide_online_presence = value

    @property
    def hide_typing_indicator(self) -> bool:
        return self._settings.hide_typing_indicator

    @hide_typing_indicator.setter
    def hide_typing_indicator(self, value: bool) -> None:
        self._settings.hide_typing_indicator = value

    @property
    def save_deleted_messages(self) -> bool:
        return self._settings.save_deleted_messages

    @save_deleted_messages.setter
    def save_deleted_messages(self, value: bool) -> None:
        self._settings.save_deleted_messages = value

    @property
    def show_device_types(self) -> bool:
        return self._settings.show_device_types

    @show_device_types.setter
    def show_device_types(self, value: bool) -> None:
        self._settings.show_device_types = value

    @property
    def allow_status_download(self) -> bool:
        return self._settings.allow_status_download

    @allow_status_download.setter
    def allow_status_download(self, value: bool) -> None:
        self._settings.allow_status_download = value

    def deleted_message_count(self) -> int:
        return self._deleted_store.count()

    def clear_deleted_messages(self) -> None:
        self._deleted_store.clear()
