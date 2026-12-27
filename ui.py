from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from pathlib import Path
from PyQt5.QtGui import QColor, QFont, QPixmap
LOGO_PATH = Path(__file__).parent / "assets" / "logo.png"

from db import ClipboardDB

TAG_FILTERS = [
    ("All", "all"),
    ("Pinned", "pinned"),
    ("URL", "url"),
    ("SQL", "sql"),
    ("Cmd", "command"),
    ("Color", "color"),
    ("JSON", "json"),
    ("Secret", "sensitive"),
]


class ClipboardPopup(QWidget):
    clip_selected = pyqtSignal(str)

    def __init__(self, db: ClipboardDB):
        super().__init__()
        self.db = db
        self.active_filter = "all"
        self.filter_buttons: dict[str, QPushButton] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        self.setWindowTitle("CB-Save")
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool)
        self.resize(620, 440)
        self.setStyleSheet(
            """
            QWidget {
                background-color: #16181d;
                color: #e6e8ec;
                font-family: "Segoe UI", sans-serif;
                font-size: 13px;
            }
            QLineEdit {
                background-color: #1f232b;
                border: 1px solid #303642;
                border-radius: 6px;
                padding: 8px 10px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border: 1px solid #5c7cfa;
            }
            QPushButton.chip {
                background-color: #1f232b;
                border: 1px solid #303642;
                border-radius: 12px;
                padding: 4px 10px;
                font-size: 12px;
                color: #b5bac4;
            }
            QPushButton.chip:checked {
                background-color: #5c7cfa;
                border-color: #5c7cfa;
                color: #ffffff;
                font-weight: 600;
            }
            QPushButton.action {
                background-color: #1f232b;
                border: 1px solid #303642;
                border-radius: 6px;
                padding: 5px 10px;
                font-size: 12px;
            }
            QPushButton.action:hover {
                background-color: #2b303a;
            }
            QListWidget {
                background-color: #1b1e24;
                border: 1px solid #2b303a;
                border-radius: 6px;
                outline: none;
            }
            QListWidget::item {
                padding: 8px 10px;
                border-bottom: 1px solid #232730;
            }
            QListWidget::item:selected {
                background-color: #2c3547;
                color: #ffffff;
            }
            """
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 12)
        root.setSpacing(10)

        # Header
        header = QHBoxLayout()
        header.setSpacing(10)

        if LOGO_PATH.exists():
            logo_label = QLabel()
            pixmap = QPixmap(str(LOGO_PATH)).scaled(
                36, 36, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            logo_label.setPixmap(pixmap)
            logo_label.setFixedSize(36, 36)
            header.addWidget(logo_label)

        title = QLabel("CB-Save")
        title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        hint = QLabel("Enter: Copy  •  Esc: Hide  •  Ctrl+Alt+V")
        hint.setStyleSheet("color: #7e8594; font-size: 11px;")

        header.addWidget(title)
        header.addStretch()
        header.addWidget(hint)
        root.addLayout(header)

        # Search bar
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search clipboard history...")
        self.search_input.textChanged.connect(self.refresh_list)
        root.addWidget(self.search_input)

        # Filter chips
        chips_layout = QHBoxLayout()
        chips_layout.setSpacing(6)
        for label, key in TAG_FILTERS:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setProperty("class", "chip")
            btn.setStyleSheet(self.styleSheet())
            btn.setChecked(key == "all")
            btn.clicked.connect(lambda _, k=key: self._set_filter(k))
            self.filter_buttons[key] = btn
            chips_layout.addWidget(btn)
        chips_layout.addStretch()
        root.addLayout(chips_layout)

        # History list
        self.list_widget = QListWidget()
        self.list_widget.itemDoubleClicked.connect(self._select_current)
        root.addWidget(self.list_widget)

        # Action bar
        footer = QHBoxLayout()
        self.pin_btn = QPushButton("Pin / Unpin")
        self.pin_btn.setProperty("class", "action")
        self.pin_btn.clicked.connect(self._toggle_pin_selected)

        self.del_btn = QPushButton("Delete")
        self.del_btn.setProperty("class", "action")
        self.del_btn.clicked.connect(self._delete_selected)

        self.copy_btn = QPushButton("Copy Selected")
        self.copy_btn.setProperty("class", "action")
        self.copy_btn.clicked.connect(self._select_current)

        footer.addWidget(self.pin_btn)
        footer.addWidget(self.del_btn)
        footer.addStretch()
        footer.addWidget(self.copy_btn)
        root.addLayout(footer)

        self.refresh_list()

    def _set_filter(self, key: str) -> None:
        self.active_filter = key
        for k, btn in self.filter_buttons.items():
            btn.setChecked(k == key)
        self.refresh_list()

    def refresh_list(self) -> None:
        self.db.clear_expired_sensitive(minutes=10)
        rows = self.db.search(self.search_input.text(), self.active_filter)
        self.list_widget.clear()

        for row in rows:
            preview = row["content"].replace("\n", " ").replace("\r", "").strip()
            if row["is_sensitive"]:
                preview = "•" * min(len(preview), 20) + "  (hidden secret)"
            elif len(preview) > 85:
                preview = preview[:82] + "..."

            pin_prefix = "★ " if row["is_pinned"] else ""
            item = QListWidgetItem(f"{pin_prefix}[{row['tag'].upper()}]  {preview}")
            item.setData(Qt.UserRole, (row["id"], row["content"]))
            if row["is_sensitive"]:
                item.setForeground(QColor("#f59f00"))
            self.list_widget.addItem(item)

        if self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)

    def _select_current(self) -> None:
        item = self.list_widget.currentItem()
        if not item:
            return
        _, content = item.data(Qt.UserRole)
        self.clip_selected.emit(content)
        self.hide()

    def _toggle_pin_selected(self) -> None:
        item = self.list_widget.currentItem()
        if not item:
            return
        clip_id, _ = item.data(Qt.UserRole)
        self.db.toggle_pin(clip_id)
        self.refresh_list()

    def _delete_selected(self) -> None:
        item = self.list_widget.currentItem()
        if not item:
            return
        clip_id, _ = item.data(Qt.UserRole)
        self.db.delete_clip(clip_id)
        self.refresh_list()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Escape:
            self.hide()
        elif event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self._select_current()
        elif event.key() == Qt.Key_Down and self.search_input.hasFocus():
            row = self.list_widget.currentRow()
            if row < self.list_widget.count() - 1:
                self.list_widget.setCurrentRow(row + 1)
        elif event.key() == Qt.Key_Up and self.search_input.hasFocus():
            row = self.list_widget.currentRow()
            if row > 0:
                self.list_widget.setCurrentRow(row - 1)
        else:
            super().keyPressEvent(event)

    def show_and_focus(self) -> None:
        self.refresh_list()
        self.show()
        self.raise_()
        self.activateWindow()
        self.search_input.setFocus()
        self.search_input.selectAll()