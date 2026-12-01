"""Compact native quick-control popup for WAIncognito in the browser sidebar."""

from __future__ import annotations

from gettext import gettext as _
from typing import Optional

from PyQt6.QtCore import QPoint, QRect, Qt, pyqtSignal
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QWidget

from zapzap.core.config.settings.incognito import (
    IncognitoSettings,
    incognito_settings_events,
)
from zapzap.features.incognito.deleted_messages_store import DeletedMessagesStore
from zapzap.ui.components.settings_badge import SettingsBadge
from zapzap.ui.components.settings_divider import SettingsDivider
from zapzap.ui.primitives import Button, Label, ToggleSwitch


class _QuickToggleRow(QWidget):
    """Compact label + ToggleSwitch row inside the Incognito quick panel."""

    toggled = pyqtSignal(bool)

    def __init__(self, title: str, parent=None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 4, 2, 4)
        layout.setSpacing(10)

        self.label = Label(title, "row_title", self)
        self.switch = ToggleSwitch(False, self)
        self.switch.setAccessibleName(title)
        self.switch.toggled.connect(self.toggled.emit)

        layout.addWidget(self.label, 1)
        layout.addWidget(self.switch, 0, Qt.AlignmentFlag.AlignRight)

    def set_checked(self, checked: bool) -> None:
        self.switch.blockSignals(True)
        self.switch.setChecked(bool(checked))
        self.switch.blockSignals(False)


class IncognitoQuickPanel(QFrame):
    """Sidebar popover providing instant WAIncognito toggles and status."""

    visibility_changed = pyqtSignal(bool)
    open_settings_requested = pyqtSignal()
    open_deleted_messages_requested = pyqtSignal()

    WIDTH = 310

    def __init__(
        self,
        parent=None,
        settings: Optional[IncognitoSettings] = None,
        deleted_store: Optional[DeletedMessagesStore] = None,
    ) -> None:
        super().__init__(parent, Qt.WindowType.Popup)
        self.setObjectName("IncognitoQuickPanel")
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        self.setFixedWidth(self.WIDTH)
        self._settings = settings if settings is not None else IncognitoSettings()
        self._deleted_store = (
            deleted_store if deleted_store is not None else DeletedMessagesStore()
        )
        self._interception_working = False
        self._loading = False

        self._setup_ui()
        self._apply_style()
        self.sync_from_settings()

        incognito_settings_events.options_changed.connect(self.sync_from_settings)
        incognito_settings_events.status_changed.connect(self._on_status_changed)
        incognito_settings_events.deleted_messages_changed.connect(
            self._update_deleted_count
        )
        self.destroyed.connect(self._disconnect_events)
        self.hide()

    def _disconnect_events(self, *_args) -> None:
        for signal, slot in (
            (incognito_settings_events.options_changed, self.sync_from_settings),
            (incognito_settings_events.status_changed, self._on_status_changed),
            (
                incognito_settings_events.deleted_messages_changed,
                self._update_deleted_count,
            ),
        ):
            try:
                signal.disconnect(slot)
            except (TypeError, RuntimeError):
                pass

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(6)

        header = QHBoxLayout()
        header.setSpacing(8)
        self.title_label = Label(_("Incognito"), "section_title", self)
        self.status_badge = SettingsBadge(_("Standby"), "accent", self)
        header.addWidget(self.title_label)
        header.addStretch(1)
        header.addWidget(self.status_badge)
        layout.addLayout(header)

        layout.addWidget(SettingsDivider(self))

        self.row_enabled = _QuickToggleRow(_("Enable Incognito Mode"), self)
        self.row_read_receipts = _QuickToggleRow(_("Block read receipts"), self)
        self.row_hide_online = _QuickToggleRow(_("Hide online / Last Seen"), self)
        self.row_hide_typing = _QuickToggleRow(_("Hide typing indicator"), self)
        self.row_save_deleted = _QuickToggleRow(_("Restore deleted messages"), self)

        for row in (
            self.row_enabled,
            self.row_read_receipts,
            self.row_hide_online,
            self.row_hide_typing,
            self.row_save_deleted,
        ):
            layout.addWidget(row)

        self.row_enabled.toggled.connect(
            lambda checked: self._set_option("enabled", checked)
        )
        self.row_read_receipts.toggled.connect(
            lambda checked: self._set_option("block_read_receipts", checked)
        )
        self.row_hide_online.toggled.connect(
            lambda checked: self._set_option("hide_online_presence", checked)
        )
        self.row_hide_typing.toggled.connect(
            lambda checked: self._set_option("hide_typing_indicator", checked)
        )
        self.row_save_deleted.toggled.connect(
            lambda checked: self._set_option("save_deleted_messages", checked)
        )

        layout.addWidget(SettingsDivider(self))

        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.btn_deleted = Button(_("Deleted (0)"), Button.DEFAULT, self)
        self.btn_deleted.clicked.connect(self._on_open_deleted)
        self.btn_settings = Button(_("Settings"), Button.PRIMARY, self)
        self.btn_settings.clicked.connect(self._on_open_settings)
        footer.addWidget(self.btn_deleted, 1)
        footer.addWidget(self.btn_settings, 0)
        layout.addLayout(footer)

    def _apply_style(self) -> None:
        self.setStyleSheet(
            """
            QFrame#IncognitoQuickPanel {
                background: palette(base);
                border: 1px solid palette(mid);
                border-radius: 10px;
            }
            """
        )

    def _set_option(self, attr: str, value: bool) -> None:
        if self._loading:
            return
        setattr(self._settings, attr, bool(value))
        self._update_dependent_rows()
        self._update_status_badge()

    def _update_dependent_rows(self) -> None:
        enabled = self._settings.enabled
        for row in (
            self.row_read_receipts,
            self.row_hide_online,
            self.row_hide_typing,
            self.row_save_deleted,
        ):
            row.setEnabled(enabled)

    def _on_status_changed(self, working: bool) -> None:
        self._interception_working = bool(working)
        self._update_status_badge()

    def _update_status_badge(self) -> None:
        if not self._settings.enabled:
            self.status_badge.setText(_("Disabled"))
            self.status_badge.set_kind("warning")
        elif self._interception_working:
            self.status_badge.setText(_("Active"))
            self.status_badge.set_kind("success")
        else:
            self.status_badge.setText(_("Standby"))
            self.status_badge.set_kind("accent")

    def _update_deleted_count(self) -> None:
        count = self._deleted_store.count()
        self.btn_deleted.setText(
            _("Deleted ({count})").format(count=count)
        )

    def sync_from_settings(self) -> None:
        self._loading = True
        try:
            self.row_enabled.set_checked(self._settings.enabled)
            self.row_read_receipts.set_checked(self._settings.block_read_receipts)
            self.row_hide_online.set_checked(self._settings.hide_online_presence)
            self.row_hide_typing.set_checked(self._settings.hide_typing_indicator)
            self.row_save_deleted.set_checked(self._settings.save_deleted_messages)
            self._update_dependent_rows()
            self._update_status_badge()
            self._update_deleted_count()
        finally:
            self._loading = False

    def _on_open_deleted(self) -> None:
        self.hide()
        self.open_deleted_messages_requested.emit()

    def _on_open_settings(self) -> None:
        self.hide()
        self.open_settings_requested.emit()

    def popup_for(self, anchor_widget: QWidget) -> None:
        """Position and show the popover next to the sidebar button."""
        self.sync_from_settings()
        self.adjustSize()

        anchor_top_right = anchor_widget.mapToGlobal(
            QPoint(anchor_widget.width() + 6, 0)
        )
        target_x = anchor_top_right.x()
        target_y = anchor_top_right.y() - (self.height() // 2) + (
            anchor_widget.height() // 2
        )

        screen = QGuiApplication.screenAt(anchor_top_right) or QGuiApplication.primaryScreen()
        if screen is not None:
            avail: QRect = screen.availableGeometry()
            target_x = max(
                avail.left() + 4,
                min(target_x, avail.right() - self.width() - 4),
            )
            target_y = max(
                avail.top() + 4,
                min(target_y, avail.bottom() - self.height() - 4),
            )

        self.move(target_x, target_y)
        self.show()
        self.raise_()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.visibility_changed.emit(True)

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self.visibility_changed.emit(False)
