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
from video_annotations.gui.widgets.table_widget import DictTableWidget
from video_annotations.gui.widgets.graph_widget import GraphControllerWidget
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
        layout = QtWidgets.QGridLayout(central_widget)

        # 3. Initialize your custom widgets
        self.videoFrameWidget = VideoFrameWidget()
        self.inputViewModel = InputViewModel()
        self.inputWidget = InputWidget(self.inputViewModel)
        self.issueTable = DictTableWidget()
        self.issueTable.row_deleted.connect(self.inputViewModel.delete_issue)
        self.inputViewModel.on_issue_deleted_from_vm.connect(
            self.issueTable.delete_row_by_id
        )
        self.inputWidget.on_append_issue_table.connect(self.issueTable.append_data)
        self.issueTable.id_clicked.connect(
            self.inputWidget.parentIssueCombo.setCurrentText
        )
        self.graphControlWidget = GraphControllerWidget(self.inputViewModel)
        self.inputWidget.on_append_issue_ids.connect(self.graphControlWidget.reload)
        self.inputViewModel.on_all_issues_deleted_from_vm.connect(
            self.graphControlWidget.reload
        )
        self.graphControlWidget.graph.nodeClicked.connect(
            self.inputWidget.parentIssueCombo.setCurrentText
        )
        self.graphControlWidget.graph.nodeClicked.connect(
            self.issueTable.select_row_by_id
        )

        # 4. Add them to the layout
        layout.addWidget(self.videoFrameWidget, 0, 0)
        layout.addWidget(self.inputWidget, 0, 1)
        layout.addWidget(self.issueTable, 1, 0)
        layout.addWidget(self.graphControlWidget, 1, 1)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    mainWindow = MainWindow()
    mainWindow.show()
    sys.exit(app.exec())
