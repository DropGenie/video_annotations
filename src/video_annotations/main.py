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
from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox
from PySide6.QtCore import Qt

from video_annotations.utils.supabase_tools import SupabaseDataManager
from video_annotations.gui.widgets.video_widget import VideoFrameWidget
from video_annotations.gui.widgets.input_widget import InputWidget
from video_annotations.gui.widgets.table_widget import DictTableWidget
from video_annotations.gui.widgets.hard_failure_widget import HardFailureListWidget
from video_annotations.gui.viewmodels.input_viewmodel import InputViewModel

splitter_style = """
    QSplitter::handle {
        background-color: #cbd5e1; /* A distinct, visible gray/blue color */
    }
    QSplitter::handle:horizontal {
        width: 4px; /* Makes vertical dividers wider and easier to click */
    }
    QSplitter::handle:vertical {
        height: 4px; /* Makes horizontal dividers taller and easier to click */
    }
    QSplitter::handle:hover {
        background-color: #3b82f6; /* Turns bright blue when the user hovers over it */
    }
"""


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
        self.inputViewModel = InputViewModel()
        self.inputWidget = InputWidget(self.inputViewModel)
        self.issueTable = DictTableWidget()
        self.videoFrameWidget = VideoFrameWidget(self.inputWidget)
        self.hardFailureListWidget = HardFailureListWidget(self.inputViewModel)
        self.submitButton = QtWidgets.QPushButton("Submit")
        self.submitButton.setMinimumHeight(50)

        # ... (all your existing signal/slot connections remain the same) ...
        self.videoFrameWidget.videoLoaded.connect(self.inputWidget.chipIDEdit.setText)
        self.inputViewModel.on_hard_failures_generated.connect(
            self.hardFailureListWidget.load
        )
        self.issueTable.row_deleted.connect(self.inputViewModel.delete_issue)
        self.inputViewModel.on_issue_deleted_from_vm.connect(
            self.issueTable.delete_row_by_id
        )
        self.inputWidget.on_append_issue_table.connect(self.issueTable.append_data)
        self.issueTable.id_clicked.connect(self.inputWidget.parentIssueLabel.setText)
        self.inputWidget.on_append_issue_ids.connect(
            self.inputWidget.graphControlWidget.reload
        )
        self.inputViewModel.on_all_issues_deleted_from_vm.connect(
            self.inputWidget.graphControlWidget.reload
        )
        self.inputWidget.graphControlWidget.graph.nodeClicked.connect(
            self.inputWidget.parentIssueLabel.setText
        )
        self.inputWidget.graphControlWidget.graph.nodeClicked.connect(
            self.inputWidget.set_issue_parent
        )
        self.inputWidget.graphControlWidget.graph.nodeClicked.connect(
            self.issueTable.select_row_by_id
        )
        self.inputWidget.graphControlWidget.graph.nodeClicked.connect(
            lambda *args: self.inputWidget.isRootCheckbox.setChecked(False)
        )
        self.inputWidget.graphControlWidget.graph.nodeClicked.connect(
            self.select_grid_location
        )
        self.submitButton.clicked.connect(self.submit)
        self.inputWidget.on_append_issue_ids.connect(
            self.inputViewModel.generate_hard_failure_data
        )

        # 1. Create a horizontal splitter for the bottom row (issueTable + your new widget)
        bottom_splitter = QtWidgets.QSplitter(Qt.Horizontal)
        bottom_splitter.addWidget(self.issueTable)
        bottom_splitter.addWidget(
            self.hardFailureListWidget
        )  # Replace with your actual widget

        splitter = QtWidgets.QSplitter(Qt.Vertical)
        splitter.addWidget(self.videoFrameWidget)
        splitter.addWidget(bottom_splitter)

        bottom_splitter.setStyleSheet(splitter_style)
        splitter.setStyleSheet(splitter_style)

        mainSplitter = QtWidgets.QSplitter(Qt.Horizontal)
        mainSplitter.addWidget(splitter)
        mainSplitter.addWidget(self.inputWidget)

        # 4. Add them to the layout
        layout.addWidget(mainSplitter, 0, 0, 1, 1)  # spans 2 rows in col 0
        layout.addWidget(self.submitButton, 1, 0)

        # 5. Hook up a toggle signal/button (assuming inputWidget has or exposes a toggle button)
        # If the button lives in inputWidget, you can connect it like this:
        if hasattr(self.videoFrameWidget, "toggleTableButton"):
            self.videoFrameWidget.toggleTableButton.clicked.connect(
                self.toggle_issue_table
            )

    def submit(self):
        self.submitButton.setEnabled(False)

        if (
            self.inputWidget.runIDEdit.text() == ""
            or self.inputWidget.chipIDEdit.text() == ""
        ):
            QMessageBox.warning(
                self,
                "Error",  # Window title
                "Run ID or Chip ID is empty",  # Message text
            )
            self.submitButton.setEnabled(True)
            return

        # submit hard-failure data
        self.hardFailureListWidget.set_run_chip_ids(
            self.inputWidget.runIDEdit.text(), self.inputWidget.chipIDEdit.text()
        )
        hardFailureData, hardFailureDropletIds = self.hardFailureListWidget.get_data()
        if hardFailureDropletIds == []:
            reply = QMessageBox.question(
                self,
                "Confirmation",  # Window title
                "No hard failures detected, are you sure you want to proceed?",  # Question text
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,  # Buttons
                QMessageBox.StandardButton.No,  # Default focused button
            )

            # Check what the user clicked
            if reply == QMessageBox.StandardButton.No:
                print("User clicked NO")
                self.submitButton.setEnabled(True)
                return

        # submit detailed data
        issueTableData = self.issueTable.get_data()
        sdm = SupabaseDataManager()
        sdm.upload_data(issueTableData, "droplet-movement-issues-detailed")
        sdm.upload_data(hardFailureData, "droplet-movement-hard-failures")
        QMessageBox.information(
            self,
            "Submitted",  # Window title
            "Video Annotation for submitted !",  # Message text
        )

        # reset for next annotation
        self.hardFailureListWidget.clear()
        self.issueTable.clear()

        self.submitButton.setEnabled(True)

    def toggle_issue_table(self):
        """Toggle visibility of the issue table, causing the video frame to expand."""
        is_visible = self.issueTable.isVisible()
        self.issueTable.setVisible(not is_visible)

        # Optional: update button text if desired
        if hasattr(self.videoFrameWidget, "toggleTableButton"):
            btn = self.videoFrameWidget.toggleTableButton
            btn.setText("Show Table" if is_visible else "Hide Table")

    def select_grid_location(self, nodeId):
        self.inputWidget.grid.select_location(
            self.inputViewModel.issues[nodeId].droplet_id
        )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    mainWindow = MainWindow()
    mainWindow.show()
    sys.exit(app.exec())
