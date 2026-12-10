"""User feedback: non-blocking toast for successes, dialogs for problems."""
from __future__ import annotations

from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import QLabel, QMessageBox, QWidget


class Toast(QLabel):
    """Small banner that appears at the bottom of the window and fades away."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setObjectName("toast")
        self.setWordWrap(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)
        self.hide()

    def show_message(self, text: str, tone: str = "success", msec: int = 4500) -> None:
        self.setProperty("tone", tone)
        self.style().unpolish(self)
        self.style().polish(self)
        self.setText(text)
        self.setFixedWidth(min(560, max(320, self.parentWidget().width() - 120)))
        self.adjustSize()
        parent = self.parentWidget()
        self.move((parent.width() - self.width()) // 2, parent.height() - self.height() - 28)
        self.raise_()
        self.show()
        self._timer.start(msec)


class Notifier:
    """Single place that talks to the user.

    Pages receive a ``Notifier`` instead of calling ``QMessageBox`` directly,
    which keeps the wording/behaviour consistent (and lets tests replace it).
    """

    def __init__(self, window: QWidget):
        self._window = window
        self._toast = Toast(window)

    def success(self, message: str) -> None:
        self._toast.show_message(message, "success")

    def info(self, title: str, message: str) -> None:
        self._toast.show_message(message, "info")

    def warning(self, title: str, message: str) -> None:
        self._box(QMessageBox.Icon.Warning, title, message)

    def error(self, title: str, message: str) -> None:
        self._box(QMessageBox.Icon.Critical, title, message)

    def confirm(self, title: str, message: str, yes_text: str = "Yes, delete") -> bool:
        box = QMessageBox(self._window)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle(title)
        box.setText(message)
        yes = box.addButton(yes_text, QMessageBox.ButtonRole.AcceptRole)
        no = box.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(no)
        box.exec()
        return box.clickedButton() is yes

    def _box(self, icon, title: str, message: str) -> None:
        box = QMessageBox(self._window)
        box.setIcon(icon)
        box.setWindowTitle(title)
        box.setText(message)
        box.setStandardButtons(QMessageBox.StandardButton.Ok)
        box.exec()
