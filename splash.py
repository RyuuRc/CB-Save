from PyQt5.QtCore import QPropertyAnimation, QTimer, Qt
from PyQt5.QtGui import QFont, QGuiApplication, QPixmap
from PyQt5.QtWidgets import QLabel, QProgressBar, QVBoxLayout, QWidget

from paths import find_logo


class StartupSplash(QWidget):
    def __init__(self, duration_ms: int = 900) -> None:
        super().__init__()
        self.duration_ms = duration_ms
        self.setWindowFlags(
            Qt.SplashScreen | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.setFixedSize(260, 220)
        self._build_ui()
        self._center()

    def _build_ui(self) -> None:
        self.setStyleSheet(
            """
            QWidget {
                background-color: #161822;
                color: #e6e8f0;
                border: 1px solid #2e3348;
                border-radius: 10px;
                font-family: 'Segoe UI', sans-serif;
            }
            QLabel {
                border: none;
            }
            QProgressBar {
                background-color: #1e2130;
                border: none;
                border-radius: 3px;
                height: 6px;
            }
            QProgressBar::chunk {
                background-color: #5c7cfa;
                border-radius: 3px;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)
        layout.setAlignment(Qt.AlignCenter)

        logo_path = find_logo()
        if logo_path:
            logo = QLabel()
            pix = QPixmap(str(logo_path)).scaled(
                72, 72, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            logo.setPixmap(pix)
            logo.setAlignment(Qt.AlignCenter)
            layout.addWidget(logo)

        title = QLabel("CB-Save")
        title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("Starting clipboard monitor...")
        subtitle.setStyleSheet("color: #7e8594; font-size: 11px;")
        subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)  # Indeterminate sliding animation
        self.progress.setTextVisible(False)
        layout.addWidget(self.progress)

    def _center(self) -> None:
        geo = QGuiApplication.primaryScreen().availableGeometry()
        self.move(
            geo.x() + (geo.width() - self.width()) // 2,
            geo.y() + (geo.height() - self.height()) // 2,
        )

    def play(self, on_finished) -> None:
        # Smooth fade-in
        self.setWindowOpacity(0.0)
        self.show()

        self._fade_in = QPropertyAnimation(self, b"windowOpacity")
        self._fade_in.setDuration(250)
        self._fade_in.setStartValue(0.0)
        self._fade_in.setEndValue(1.0)
        self._fade_in.start()

        # Fade-out and launch main popup
        QTimer.singleShot(self.duration_ms, lambda: self._fade_out_and_finish(on_finished))

    def _fade_out_and_finish(self, on_finished) -> None:
        self._fade_out = QPropertyAnimation(self, b"windowOpacity")
        self._fade_out.setDuration(200)
        self._fade_out.setStartValue(1.0)
        self._fade_out.setEndValue(0.0)
        self._fade_out.finished.connect(lambda: (self.close(), on_finished()))
        self._fade_out.start()