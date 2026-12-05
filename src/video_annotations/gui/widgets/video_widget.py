"""
Frame-accurate video viewer widget for PySide6.

Features
- Drag & drop a video file onto the widget
- Step -5 / -1 / +1 / +5 frames
- Jump to an exact frame number (type it in and press Enter)
- Slider scrubbing, play/pause
- Zoom (rectangle select / wheel), pan, reset
- Flags: press F to drop a flag at the cursor, R to clear all flags
- Keyboard: Left/Right = 1 frame, Shift+Left/Right = 5 frames, Space = play/pause

Requires:  pip install PySide6 opencv-python
(OpenCV is used instead of QMediaPlayer because QMediaPlayer cannot seek
reliably to an exact frame.)
"""

import cv2
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, Signal, QPointF, QRectF
from PySide6.QtGui import (
    QImage,
    QKeySequence,
    QPixmap,
    QShortcut,
    QColor,
    QPainter,
    QPen,
    QCursor,
    QPolygonF,
)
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

from video_annotations.gui.widgets.input_widget import InputWidget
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


class ZoomableVideoDisplay(QWidget):
    """
    Left-drag         : draw a rectangle -> zoom to it
    Wheel             : zoom in/out around the cursor
    Right/Middle-drag : pan
    Double-click      : reset zoom
    F (via parent)    : add flag at cursor
    R (via parent)    : clear all flags
    """

    flagAdded = Signal(float, float)  # image-pixel x, y
    flagsCleared = Signal()

    ZOOM_STEP = 1.05
    MIN_VIEW_PX = 4  # don't zoom in past a 4px-wide region of the image

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap = None
        self._view = QRectF()  # visible region, in image pixel coords
        self._sel_start = None  # rubber-band start (widget coords)
        self._sel_now = None
        self._pan_last = None
        self._flags = []  # list of QPointF in image pixel coords
        self.setCursor(Qt.CrossCursor)
        self.setMinimumSize(320, 180)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    # ---------------------------------------------------------- public API
    def set_frame(self, pixmap: QPixmap):
        """Pass the FULL-size pixmap (don't pre-scale it)."""
        size_changed = self._pixmap is None or pixmap.size() != self._pixmap.size()
        self._pixmap = pixmap
        if size_changed:
            self._flags.clear()  # old coordinates are meaningless for a new size
            self.reset_zoom()  # new video resolution -> start fresh
        else:
            self.update()  # same video -> keep the current zoom

    def reset_zoom(self):
        if self._pixmap is not None:
            self._view = QRectF(self._pixmap.rect())
            self.update()

    def zoom_in(self):
        self._zoom_at(QPointF(self.rect().center()), self.ZOOM_STEP)

    def zoom_out(self):
        self._zoom_at(QPointF(self.rect().center()), 1 / self.ZOOM_STEP)

    def add_flag_at_cursor(self):
        """Drop a flag where the mouse currently is (if it's over the image)."""
        if self._pixmap is None:
            return
        pos = QPointF(self.mapFromGlobal(QCursor.pos()))
        if not self._target_rect().contains(pos):
            return
        pt = self._to_image(pos)
        self._flags.append(pt)
        self.flagAdded.emit(pt.x(), pt.y())
        self.update()

    def clear_flags(self):
        if self._flags:
            self._flags.clear()
            self.flagsCleared.emit()
            self.update()

    def flags(self):
        """Current flags as (x, y) tuples in original video pixel coordinates."""
        return [(p.x(), p.y()) for p in self._flags]

    # ----------------------------------------------------- coordinate maths
    def _target_rect(self) -> QRectF:
        """Where the view rect is drawn in the widget (aspect-preserving)."""
        if self._view.isEmpty():
            return QRectF()
        s = min(self.width() / self._view.width(), self.height() / self._view.height())
        w, h = self._view.width() * s, self._view.height() * s
        return QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)

    def _scale(self) -> float:
        t = self._target_rect()
        return t.width() / self._view.width() if not t.isEmpty() else 1.0

    def _to_image(self, p: QPointF) -> QPointF:
        t, s = self._target_rect(), self._scale()
        return QPointF(
            self._view.x() + (p.x() - t.x()) / s, self._view.y() + (p.y() - t.y()) / s
        )

    def _to_widget(self, p: QPointF) -> QPointF:
        t, s = self._target_rect(), self._scale()
        return QPointF(
            t.x() + (p.x() - self._view.x()) * s, t.y() + (p.y() - self._view.y()) * s
        )

    def _clamp_pan(self):
        img = self._pixmap.rect()
        v = self._view
        x = min(max(v.x(), 0), max(img.width() - v.width(), 0))
        y = min(max(v.y(), 0), max(img.height() - v.height(), 0))
        self._view.moveTo(x, y)

    # ------------------------------------------------------------- zooming
    def _zoom_at(self, pos: QPointF, factor: float):
        if self._pixmap is None:
            return
        t = self._target_rect()
        # keep the anchor inside the drawn image (cursor may be in the black bars)
        pos = QPointF(
            min(max(pos.x(), t.left()), t.right()),
            min(max(pos.y(), t.top()), t.bottom()),
        )
        anchor = self._to_image(pos)
        rel = QPointF((pos.x() - t.x()) / t.width(), (pos.y() - t.y()) / t.height())

        w, h = self._view.width() / factor, self._view.height() / factor
        img = self._pixmap.rect()
        if w >= img.width() and h >= img.height():
            self.reset_zoom()  # zoomed all the way out
            return
        if w < self.MIN_VIEW_PX or h < self.MIN_VIEW_PX:
            return  # zoomed in far enough

        # the image point under the cursor stays under the cursor
        self._view = QRectF(anchor.x() - rel.x() * w, anchor.y() - rel.y() * h, w, h)
        self._clamp_pan()
        self.update()

    def _zoom_to_widget_rect(self, r: QRectF):
        a, b = self._to_image(r.topLeft()), self._to_image(r.bottomRight())
        sel = QRectF(a, b).normalized().intersected(QRectF(self._pixmap.rect()))
        if sel.width() >= self.MIN_VIEW_PX and sel.height() >= self.MIN_VIEW_PX:
            self._view = sel
            self.update()

    # -------------------------------------------------------------- events
    def mousePressEvent(self, e):
        if self._pixmap is None:
            return
        if e.button() == Qt.LeftButton:
            self._sel_start = self._sel_now = e.position()
        elif e.button() in (Qt.RightButton, Qt.MiddleButton):
            self._pan_last = e.position()
            self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, e):
        if self._sel_start is not None:
            self._sel_now = e.position()
            self.update()  # redraw the rubber band
        elif self._pan_last is not None:
            d = (e.position() - self._pan_last) / self._scale()
            self._view.translate(-d.x(), -d.y())
            self._clamp_pan()
            self._pan_last = e.position()
            self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self._sel_start is not None:
            r = QRectF(self._sel_start, e.position()).normalized()
            self._sel_start = self._sel_now = None
            if r.width() > 8 and r.height() > 8:  # ignore accidental clicks
                self._zoom_to_widget_rect(r)
            self.update()
        elif e.button() in (Qt.RightButton, Qt.MiddleButton):
            self._pan_last = None
            self.setCursor(Qt.CrossCursor)

    def wheelEvent(self, e):
        f = self.ZOOM_STEP if e.angleDelta().y() > 0 else 1 / self.ZOOM_STEP
        self._zoom_at(e.position(), f)

    def mouseDoubleClickEvent(self, e):
        self.reset_zoom()

    # ------------------------------------------------------------ painting
    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), Qt.black)

        if self._pixmap is None:
            p.setPen(QColor("#aaa"))
            p.drawText(self.rect(), Qt.AlignCenter, "Drag & drop a video file here")
            return

        # smooth when shrinking, nearest-neighbour when magnifying (see real pixels)
        p.setRenderHint(QPainter.SmoothPixmapTransform, self._scale() < 1.0)
        p.drawPixmap(self._target_rect(), self._pixmap, self._view)

        # --- flags ---
        if self._flags:
            p.setRenderHint(QPainter.Antialiasing, True)
            p.save()
            p.setClipRect(self._target_rect())  # don't draw outside the image
            for pt in self._flags:
                w = self._to_widget(pt)  # bottom of the pole = exact spot
                top = QPointF(w.x(), w.y() - 24)
                p.setPen(QPen(QColor(255, 255, 255), 2))
                p.drawLine(w, top)  # pole
                p.setPen(QPen(QColor(0, 0, 0), 1))
                p.setBrush(QColor(255, 60, 60))
                p.drawPolygon(
                    QPolygonF(
                        [
                            top,
                            QPointF(w.x() + 16, w.y() - 18),
                            QPointF(w.x(), w.y() - 12),
                        ]
                    )
                )  # pennant
                p.setBrush(QColor(255, 255, 255))
                p.drawEllipse(w, 2.5, 2.5)  # dot marking the exact point
            p.restore()

        # --- rubber band ---
        if self._sel_start is not None:
            pen = QPen(QColor(255, 255, 255), 1, Qt.DashLine)
            p.setPen(pen)
            p.setBrush(QColor(255, 255, 255, 40))
            p.drawRect(QRectF(self._sel_start, self._sel_now).normalized())


class VideoFrameWidget(QWidget):
    """Drag-and-drop video viewer with frame stepping and frame jumping."""

    frameChanged = Signal(int)  # emitted whenever the displayed frame changes
    videoLoaded = Signal(str)

    def __init__(self, inputWidget, parent=None):
        super().__init__(parent)
        self.inputWidget = inputWidget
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
        self.display = ZoomableVideoDisplay()

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 0)
        self.slider.valueChanged.connect(self.seek)

        self.btn_back5 = QPushButton("⏪ -5")
        self.btn_back1 = QPushButton("◀ -1")
        self.btn_play = QPushButton("▶ Play")
        self.btn_fwd1 = QPushButton("+1 ▶")
        self.btn_fwd5 = QPushButton("+5 ⏩")

        self.btn_speedup2x = QPushButton("+2x")
        self.btn_speeddown2x = QPushButton("-2x")

        self.btn_back5.clicked.connect(lambda: self.step(-5))
        self.btn_back1.clicked.connect(lambda: self.step(-1))
        self.btn_fwd1.clicked.connect(lambda: self.step(1))
        self.btn_fwd5.clicked.connect(lambda: self.step(5))
        self.btn_play.clicked.connect(self.toggle_play)
        self.btn_speedup2x.clicked.connect(lambda: self.set_playback_fps(2, "increase"))
        self.btn_speeddown2x.clicked.connect(
            lambda: self.set_playback_fps(2, "decrease")
        )

        self.spin = QSpinBox()
        self.spin.setRange(0, 0)
        self.spin.setKeyboardTracking(False)  # only fire on Enter / focus loss / arrows
        self.spin.setMinimumWidth(90)
        self.spin.valueChanged.connect(self.seek)
        self.total_label = QLabel("/ 0")
        self.time_label = QLabel("0.000 s")
        self.time_label.setMinimumWidth(80)

        self.fps_label = QLabel(f"FPS : {self._fps}")

        controls = QHBoxLayout()
        controls.addWidget(self.btn_back5)
        controls.addWidget(self.btn_back1)
        controls.addWidget(self.btn_play)
        controls.addWidget(self.btn_fwd1)
        controls.addWidget(self.btn_fwd5)
        controls.addStretch(1)
        controls.addWidget(self.btn_speeddown2x)
        controls.addWidget(self.btn_speedup2x)
        controls.addWidget(self.fps_label)
        controls.addWidget(self.btn_play)
        controls.addStretch(1)
        controls.addWidget(QLabel("Frame:"))
        controls.addWidget(self.spin)
        controls.addWidget(self.total_label)
        controls.addSpacing(12)
        controls.addWidget(self.time_label)

        self.checkpoint_label = QLabel("")

        checkpoints = QVBoxLayout()
        self.checkpointsContainer = []
        for checkpointLabel, checkpoint in videoStepFrameMap.items():
            button = QPushButton(checkpointLabel)

            # Extract the frame value safely for this specific iteration
            target_frame = checkpoint["frame"]
            stepNum = checkpoint["step"]
            highlightFlag = checkpoint["highlight"]
            if highlightFlag:
                button.setStyleSheet("background-color: #2D3C59; color: white;")

            # Use default arguments (f=target_frame) to "capture" the value right now
            button.clicked.connect(lambda checked=False, f=target_frame: self.seek(f))
            button.clicked.connect(
                lambda checked=False, f=checkpointLabel: (
                    self.inputWidget.set_operation_combo(f)
                )
            )
            button.clicked.connect(
                lambda checked=False, f=checkpointLabel: self.checkpoint_label.setText(
                    f
                )
            )
            button.clicked.connect(
                lambda checked=False, f=stepNum: self.inputWidget.stepSpin.setValue(f)
            )
            checkpoints.addWidget(button)
            self.checkpointsContainer.append(button)

        self.info_label = QLabel("No video loaded")
        self.info_label.setStyleSheet("color: gray;")
        self.zoom_info_label = QLabel(
            "drag-rect : zoom rectangle | double-left-click : reset zoom | "
            "mouse-wheel : zoom in/out | right-click drag : pan | "
            "F : add flag | R : clear flags | space : toggle play/pause | "
            "left-right : +/- 1 frame | (shift) left-right : +/- 5 frame"
        )
        self.zoom_info_label.setStyleSheet("color: gray;")

        self.toggleTableButton = QPushButton("Hide Table")

        layout = QGridLayout(self)
        layout.addWidget(self.display, 0, 0)
        layout.addWidget(self.slider, 1, 0)
        layout.addLayout(controls, 2, 0)
        layout.addWidget(self.info_label, 3, 0)
        layout.addWidget(self.checkpoint_label, 3, 1)
        layout.addWidget(self.zoom_info_label, 4, 0)
        layout.addWidget(self.toggleTableButton, 4, 1)
        layout.addLayout(checkpoints, 0, 1)

    def _build_shortcuts(self):
        def sc(seq, fn, repeat=True):
            s = QShortcut(QKeySequence(seq), self)
            s.setContext(Qt.WindowShortcut)
            s.setAutoRepeat(repeat)
            s.activated.connect(fn)

        sc("Left", lambda: self.step(-1))
        sc("Right", lambda: self.step(1))
        sc("Shift+Left", lambda: self.step(-5))
        sc("Shift+Right", lambda: self.step(5))
        sc("Space", self.toggle_play)
        # no auto-repeat so holding the key doesn't spray flags
        sc("F", self.display.add_flag_at_cursor, repeat=False)
        sc("R", self.display.clear_flags, repeat=False)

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

        self.display.clear_flags()  # flags belong to the previous video

        self.last = max(self._frame_count - 1, 0)
        for w in (self.slider, self.spin):
            w.blockSignals(True)
            w.setRange(0, self.last)
            w.blockSignals(False)
        self.total_label.setText(f"/ {self.last}")

        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.info_label.setText(
            f"{path}   |   {w}x{h}   |   {self._fps:.3f} fps   |   {self._frame_count} frames"
        )

        self._set_controls_enabled(True)
        self.seek(0)

        chipID = Path(path).name[:7]
        self.videoLoaded.emit(chipID)

        return True

    def seek(self, frame: int):
        """Display an exact frame number (0-based)."""
        # small hack to set to offload frame
        if frame == -1:
            frame = self.last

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
            self.set_playback_fps(1, "increase")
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

    def set_playback_fps(self, scale: int, increaseDecrease: str) -> None:
        if increaseDecrease == "increase":
            self._fps = self._fps * scale
        elif increaseDecrease == "decrease":
            self._fps = self._fps / scale

        interval = int(1000 / self._fps) if self._fps > 0 else 33
        timerTimeout = max(interval, 1)
        self._timer.start(timerTimeout)
        print(f"current fps : {self._fps}")
        print(f"current timeout : {timerTimeout}")

        self.fps_label.setText(f"FPS : {self._fps}")
