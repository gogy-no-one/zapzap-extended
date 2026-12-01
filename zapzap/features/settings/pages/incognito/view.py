"""View for the Incognito settings page."""

from gettext import gettext as _

from PyQt6.QtWidgets import QHBoxLayout, QWidget

from zapzap.ui.components import (
    SettingsActionRow,
    SettingsCard,
    SettingsPage,
    SettingsSection,
    SettingsSelectRow,
    SettingsSwitchRow,
)
from zapzap.ui.primitives import Button, Label


class IncognitoSettingsView(SettingsPage):
    """Settings page configuring native WAIncognito privacy features."""

    SAFETY_DELAY_OPTIONS = (
        (0, _("Disabled (0s)")),
        (5, _("5 seconds")),
        (10, _("10 seconds")),
        (15, _("15 seconds")),
        (30, _("30 seconds")),
    )

    def __init__(self, parent=None) -> None:
        super().__init__(
            _("Incognito"),
            _(
                "Control WhatsApp Web read receipts, online presence, typing "
                "indicators, deleted-message recovery, and status downloads."
            ),
            parent=parent,
        )
        self.setObjectName("IncognitoSettingsPage")
        self._setup_ui()
        self._apply_accessibility()

    def _setup_ui(self) -> None:
        self._setup_general_section()
        self._setup_read_receipts_section()
        self._setup_presence_section()
        self._setup_messages_section()
        self._setup_deleted_history_section()

    def _setup_general_section(self) -> None:
        section = SettingsSection(
            _("Incognito Mode"),
            _(
                "Master switch for WAIncognito protocol interception across all "
                "loaded WhatsApp Web accounts."
            ),
        )
        card = SettingsCard()
        self.enabled_row = SettingsSwitchRow(
            _("Enable Incognito Mode"),
            _(
                "Intercept WhatsApp Web frames to enforce privacy protections "
                "and message recovery."
            ),
        )
        self.status_label = Label("", "row_description")
        self.status_label.setObjectName("IncognitoRuntimeStatus")
        self.status_label.setWordWrap(True)

        card.add_row(self.enabled_row)
        card.add_subrow(self.status_label)
        self.enabledCheckBox = self.enabled_row.checkbox

        section.add_card(card)
        self.add_section(section)

    def _setup_read_receipts_section(self) -> None:
        section = SettingsSection(
            _("Read Receipts"),
            _("Choose how blue ticks and read confirmations behave."),
        )
        card = SettingsCard()

        self.block_read_receipts_row = SettingsSwitchRow(
            _("Block read receipts"),
            _(
                "Prevent sending blue double-ticks when reading messages. You "
                "can still send receipts manually per chat."
            ),
        )
        self.auto_receipt_on_reply_row = SettingsSwitchRow(
            _("Auto-send read receipt on reply"),
            _("Automatically mark messages as read when you reply in a chat."),
        )
        self.show_read_warning_row = SettingsSwitchRow(
            _("Show read-blocked warning in chat"),
            _("Confirm before sending a manual 'Mark as read' confirmation."),
        )
        self.safety_delay_row = SettingsSelectRow(
            _("Safety delay"),
            _(
                "Wait before automatically sending read receipts when opening "
                "an unread chat."
            ),
        )
        for seconds, label in self.SAFETY_DELAY_OPTIONS:
            self.safety_delay_row.combo.addItem(label, seconds)

        card.add_row(self.block_read_receipts_row)
        card.add_row(self.auto_receipt_on_reply_row)
        card.add_row(self.show_read_warning_row)
        card.add_row(self.safety_delay_row)

        self.blockReadReceiptsCheckBox = self.block_read_receipts_row.checkbox
        self.autoReceiptOnReplyCheckBox = self.auto_receipt_on_reply_row.checkbox
        self.showReadWarningCheckBox = self.show_read_warning_row.checkbox
        self.safetyDelayComboBox = self.safety_delay_row.combo

        section.add_card(card)
        self.add_section(section)

    def _setup_presence_section(self) -> None:
        section = SettingsSection(
            _("Presence & Typing"),
            _("Hide live activity indicators sent to other contacts."),
        )
        card = SettingsCard()

        self.hide_online_row = SettingsSwitchRow(
            _("Hide online / Last Seen status"),
            _(
                "Block outgoing 'available' presence updates. Your contacts "
                "will not see when you come online."
            ),
        )
        self.hide_typing_row = SettingsSwitchRow(
            _("Hide typing and recording indicators"),
            _("Prevent WhatsApp Web from broadcasting 'typing…' updates."),
        )

        card.add_row(self.hide_online_row)
        card.add_row(self.hide_typing_row)

        self.hideOnlineCheckBox = self.hide_online_row.checkbox
        self.hideTypingCheckBox = self.hide_typing_row.checkbox

        section.add_card(card)
        self.add_section(section)

    def _setup_messages_section(self) -> None:
        section = SettingsSection(
            _("Messages & Statuses"),
            _("Recover revoked messages, detect sender devices, and save statuses."),
        )
        card = SettingsCard()

        self.save_deleted_row = SettingsSwitchRow(
            _("Restore deleted messages"),
            _(
                "Retain messages when senders delete them for everyone and "
                "highlight them in chat."
            ),
        )
        self.show_device_types_row = SettingsSwitchRow(
            _("Show sender device type"),
            _(
                "Display a phone or computer icon next to incoming messages "
                "indicating the sender's device."
            ),
        )
        self.allow_status_download_row = SettingsSwitchRow(
            _("Allow downloading statuses"),
            _("Show a download button while viewing photo and video statuses."),
        )

        card.add_row(self.save_deleted_row)
        card.add_row(self.show_device_types_row)
        card.add_row(self.allow_status_download_row)

        self.saveDeletedCheckBox = self.save_deleted_row.checkbox
        self.showDeviceTypesCheckBox = self.show_device_types_row.checkbox
        self.allowStatusDownloadCheckBox = self.allow_status_download_row.checkbox

        section.add_card(card)
        self.add_section(section)

    def _setup_deleted_history_section(self) -> None:
        section = SettingsSection(
            _("Recovered Deleted Messages"),
            _("Browse or clear messages captured before deletion."),
        )
        card = SettingsCard()

        self.deleted_history_row = SettingsActionRow(
            _("Saved deleted messages"),
            _("0 saved messages"),
            _("View history"),
        )
        self.btn_view_deleted = self.deleted_history_row.button

        actions_widget = QWidget()
        actions_layout = QHBoxLayout(actions_widget)
        actions_layout.setContentsMargins(0, 0, 0, 8)
        actions_layout.addStretch(1)
        self.btn_clear_deleted = Button(_("Clear"), Button.DANGER)
        actions_layout.addWidget(self.btn_clear_deleted)

        card.add_row(self.deleted_history_row)
        card.add_subrow(actions_widget)

        section.add_card(card)
        self.add_section(section)

    def _apply_accessibility(self) -> None:
        controls = (
            (self.enabledCheckBox, self.enabled_row),
            (self.blockReadReceiptsCheckBox, self.block_read_receipts_row),
            (self.autoReceiptOnReplyCheckBox, self.auto_receipt_on_reply_row),
            (self.showReadWarningCheckBox, self.show_read_warning_row),
            (self.safetyDelayComboBox, self.safety_delay_row),
            (self.hideOnlineCheckBox, self.hide_online_row),
            (self.hideTypingCheckBox, self.hide_typing_row),
            (self.saveDeletedCheckBox, self.save_deleted_row),
            (self.showDeviceTypesCheckBox, self.show_device_types_row),
            (self.allowStatusDownloadCheckBox, self.allow_status_download_row),
        )
        for control, row in controls:
            control.setAccessibleName(row.title_label.text())
            if row.description_label is not None:
                control.setAccessibleDescription(row.description_label.text())
            row.title_label.setBuddy(control)
