"""Controller for the Incognito settings page."""

from __future__ import annotations

from gettext import gettext as _
from typing import Optional

from PyQt6.QtWidgets import QMessageBox

from zapzap.core.config.settings.incognito import incognito_settings_events
from zapzap.features.alerts.alert_manager import AlertManager
from zapzap.features.incognito.deleted_messages_dialog import DeletedMessagesDialog
from zapzap.features.settings.pages.incognito.model import IncognitoSettingsModel
from zapzap.features.settings.pages.incognito.view import IncognitoSettingsView
from zapzap.ui.primitives import Button


class IncognitoSettingsController(IncognitoSettingsView):
    """Coordinate Incognito settings UI, persistence, and deleted-message dialog."""

    def __init__(
        self,
        parent=None,
        model: Optional[IncognitoSettingsModel] = None,
    ) -> None:
        super().__init__(parent)
        self.model = model if model is not None else IncognitoSettingsModel()
        self._loading = False
        self._interception_working = False
        self._load_settings()
        self._connect_signals()

    def _connect_signals(self) -> None:
        self.enabledCheckBox.toggled.connect(
            lambda checked: self._update_bool("enabled", checked)
        )
        self.blockReadReceiptsCheckBox.toggled.connect(
            lambda checked: self._update_bool("block_read_receipts", checked)
        )
        self.autoReceiptOnReplyCheckBox.toggled.connect(
            lambda checked: self._update_bool("auto_receipt_on_reply", checked)
        )
        self.showReadWarningCheckBox.toggled.connect(
            lambda checked: self._update_bool("show_read_warning", checked)
        )
        self.safetyDelayComboBox.currentIndexChanged.connect(
            self._on_safety_delay_changed
        )
        self.hideOnlineCheckBox.toggled.connect(
            lambda checked: self._update_bool("hide_online_presence", checked)
        )
        self.hideTypingCheckBox.toggled.connect(
            lambda checked: self._update_bool("hide_typing_indicator", checked)
        )
        self.saveDeletedCheckBox.toggled.connect(
            lambda checked: self._update_bool("save_deleted_messages", checked)
        )
        self.showDeviceTypesCheckBox.toggled.connect(
            lambda checked: self._update_bool("show_device_types", checked)
        )
        self.allowStatusDownloadCheckBox.toggled.connect(
            lambda checked: self._update_bool("allow_status_download", checked)
        )

        self.btn_view_deleted.clicked.connect(self._open_deleted_history)
        self.btn_clear_deleted.clicked.connect(self._clear_deleted_history)

        incognito_settings_events.options_changed.connect(self._load_settings)
        incognito_settings_events.status_changed.connect(self._on_status_changed)
        incognito_settings_events.deleted_messages_changed.connect(
            self._update_deleted_history_summary
        )
        self.destroyed.connect(self._disconnect_events)

    def _disconnect_events(self, *_args) -> None:
        for signal, slot in (
            (incognito_settings_events.options_changed, self._load_settings),
            (incognito_settings_events.status_changed, self._on_status_changed),
            (
                incognito_settings_events.deleted_messages_changed,
                self._update_deleted_history_summary,
            ),
        ):
            try:
                signal.disconnect(slot)
            except (TypeError, RuntimeError):
                pass

    def _load_settings(self) -> None:
        self._loading = True
        try:
            self.enabledCheckBox.setChecked(self.model.enabled)
            self.blockReadReceiptsCheckBox.setChecked(
                self.model.block_read_receipts
            )
            self.autoReceiptOnReplyCheckBox.setChecked(
                self.model.auto_receipt_on_reply
            )
            self.showReadWarningCheckBox.setChecked(self.model.show_read_warning)

            delay_idx = self.safetyDelayComboBox.findData(
                self.model.safety_delay_seconds
            )
            self.safetyDelayComboBox.setCurrentIndex(
                delay_idx if delay_idx >= 0 else 0
            )

            self.hideOnlineCheckBox.setChecked(self.model.hide_online_presence)
            self.hideTypingCheckBox.setChecked(self.model.hide_typing_indicator)
            self.saveDeletedCheckBox.setChecked(self.model.save_deleted_messages)
            self.showDeviceTypesCheckBox.setChecked(self.model.show_device_types)
            self.allowStatusDownloadCheckBox.setChecked(
                self.model.allow_status_download
            )

            self._update_dependent_controls()
            self._update_status_text()
            self._update_deleted_history_summary()
        finally:
            self._loading = False

    def _update_bool(self, attr: str, value: bool) -> None:
        if self._loading:
            return
        setattr(self.model, attr, bool(value))
        self._update_dependent_controls()
        self._update_status_text()

    def _on_safety_delay_changed(self, _index: int) -> None:
        if self._loading:
            return
        seconds = self.safetyDelayComboBox.currentData()
        self.model.safety_delay_seconds = int(seconds or 0)

    def _update_dependent_controls(self) -> None:
        master_enabled = self.model.enabled
        for row in (
            self.block_read_receipts_row,
            self.auto_receipt_on_reply_row,
            self.show_read_warning_row,
            self.safety_delay_row,
            self.hide_online_row,
            self.hide_typing_row,
            self.save_deleted_row,
            self.show_device_types_row,
            self.allow_status_download_row,
        ):
            row.setEnabled(master_enabled)

        if master_enabled:
            receipts_blocked = self.model.block_read_receipts
            self.auto_receipt_on_reply_row.setEnabled(receipts_blocked)
            self.show_read_warning_row.setEnabled(receipts_blocked)
            self.safety_delay_row.setEnabled(receipts_blocked)

    def _on_status_changed(self, working: bool) -> None:
        self._interception_working = bool(working)
        self._update_status_text()

    def _update_status_text(self) -> None:
        if not self.model.enabled:
            self.status_label.setText(
                _("Incognito mode is disabled. WhatsApp Web runs unmodified.")
            )
        elif self._interception_working:
            self.status_label.setText(
                _("Status: Active — WebSocket frame interception is running.")
            )
        else:
            self.status_label.setText(
                _(
                    "Status: Armed — protection activates automatically when a "
                    "WhatsApp Web session connects."
                )
            )

    def _update_deleted_history_summary(self) -> None:
        count = self.model.deleted_message_count()
        if self.deleted_history_row.description_label is not None:
            self.deleted_history_row.description_label.setText(
                _("{count} saved messages").format(count=count)
            )
        self.btn_clear_deleted.setEnabled(count > 0)

    def _open_deleted_history(self) -> None:
        dialog = DeletedMessagesDialog(self.model.deleted_store, self)
        dialog.exec()

    def _clear_deleted_history(self) -> None:
        confirmed = AlertManager.action_dialog(
            self,
            _("Clear recovered messages?"),
            _("All locally saved deleted messages will be permanently removed."),
            "",
            actions=(
                (
                    "clear",
                    _("Clear"),
                    QMessageBox.ButtonRole.DestructiveRole,
                    Button.DANGER,
                ),
                (
                    "cancel",
                    _("Cancel"),
                    QMessageBox.ButtonRole.RejectRole,
                ),
            ),
            default_action="cancel",
            icon=QMessageBox.Icon.Warning,
        )
        if confirmed == "clear":
            self.model.clear_deleted_messages()
