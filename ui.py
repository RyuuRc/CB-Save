import time
from typing import Callable

from PyQt5.QtCore import QEvent, QTimer, Qt
from PyQt5.QtGui import QColor, QCursor, QFont, QGuiApplication, QPixmap
from PyQt5.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from db import ClipboardDB
from paths import find_logo

TAG_FILTERS = ["All", "Pinned", "URL", "SQL", "Cmd", "Color", "JSON", "Secret"]

TAG_COLORS = {
    "URL": "#5c7cfa",
    "SQL": "#4dabf7",
    "Cmd": "#69db7c",
    "Color": "#f783ac",
    "JSON": "#ffd43b",
    "Secret": "#ff6b6b",
    "Text": "#ced4da",
}


class ClipboardPopup(QWidget):
    def __init__(
        self,
        db: ClipboardDB,
        on_copy: Callable[[str, str], None],
        on_quit: Callable[[], None],
    ) -> None:
        super().__init__()
        self._drag_pos = None
        self.db = db
        self.on_copy = on_copy
        self.on_quit = on_quit
        self.active_filter = "All"
        self.filter_buttons: dict[str, QPushButton] = {}

        # Debounce search queries so fast typing doesn't hammer SQLite
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(80)
        self._search_timer.timeout.connect(self.refresh_list)

        self.setWindowTitle("CB-Save")
        self.setWindowFlags(
        Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        )
        self.setFixedSize(640, 520)
        self._build_ui()
        self._apply_theme()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(10)

        # Header
        header = QHBoxLayout()
        header.setSpacing(10)
        logo_path = find_logo()
        if logo_path:
            logo_label = QLabel()
            pixmap = QPixmap(str(logo_path)).scaled(
                32, 32, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            logo_label.setPixmap(pixmap)
            logo_label.setFixedSize(32, 32)
            header.addWidget(logo_label)

        title = QLabel("CB-Save")
        title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        hint = QLabel("Enter: Paste  •  Del: Delete  •  Ctrl+P: Pin  •  Esc: Hide")
        hint.setStyleSheet("color: #7e8594; font-size: 11px;")

        header.addWidget(title)
        header.addStretch()
        header.addWidget(hint)
        root.addLayout(header)

        # Search (debounced)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search clipboard history... (Ctrl+1..8 filters)")
        self.search_input.textChanged.connect(self._search_timer.start)
        root.addWidget(self.search_input)

        # Filter pills
        filter_row = QHBoxLayout()
        filter_row.setSpacing(6)
        for tag in TAG_FILTERS:
            btn = QPushButton(tag)
            btn.setCheckable(True)
            btn.setChecked(tag == "All")
            btn.clicked.connect(lambda checked, t=tag: self.set_filter(t))
            self.filter_buttons[tag] = btn
            filter_row.addWidget(btn)
        filter_row.addStretch()
        root.addLayout(filter_row)

        # Clip list
        self.list_widget = QListWidget()
        self.list_widget.currentItemChanged.connect(self._update_preview)
        self.list_widget.itemDoubleClicked.connect(lambda _: self._select_current())
        root.addWidget(self.list_widget, stretch=1)

        # Preview pane
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setFixedHeight(78)
        self.preview.setPlaceholderText("Select a clip to preview...")
        root.addWidget(self.preview)

        # Action bar
        actions = QHBoxLayout()
        pin_btn = QPushButton("Pin / Unpin")
        pin_btn.clicked.connect(self._toggle_pin_selected)

        del_btn = QPushButton("Delete")
        del_btn.clicked.connect(lambda: self._delete_selected(force_pinned=False))

        clear_btn = QPushButton("Clear Unpinned")
        clear_btn.clicked.connect(self._clear_unpinned)

        copy_btn = QPushButton("Paste Selected")
        copy_btn.setObjectName("primaryBtn")
        copy_btn.clicked.connect(self._select_current)

        quit_btn = QPushButton("Quit")
        quit_btn.clicked.connect(self.on_quit)

        
        actions.addWidget(pin_btn)
        actions.addWidget(del_btn)
        actions.addWidget(clear_btn)
        actions.addWidget(quit_btn)
        actions.addStretch()
        actions.addWidget(copy_btn)
        root.addLayout(actions)

    def _apply_theme(self) -> None:
        self.setStyleSheet(
            """
            QWidget {
                background-color: #161822;
                color: #e6e8f0;
                font-family: 'Segoe UI', sans-serif;
                font-size: 13px;
            }
            QLineEdit, QPlainTextEdit, QListWidget {
                background-color: #1e2130;
                border: 1px solid #2e3348;
                border-radius: 6px;
                padding: 6px 8px;
            }
            QLineEdit:focus {
                border-color: #5c7cfa;
            }
            QListWidget::item {
                padding: 6px 8px;
                border-radius: 4px;
            }
            QListWidget::item:selected {
                background-color: #2c3556;
            }
            QPushButton {
                background-color: #25293a;
                border: 1px solid #323850;
                border-radius: 6px;
                padding: 4px 10px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #30364d;
            }
            QPushButton:checked, QPushButton#primaryBtn {
                background-color: #5c7cfa;
                border-color: #5c7cfa;
                color: #ffffff;
            }
            """
        )

    def set_filter(self, tag: str) -> None:
        self.active_filter = tag
        for t, btn in self.filter_buttons.items():
            btn.setChecked(t == tag)
        self.refresh_list()

    def refresh_list(self) -> None:
        current_row = self.list_widget.currentRow()
        # Temporarily block signals so repopulating doesn't trigger 200 lazy DB reads
        self.list_widget.blockSignals(True)
        self.list_widget.clear()
        now = time.time()
        rows = self.db.get_clips(
            search=self.search_input.text().strip(),
            tag_filter=self.active_filter,
        )

        for row in rows:
            tag = row["tag"]
            pin_prefix = "★ " if row["pinned"] else ""
            if tag == "Secret":
                remaining = max(0, int((row["expires_at"] or now) - now))
                mins = max(1, (remaining + 59) // 60)
                preview_text = f"••••••••••••  (expires in {mins}m)"
            else:
                single_line = " ".join(row["snippet"].splitlines()).strip()
                preview_text = single_line[:95] + ("…" if len(single_line) > 95 else "")

            item = QListWidgetItem(f"{pin_prefix}[{tag}]  {preview_text}")
            item.setForeground(QColor(TAG_COLORS.get(tag, "#ced4da")))
            # Store only metadata — full content is fetched lazily from SQLite
            item.setData(Qt.UserRole, (row["id"], tag, bool(row["pinned"])))
            if tag != "Secret":
                item.setToolTip(row["snippet"])
            self.list_widget.addItem(item)

        self.list_widget.blockSignals(False)

        if self.list_widget.count() > 0:
            target = max(0, min(current_row, self.list_widget.count() - 1))
            self.list_widget.setCurrentRow(target)
            self._update_preview(self.list_widget.currentItem())
        else:
            self.preview.clear()

    def _update_preview(self, current: QListWidgetItem | None) -> None:
        if not current:
            self.preview.clear()
            return
        clip_id, tag, _ = current.data(Qt.UserRole)
        if tag == "Secret":
            self.preview.setPlainText("[Hidden secret — press Enter to paste]")
            return
        result = self.db.get_content(clip_id)
        if result:
            self.preview.setPlainText(result[0][:3000])
        else:
            self.preview.clear()

    def _select_current(self) -> None:
        item = self.list_widget.currentItem()
        if not item:
            return
        clip_id, _, _ = item.data(Qt.UserRole)
        result = self.db.get_content(clip_id)
        if not result:
            self.refresh_list()
            return
        content, tag = result
        self.hide()
        self.on_copy(content, tag)

    def _toggle_pin_selected(self) -> None:
        item = self.list_widget.currentItem()
        if not item:
            return
        clip_id, _, _ = item.data(Qt.UserRole)
        self.db.toggle_pin(clip_id)
        self.refresh_list()

    def _delete_selected(self, force_pinned: bool = False) -> None:
        item = self.list_widget.currentItem()
        if not item:
            return
        row = self.list_widget.currentRow()
        clip_id, _, _ = item.data(Qt.UserRole)
        deleted = self.db.delete_clip(clip_id, force_pinned=force_pinned)
        if not deleted:
            return
        self.refresh_list()
        if self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(min(row, self.list_widget.count() - 1))

    def _clear_unpinned(self) -> None:
        self.db.clear_unpinned()
        self.refresh_list()

    def show_and_focus(self) -> None:
        self.refresh_list()
        cursor_pos = QCursor.pos()
        screen = QGuiApplication.screenAt(cursor_pos) or QGuiApplication.primaryScreen()
        geo = screen.availableGeometry()
        x = geo.x() + (geo.width() - self.width()) // 2
        y = geo.y() + (geo.height() - self.height()) // 3
        self.move(x, y)

        self.show()
        self.raise_()
        self.activateWindow()
        self.search_input.setFocus(Qt.ActiveWindowFocusReason)
        self.search_input.selectAll()

    def changeEvent(self, event) -> None:
        if event.type() == QEvent.ActivationChange and not self.isActiveWindow():
            self.hide()
        super().changeEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event) -> None:
        if self._drag_pos is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPos() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event) -> None:
        self._drag_pos = None
        event.accept()

    def keyPressEvent(self, event) -> None:
        key = event.key()
        mods = event.modifiers()

        if key == Qt.Key_Escape:
            if self.search_input.text():
                self.search_input.clear()
            else:
                self.hide()
        elif key in (Qt.Key_Return, Qt.Key_Enter):
            self._select_current()
        elif key == Qt.Key_P and (mods & Qt.ControlModifier):
            self._toggle_pin_selected()
        elif Qt.Key_1 <= key <= Qt.Key_8 and (mods & Qt.ControlModifier):
            idx = key - Qt.Key_1
            if idx < len(TAG_FILTERS):
                self.set_filter(TAG_FILTERS[idx])
        elif key == Qt.Key_Delete and (mods & Qt.ControlModifier) and (mods & Qt.ShiftModifier):
            self._clear_unpinned()
        elif key == Qt.Key_Delete and (
            not self.search_input.hasFocus()
            or not self.search_input.text()
            or (mods & Qt.ShiftModifier)
        ):
            self._delete_selected(force_pinned=bool(mods & Qt.ShiftModifier))
        elif key == Qt.Key_Down and self.search_input.hasFocus():
            row = self.list_widget.currentRow()
            if row < self.list_widget.count() - 1:
                self.list_widget.setCurrentRow(row + 1)
        elif key == Qt.Key_Up and self.search_input.hasFocus():
            row = self.list_widget.currentRow()
            if row > 0:
                self.list_widget.setCurrentRow(row - 1)
        else:
            super().keyPressEvent(event)