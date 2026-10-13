from PySide6 import QtWidgets, QtCore

from video_annotations.gui.widgets.grid_widget import SelectableGrid
from video_annotations.utils.video_step_frame_map import videoStepFrameMap


class InputWidget(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.build_ui()
        self.setMaximumWidth(500)

    def build_ui(self):
        layout = QtWidgets.QVBoxLayout()

        self.grid = SelectableGrid(headers=["A", "B", "C", "D", "E", "F", "G", "H"])
        self.operationCombo = QtWidgets.QComboBox()
        self.operationCombo.addItems(videoStepFrameMap.keys())

        self.dropletTypeCombo = QtWidgets.QComboBox()
        self.dropletTypeCombo.addItems(
            ["loading", "cell", "left-LE", "right-LE", "tri-drop"]
        )

        layout.addWidget(self.grid)
        layout.addWidget(self.dropletTypeCombo)
        layout.addWidget(self.operationCombo)

        self.setLayout(layout)
