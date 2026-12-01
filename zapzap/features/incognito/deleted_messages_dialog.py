"""Native dialog for browsing recovered deleted messages."""

from __future__ import annotations

from datetime import datetime
from gettext import gettext as _
from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QMessageBox,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
)

from zapzap.core.config.settings.incognito import incognito_settings_events
from zapzap.features.alerts.alert_manager import AlertManager
from zapzap.features.incognito.deleted_messages_store import (
    DeletedMessageRecord,
    DeletedMessagesStore,
)
from zapzap.ui.primitives import Button, Label, LineEdit


class DeletedMessagesDialog(QDialog):
    """Display and manage messages recovered by WAIncognito interception."""

    _RECORD_ROLE = int(Qt.ItemDataRole.UserRole)

    def __init__(
        self,
        store: Optional[DeletedMessagesStore] = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._store = store if store is not None else DeletedMessagesStore()
        self._records: list[DeletedMessageRecord] = []

        self.setObjectName("DeletedMessagesDialog")
        self.setWindowTitle(_("Recovered Deleted Messages"))
        self.resize(680, 480)
        self._setup_ui()
        self._reload()

        incognito_settings_events.deleted_messages_changed.connect(self._reload)
        self.destroyed.connect(self._disconnect_events)

    def _disconnect_events(self, *_args) -> None:
        try:
            incognito_settings_events.deleted_messages_changed.disconnect(
                self._reload
            )
        except (TypeError, RuntimeError):
            pass

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        header_layout = QHBoxLayout()
        header_layout.setSpacing(8)
        self.title_label = Label(_("Recovered Deleted Messages"), "section_title", self)
        self.count_label = Label("", "description", self)
        header_layout.addWidget(self.title_label)
        header_layout.addStretch(1)
        header_layout.addWidget(self.count_label)
        layout.addLayout(header_layout)

        self.search_input = LineEdit(parent=self)
        self.search_input.setPlaceholderText(
            _("Filter by sender, chat, or message content...")
        )
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self._apply_filter)
        layout.addWidget(self.search_input)

        self.tree = QTreeWidget(self)
        self.tree.setObjectName("DeletedMessagesTree")
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.setColumnCount(4)
        self.tree.setHeaderLabels(
            [_("Sender"), _("Chat"), _("Type"), _("Time")]
        )
        header = self.tree.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.currentItemChanged.connect(self._on_current_item_changed)
        layout.addWidget(self.tree, 1)

        self.preview_label = Label(
            _("Select a message above to view its full recovered content."),
            "body",
            self,
        )
        self.preview_label.setWordWrap(True)
        self.preview_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        layout.addWidget(self.preview_label)

        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.clear_button = Button(_("Clear history"), Button.DANGER, self)
        self.clear_button.clicked.connect(self._confirm_clear)
        footer.addWidget(self.clear_button)
        footer.addStretch(1)
        self.close_button = Button(_("Close"), Button.DEFAULT, self)
        self.close_button.clicked.connect(self.accept)
        footer.addWidget(self.close_button)
        layout.addLayout(footer)

    @staticmethod
    def _format_timestamp(ts: int) -> str:
        if not ts:
            return "-"
        try:
            return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")
        except (OSError, OverflowError, ValueError):
            return str(ts)

    def _reload(self) -> None:
        self._records = self._store.list_records()
        total = len(self._records)
        self.count_label.setText(
            _("{count} saved").format(count=total)
        )
        self.clear_button.setEnabled(total > 0)
        self._apply_filter()

    def _apply_filter(self) -> None:
        query = self.search_input.text().strip().casefold()
        self.tree.clear()
        for record in self._records:
            haystack = " ".join(
                (
                    record.sender_name,
                    record.chat_jid,
                    record.message_type,
                    record.body,
                )
            ).casefold()
            if query and query not in haystack:
                continue
            item = QTreeWidgetItem(
                [
                    record.sender_name or _("Unknown"),
                    record.chat_jid or "-",
                    record.message_type or "chat",
                    self._format_timestamp(record.timestamp),
                ]
            )
            item.setData(0, self._RECORD_ROLE, record)
            self.tree.addTopLevelItem(item)

        if self.tree.topLevelItemCount() > 0:
            self.tree.setCurrentItem(self.tree.topLevelItem(0))
        else:
            self.preview_label.setText(
                _("No recovered deleted messages match the current filter.")
                if query
                else _("No deleted messages have been captured yet.")
            )

    def _on_current_item_changed(self, current: Optional[QTreeWidgetItem]) -> None:
        if current is None:
            return
        record = current.data(0, self._RECORD_ROLE)
        if not isinstance(record, DeletedMessageRecord):
            return
        body = record.body.strip() or _("(empty or media-only message)")
        self.preview_label.setText(body)

    def _confirm_clear(self) -> None:
        confirmed = AlertManager.action_dialog(
            self,
            _("Clear recovered messages?"),
            _("All locally saved deleted messages will be permanently removed."),
            "",
            actions=(
                (
                    "clear",
                    _("Clear history"),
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
            self._store.clear()
