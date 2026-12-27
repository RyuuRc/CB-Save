import sys

from pynput import keyboard
from PyQt5.QtCore import QDir, QLockFile, QObject, QTimer, pyqtSignal
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import QAction, QApplication, QMenu, QStyle, QSystemTrayIcon
from splash import StartupSplash
from db import ClipboardDB
from paths import find_logo
from tagger import classify
from ui import ClipboardPopup

MAX_CLIP_BYTES = 512 * 1024  # 512 KB cap
SECRET_CLIPBOARD_CLEAR_MS = 20_000  # Clear clipboard 20s after pasting a Secret
EXCLUDE_FORMAT = "ExcludeClipboardContentFromMonitorProcessing"


class HotkeyBridge(QObject):
    triggered = pyqtSignal()


class CBSave:
    def __init__(self) -> None:
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)

        # Single-instance lock
        self._lock = QLockFile(QDir.tempPath() + "/cb_save.lock")
        if not self._lock.tryLock(100):
            sys.exit(0)

        # Icon setup
        logo_path = find_logo()
        self.icon = (
            QIcon(str(logo_path))
            if logo_path
            else self.app.style().standardIcon(QStyle.SP_FileDialogContentsView)
        )
        self.app.setWindowIcon(self.icon)

        # Core state
        self.db = ClipboardDB()
        self._suppress_text: str | None = None
        self._kb_controller = keyboard.Controller()

        # UI
        self.popup = ClipboardPopup(
        db=self.db,
        on_copy=self.copy_and_paste,
        on_quit=self.quit,
        )

        # Thread-safe hotkey bridge
        self.bridge = HotkeyBridge()
        self.bridge.triggered.connect(self.toggle_popup)
        self._hotkeys = keyboard.GlobalHotKeys({"<ctrl>+<alt>+v": self.bridge.triggered.emit})
        self._hotkeys.start()

        # Clipboard watcher
        self.clipboard = self.app.clipboard()
        self.clipboard.dataChanged.connect(self._on_clipboard_changed)

        # Active secret expiry timer (every 60s)
        self._purge_timer = QTimer(self.app)
        self._purge_timer.timeout.connect(self.db.purge_expired_secrets)
        self._purge_timer.start(60_000)

        self._setup_tray()

    def _setup_tray(self) -> None:
        self.tray = QSystemTrayIcon(self.icon, self.app)
        self.tray.setToolTip("CB-Save (Ctrl+Alt+V)")

        menu = QMenu()
        open_action = QAction("Open CB-Save (Ctrl+Alt+V)", menu)
        open_action.triggered.connect(self.popup.show_and_focus)
        quit_action = QAction("Quit", menu)
        quit_action.triggered.connect(self.quit)

        menu.addAction(open_action)
        menu.addSeparator()
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda reason: self.toggle_popup()
            if reason == QSystemTrayIcon.Trigger
            else None
        )
        self.tray.show()

    def toggle_popup(self) -> None:
        if self.popup.isVisible():
            self.popup.hide()
        else:
            self.popup.show_and_focus()

    def _on_clipboard_changed(self) -> None:
        mime = self.clipboard.mimeData()
        if not mime or mime.hasFormat(EXCLUDE_FORMAT):
            return
        if not mime.hasText():
            return

        text = mime.text()
        if not text or not text.strip():
            return
        if text == self._suppress_text:
            self._suppress_text = None
            return
        if len(text.encode("utf-8", errors="ignore")) > MAX_CLIP_BYTES:
            return

        result = classify(text)
        tag = result[0] if isinstance(result, tuple) else result
        self.db.add_clip(text, tag)

    def copy_and_paste(self, content: str, tag: str) -> None:
        self._suppress_text = content
        self.clipboard.setText(content)

        # Brief delay so Windows returns focus to the previous window
        QTimer.singleShot(80, self._send_paste)

        if tag == "Secret":
            QTimer.singleShot(
                SECRET_CLIPBOARD_CLEAR_MS,
                lambda c=content: self._clear_clipboard_if_matches(c),
            )

    def _send_paste(self) -> None:
        with self._kb_controller.pressed(keyboard.Key.ctrl):
            self._kb_controller.press("v")
            self._kb_controller.release("v")

    def _clear_clipboard_if_matches(self, expected: str) -> None:
        if self.clipboard.text() == expected:
            self._suppress_text = ""
            self.clipboard.clear()

    def quit(self) -> None:
        self._hotkeys.stop()
        self.db.close()
        self._lock.unlock()
        self.app.quit()

    def run(self) -> int:
        # Close PyInstaller native splash screen once PyQt5 is ready
        if getattr(sys, "frozen", False):
            try:
                import pyi_splash # type: ignore
                pyi_splash.update_text("Ready")
                pyi_splash.close()
            except ImportError:
                pass

        self.splash = StartupSplash(duration_ms=650)
        self.splash.play(on_finished=self.popup.show_and_focus)
        return self.app.exec_()
    


if __name__ == "__main__":
    sys.exit(CBSave().run())