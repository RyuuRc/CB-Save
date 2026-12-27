import sys
from PyQt5.QtCore import QObject, QTimer, pyqtSignal
from PyQt5.QtWidgets import QAction, QApplication, QMenu, QStyle, QSystemTrayIcon
from pynput import keyboard

from pathlib import Path
from PyQt5.QtGui import QIcon

LOGO_Path = Path(__file__).parent / "assets" / "logo.png"

from db import ClipboardDB
from tagger import classify_text
from ui import ClipboardPopup


class HotkeyBridge(QObject):
    toggle_requested = pyqtSignal()


class CBSave:
    def __init__(self) -> None:
        self.app = QApplication(sys.argv)
        self.icon = QIcon(str(LOGO_Path)) if LOGO_Path.exists() else self.app.style().standardIcon(QStyle.SP_FileDialogContentsView)
        self.app.setWindowIcon(self.icon)
        self.app.setQuitOnLastWindowClosed(False)

        self.db = ClipboardDB()
        self.db.clear_old_unpinned(days=30)

        self.clipboard = self.app.clipboard()
        self._ignore_next_change = False

        self.popup = ClipboardPopup(self.db)
        self.popup.clip_selected.connect(self._copy_to_clipboard)

        self.bridge = HotkeyBridge()
        self.bridge.toggle_requested.connect(self.toggle_popup)

        self.clipboard.dataChanged.connect(self._on_clipboard_changed)

        self._setup_tray()
        self._setup_hotkey()

        # Sweep expired secrets every 60 seconds
        self.cleanup_timer = QTimer()
        self.cleanup_timer.timeout.connect(lambda: self.db.clear_expired_sensitive(10))
        self.cleanup_timer.start(60_000)

    def _setup_tray(self) -> None:
        self.tray = QSystemTrayIcon(self.icon, self.app)
        self.tray.setToolTip("CB-Save (Ctrl+Alt+V)")

        menu = QMenu()
        open_action = QAction("Open History (Ctrl+Alt+V)", self.app)
        open_action.triggered.connect(self.popup.show_and_focus)
        quit_action = QAction("Quit", self.app)
        quit_action.triggered.connect(self.quit)

        menu.addAction(open_action)
        menu.addSeparator()
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _setup_hotkey(self) -> None:
        self.hotkey_listener = keyboard.GlobalHotKeys(
            {"<ctrl>+<alt>+v": self.bridge.toggle_requested.emit}
        )
        self.hotkey_listener.start()

    def _on_tray_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.Trigger:
            self.toggle_popup()

    def _on_clipboard_changed(self) -> None:
        if self._ignore_next_change:
            self._ignore_next_change = False
            return

        text = self.clipboard.text()
        if not text or not text.strip():
            return

        tag, is_sensitive = classify_text(text)
        self.db.add_clip(text, tag, is_sensitive)

        if self.popup.isVisible():
            self.popup.refresh_list()

    def _copy_to_clipboard(self, content: str) -> None:
        self._ignore_next_change = True
        self.clipboard.setText(content)

    def toggle_popup(self) -> None:
        if self.popup.isVisible():
            self.popup.hide()
        else:
            self.popup.show_and_focus()

    def quit(self) -> None:
        self.hotkey_listener.stop()
        self.db.close()
        self.app.quit()

    def run(self) -> int:
        # Show once on launch so you know it's running
        self.popup.show_and_focus()
        return self.app.exec_()


if __name__ == "__main__":
    sys.exit(CBSave().run())