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
from PySide6 import QtWidgets
from PySide6.QtWidgets import QApplication, QMainWindow

from video_annotations.gui.widgets.video_widget import VideoFrameWidget
from video_annotations.gui.widgets.input_widget import InputWidget
from video_annotations.gui.viewmodels.input_viewmodel import InputViewModel


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Experiment Controller")
        self.setMinimumSize(1800, 1000)

        # 1. Create a central widget container
        central_widget = QtWidgets.QWidget(self)
        self.setCentralWidget(central_widget)

        # 2. Create the layout and assign it to the central widget
        layout = QtWidgets.QHBoxLayout(central_widget)

        # 3. Initialize your custom widgets
        self.videoFrameWidget = VideoFrameWidget()
        self.inputViewModel = InputViewModel()
        self.inputWidget = InputWidget(self.inputViewModel)

        # 4. Add them to the layout
        layout.addWidget(self.videoFrameWidget)
        layout.addWidget(self.inputWidget)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    mainWindow = MainWindow()
    mainWindow.show()
    sys.exit(app.exec())
