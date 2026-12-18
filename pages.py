from pathlib import Path

from PySide6.QtCore import Qt, QThreadPool, Slot
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
    QProgressBar, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from file import OUTPUT_FOLDER, ROOT, open_output_folder
from settings import APP_TITLE, STYLE
from thread_async import Worker
from youtube import video_id


def label(text="", style="note"):
    widget = QLabel(text)
    widget.setTextFormat(Qt.PlainText)
    widget.setObjectName(style)
    widget.setWordWrap(True)
    return widget


def row(*widgets):
    layout = QHBoxLayout()
    for widget in widgets:
        layout.addWidget(widget)
    return layout


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.setStyleSheet(STYLE)
        self.resize(600, 420)
        self.setMinimumWidth(490)
        self.folder = OUTPUT_FOLDER
        self.worker = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 25, 30, 25)
        layout.setSpacing(12)
        logo = QLabel()
        logo.setFixedWidth(54)
        logo.setPixmap(QPixmap(str(ROOT / "logo.png")).scaled(
            52, 52, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        layout.addLayout(row(logo, label(APP_TITLE, "brand")))
        layout.addSpacing(6)
        self.url = QLineEdit()
        self.url.setAccessibleName("YouTube video link")
        self.url.setPlaceholderText("Paste a YouTube video link")
        self.url.setClearButtonEnabled(True)
        self.url.textChanged.connect(self.reset)
        self.url.returnPressed.connect(self.submit)
        self.paste = QPushButton("Paste")
        self.paste.clicked.connect(self.from_clipboard)
        layout.addLayout(row(self.url, self.paste))
        self.preview = QWidget()
        self.image = QLabel()
        self.image.setFixedWidth(144)
        self.title = label("", "title")
        self.title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        preview = row(self.image, self.title)
        preview.setContentsMargins(0, 0, 0, 0)
        self.preview.setLayout(preview)
        layout.addWidget(self.preview)
        self.formats = QComboBox()
        self.formats.setAccessibleName("File format and quality")
        self.formats.currentIndexChanged.connect(self.clear_result)
        layout.addWidget(self.formats)
        self.action = QPushButton()
        self.action.setObjectName("primary")
        self.action.clicked.connect(self.submit)
        self.stop = QPushButton("Cancel")
        self.stop.clicked.connect(self.cancel)
        self.stop.hide()
        actions = row(self.action, self.stop)
        actions.setStretch(0, 1) # Cancel keeps its natural width and the main button takes the rest
        layout.addLayout(actions)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        layout.addWidget(self.progress)
        self.status = label()
        self.status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(self.status)
        layout.addStretch()
        self.path = label()
        self.path.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        layout.addWidget(self.path)
        self.change = QPushButton("Change folder")
        self.change.clicked.connect(self.choose_folder)
        self.open = QPushButton("Open folder")
        self.open.clicked.connect(self.open_folder)
        layout.addLayout(row(self.change, self.open))
        self.reset()
        self.update_path()

    def update_path(self):
        self.path.setToolTip(str(self.folder))
        self.path.setText("Save to   " + self.path.fontMetrics().elidedText(
            str(self.folder), Qt.ElideMiddle, self.width() - 145))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_path()

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Save downloads to", str(self.folder))
        if folder:
            self.folder = Path(folder)
            self.update_path()
            self.clear_result()

    def open_folder(self):
        try:
            open_output_folder(self.folder)
        except OSError as exc:
            self.message(str(exc), "error")

    def message(self, text, style="note"):
        self.status.setObjectName(style)
        self.status.style().polish(self.status)
        self.status.setText(text)

    def from_clipboard(self):
        self.url.setText(QApplication.clipboard().text().strip())
        if not self.formats.count():
            self.submit()

    def clear_result(self):
        self.progress.hide()
        self.message("")

    def reset(self):
        self.formats.clear()
        self.formats.hide()
        self.preview.hide()
        self.action.setText("Find formats")
        self.clear_result()
        self.message("Choose MP4 video or MP3 audio after checking your link.")

    def busy(self, active):
        for widget in (self.url, self.paste, self.formats, self.action, self.change):
            widget.setDisabled(active)
        self.stop.setVisible(active)
        if not active:
            self.worker = None
            self.action.setText("Download" if self.formats.count() else "Find formats")

    def submit(self):
        if self.worker:
            return
        try:
            link = "https://www.youtube.com/watch?v=" + video_id(self.url.text())
        except ValueError as exc:
            self.message(str(exc), "error")
            return
        choice = self.formats.currentData()
        self.worker = Worker(link, choice, self.folder)
        self.worker.signals.finished.connect(self.complete)
        self.worker.signals.error.connect(self.failed)
        self.worker.signals.progress.connect(self.report)
        self.busy(True)
        self.action.setText("Downloading…" if choice else "Checking link…")
        self.report(-1, "Preparing download…" if choice else "Looking up available formats…")
        QThreadPool.globalInstance().start(self.worker)

    def cancel(self):
        if not self.worker:
            return
        self.worker.cancel()
        for signal, slot in ((self.worker.signals.finished, self.complete),
                             (self.worker.signals.error, self.failed),
                             (self.worker.signals.progress, self.report)):
            try:
                signal.disconnect(slot) # so a late result from the old worker cannot change the screen
            except (RuntimeError, TypeError):
                pass
        self.busy(False)
        self.progress.hide()
        self.message("Cancelled.")

    @Slot(int, str)
    def report(self, percent, text):
        if not self.worker:
            return # a stale update from a cancelled operation
        self.progress.show()
        self.progress.setRange(0, 0 if percent < 0 else 100)
        if percent >= 0:
            self.progress.setValue(percent)
            text += f"  {percent}%"
        self.message(text)

    @Slot(str)
    def failed(self, error):
        self.busy(False)
        self.progress.hide()
        self.message(error, "error")

    @Slot(object)
    def complete(self, result):
        if result is None:
            self.report(100, "")
            self.message("File ready. Open the folder to view it.", "success")
        else:
            title, data, choices = result
            self.title.setText(title)
            pixmap = QPixmap()
            self.image.setVisible(bool(data) and pixmap.loadFromData(data))
            if not pixmap.isNull():
                self.image.setPixmap(pixmap.scaled(144, 81, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            self.preview.show()
            for choice in choices:
                self.formats.addItem(choice.label, choice)
            self.formats.show()
            self.formats.setEnabled(True)
            self.formats.setFocus()
        self.busy(False)

    def closeEvent(self, event):
        if self.worker:
            self.cancel()
            # Give the worker a moment to stop and delete its scratch files before the app exits.
            QThreadPool.globalInstance().waitForDone(5000)
        super().closeEvent(event)
