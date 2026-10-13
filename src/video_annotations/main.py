"""
Frame-accurate video viewer widget for PySide6.

Features
- Drag & drop a video file onto the widget
- Step -5 / -1 / +1 / +5 frames
- Jump to an exact frame number (type it in and press Enter)
- Slider scrubbing, play/pause
- Keyboard: Left/Right = 1 frame, Shift+Left/Right = 5 frames, Space = play/pause

Requires:  pip install PySide6 opencv-python
(OpenCV is used instead of QMediaPlayer because QMediaPlayer cannot seek
reliably to an exact frame.)
"""

import sys

import cv2
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QImage, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from video_annotations.utils.video_step_frame_map import videoStepFrameMap

VIDEO_EXTENSIONS = (
    ".mp4",
    ".mov",
    ".avi",
    ".mkv",
    ".webm",
    ".m4v",
    ".wmv",
    ".flv",
    ".mpg",
    ".mpeg",
)


class VideoDisplay(QLabel):
    """Label that shows a frame scaled to fit while keeping aspect ratio."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap = None
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(320, 180)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setStyleSheet(
            "background-color: #111; color: #aaa; border: 2px dashed #555;"
        )
        self.setText("Drag & drop a video file here")

    def set_frame(self, pixmap: QPixmap):
        self._pixmap = pixmap
        self.setStyleSheet("background-color: #000;")
        self._rescale()

    def _rescale(self):
        if self._pixmap is not None:
            super().setPixmap(
                self._pixmap.scaled(
                    self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
            )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._rescale()


class VideoFrameWidget(QWidget):
    """Drag-and-drop video viewer with frame stepping and frame jumping."""

    frameChanged = Signal(int)  # emitted whenever the displayed frame changes
    videoLoaded = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setWindowTitle("Video Frame Viewer")
        self.resize(900, 650)

        self._cap = None
        self._frame_count = 0
        self._fps = 0.0
        self._current = -1  # index of the frame currently displayed

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._play_tick)

        self._build_ui()
        self._build_shortcuts()
        self._set_controls_enabled(False)

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        self.display = VideoDisplay()

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 0)
        self.slider.valueChanged.connect(self.seek)

        self.btn_back5 = QPushButton("⏪ -5")
        self.btn_back1 = QPushButton("◀ -1")
        self.btn_play = QPushButton("▶ Play")
        self.btn_fwd1 = QPushButton("+1 ▶")
        self.btn_fwd5 = QPushButton("+5 ⏩")

        self.btn_back5.clicked.connect(lambda: self.step(-5))
        self.btn_back1.clicked.connect(lambda: self.step(-1))
        self.btn_fwd1.clicked.connect(lambda: self.step(1))
        self.btn_fwd5.clicked.connect(lambda: self.step(5))
        self.btn_play.clicked.connect(self.toggle_play)

        self.spin = QSpinBox()
        self.spin.setRange(0, 0)
        self.spin.setKeyboardTracking(False)  # only fire on Enter / focus loss / arrows
        self.spin.setMinimumWidth(90)
        self.spin.valueChanged.connect(self.seek)
        self.total_label = QLabel("/ 0")
        self.time_label = QLabel("0.000 s")
        self.time_label.setMinimumWidth(80)

        controls = QHBoxLayout()
        controls.addWidget(self.btn_back5)
        controls.addWidget(self.btn_back1)
        controls.addWidget(self.btn_play)
        controls.addWidget(self.btn_fwd1)
        controls.addWidget(self.btn_fwd5)
        controls.addStretch(1)
        controls.addWidget(QLabel("Frame:"))
        controls.addWidget(self.spin)
        controls.addWidget(self.total_label)
        controls.addSpacing(12)
        controls.addWidget(self.time_label)

        checkpoints = QVBoxLayout()
        self.checkpointsContainer = []
        for checkpointLabel, checkpoint in videoStepFrameMap.items():
            button = QPushButton(checkpointLabel)

            # Extract the frame value safely for this specific iteration
            target_frame = checkpoint["frame"]
            highlightFlag = checkpoint["highlight"]
            if highlightFlag:
                button.setStyleSheet("background-color: #2D3C59; color: white;")

            # Use default arguments (f=target_frame) to "capture" the value right now
            button.clicked.connect(lambda checked=False, f=target_frame: self.seek(f))
            checkpoints.addWidget(button)
            self.checkpointsContainer.append(button)

        self.info_label = QLabel("No video loaded")
        self.info_label.setStyleSheet("color: gray;")

        layout = QGridLayout(self)
        layout.addWidget(self.display, 0, 0)
        layout.addWidget(self.slider, 1, 0)
        layout.addLayout(controls, 2, 0)
        layout.addWidget(self.info_label, 3, 0)
        layout.addLayout(checkpoints, 0, 1)

    def _build_shortcuts(self):
        def sc(seq, fn):
            s = QShortcut(QKeySequence(seq), self)
            s.setContext(Qt.WindowShortcut)
            s.activated.connect(fn)

        sc("Left", lambda: self.step(-1))
        sc("Right", lambda: self.step(1))
        sc("Shift+Left", lambda: self.step(-5))
        sc("Shift+Right", lambda: self.step(5))
        sc("Space", self.toggle_play)

    def _set_controls_enabled(self, enabled: bool):
        for w in (
            self.btn_back5,
            self.btn_back1,
            self.btn_play,
            self.btn_fwd1,
            self.btn_fwd5,
            self.slider,
            self.spin,
        ):
            w.setEnabled(enabled)

        for w in self.checkpointsContainer:
            w.setEnabled(enabled)

    # ------------------------------------------------------- drag and drop
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.isLocalFile() and url.toLocalFile().lower().endswith(
                    VIDEO_EXTENSIONS
                ):
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path.lower().endswith(VIDEO_EXTENSIONS):
                self.load_video(path)
                event.acceptProposedAction()
                return

    # --------------------------------------------------------- video logic
    def load_video(self, path: str) -> bool:
        self._timer.stop()
        self.btn_play.setText("▶ Play")

        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            self.info_label.setText(f"Could not open: {path}")
            return False

        if self._cap is not None:
            self._cap.release()

        self._cap = cap
        self._frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self._fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
        self._current = -1

        last = max(self._frame_count - 1, 0)
        for w in (self.slider, self.spin):
            w.blockSignals(True)
            w.setRange(0, last)
            w.blockSignals(False)
        self.total_label.setText(f"/ {last}")

        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.info_label.setText(
            f"{path}   |   {w}x{h}   |   {self._fps:.3f} fps   |   {self._frame_count} frames"
        )

        self._set_controls_enabled(True)
        self.seek(0)
        self.videoLoaded.emit(path)
        return True

    def seek(self, frame: int):
        """Display an exact frame number (0-based)."""
        print(frame)
        if self._cap is None or self._frame_count <= 0:
            return
        frame = max(0, min(int(frame), self._frame_count - 1))
        if frame == self._current:
            self._sync_controls(frame)
            return

        # Sequential read is faster and always exact; only seek when needed.
        if frame != self._current + 1:
            self._cap.set(cv2.CAP_PROP_POS_FRAMES, frame)

        ok, bgr = self._cap.read()
        if not ok:
            return

        self._current = frame
        self._show_bgr(bgr)
        self._sync_controls(frame)
        self.frameChanged.emit(frame)

    def step(self, delta: int):
        if self._cap is None:
            return
        self.seek(self._current + delta)

    def _sync_controls(self, frame: int):
        for w in (self.slider, self.spin):
            w.blockSignals(True)
            w.setValue(frame)
            w.blockSignals(False)
        secs = frame / self._fps if self._fps > 0 else 0.0
        self.time_label.setText(f"{secs:.3f} s")

    def _show_bgr(self, bgr):
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        img = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888).copy()
        self.display.set_frame(QPixmap.fromImage(img))

    # ------------------------------------------------------------ playback
    def toggle_play(self):
        if self._cap is None:
            return
        if self._timer.isActive():
            self._timer.stop()
            self.btn_play.setText("▶ Play")
        else:
            if self._current >= self._frame_count - 1:
                self.seek(0)
            interval = int(1000 / self._fps) if self._fps > 0 else 33
            self._timer.start(max(interval, 1))
            self.btn_play.setText("⏸ Pause")

    def _play_tick(self):
        if self._current >= self._frame_count - 1:
            self._timer.stop()
            self.btn_play.setText("▶ Play")
            return
        self.step(1)

    def closeEvent(self, event):
        self._timer.stop()
        if self._cap is not None:
            self._cap.release()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    widget = VideoFrameWidget()
    widget.show()
    if len(sys.argv) > 1:  # optional: python video_frame_widget.py clip.mp4
        widget.load_video(sys.argv[1])
    sys.exit(app.exec())
