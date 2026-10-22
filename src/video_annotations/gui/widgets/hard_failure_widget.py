import sys
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QComboBox,
    QCheckBox,
    QPushButton,
    QScrollArea,
)


class HardFailureWidget(QWidget):
    """A single row widget representing one dictionary entry."""

    def __init__(self, data: dict = None, parent=None):
        super().__init__(parent)
        self.available_types = []

        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)

        # 1. Location -> QLabel
        self.location_label = QLabel()
        layout.addWidget(self.location_label)

        # self.parentIssueLabel = QLabel()
        # layout.addWidget(self.parentIssueLabel)

        # 2. Issue Type -> QComboBox
        self.combo_box = QComboBox()
        self.combo_box.addItems(self.available_types)
        layout.addWidget(self.combo_box)

        # 3. Hard-failure -> QCheckBox
        self.checkbox = QCheckBox("Hard Failure")
        layout.addWidget(self.checkbox)

        self.data = data
        if data:
            self.load(data)

    def load(self, data: dict):
        location_text = data.get("droplet_id", "Unknown")
        self.location_label.setText(f"{location_text}")

        # parentIssueID = data.get("root_issue_id", "Unknown")
        # self.parentIssueLabel.setText(f"{parentIssueID}")

        current_issue = data.get("issue_type", "")
        if current_issue and current_issue not in self.available_types:
            self.combo_box.addItem(current_issue)
        self.combo_box.setCurrentText(current_issue)

        self.checkbox.setChecked(data.get("is_hard_failure", False))

    def get_data(self) -> dict:
        return {
            "droplet_id": self.location_label.text(),
            "issue_type": self.combo_box.currentText(),
            "is_hard_failure": self.checkbox.isChecked(),
            "run_id": self.data["run_id"],
            "chip_id": self.data["chip_id"],
            "root_issue_id": self.data["root_issue_id"],
        }


class HardFailureListWidget(QWidget):
    """A container widget that holds multiple IssueWidgets in a scrollable list."""

    def __init__(self, vm, parent=None):
        super().__init__(parent)
        self.vm = vm
        self.runID = ""
        self.chipID = ""

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Scroll area to handle many entries gracefully
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)

        # Container widget inside the scroll area
        self.container_widget = QWidget()
        self.rows_layout = QVBoxLayout(self.container_widget)
        self.rows_layout.addStretch()  # Pushes rows to the top

        self.scroll_area.setWidget(self.container_widget)

        self.generateHardFailures = QPushButton("Generate")
        self.generateHardFailures.clicked.connect(self.vm.generate_hard_failure_data)

        self.clearButton = QPushButton("Clear")
        self.clearButton.clicked.connect(self.clear)

        buttonLayout = QHBoxLayout()

        main_layout.addWidget(self.scroll_area)
        buttonLayout.addWidget(self.generateHardFailures)
        buttonLayout.addWidget(self.clearButton)
        main_layout.addLayout(buttonLayout)

        # Track individual row widgets
        self.issue_widgets = []

    def clear(self):
        for widget in self.issue_widgets:
            self.rows_layout.removeWidget(widget)
            widget.deleteLater()
        self.issue_widgets.clear()

        self.runID = ""
        self.chipID = ""

    def load(self, data_list: list[dict]):
        """Clears existing entries and loads a new list of dictionaries."""
        # 1. Clear old widgets safely
        self.clear()

        # 2. Create and add new widgets for each item in the list
        for data in data_list:
            issue_widget = HardFailureWidget(data)
            # Insert right before the stretch item (at the end)
            self.rows_layout.insertWidget(self.rows_layout.count() - 1, issue_widget)
            self.issue_widgets.append(issue_widget)

    def set_run_chip_ids(self, runID, chipID):
        self.runID = runID
        self.chipID = chipID

    def get_data(self) -> list[dict]:
        """Returns a list of dictionaries representing the current state of all rows."""
        hardFailureDatas = [widget.get_data() for widget in self.issue_widgets]

        allLocations = [f"{c}{r}" for r in range(1, 7) for c in "ABCDEFGH"]

        dataKeep = []
        dropletIDsUsed = []
        for hardFailureData in hardFailureDatas:
            if hardFailureData["is_hard_failure"]:
                dataKeep.append(hardFailureData)
                dropletIDsUsed.append(hardFailureData["droplet_id"])

        for location in allLocations:
            if location not in dropletIDsUsed:
                hardFailureData = {
                    "droplet_id": location,
                    "issue_type": None,
                    "is_hard_failure": False,
                    "run_id": self.runID,
                    "chip_id": self.chipID,
                    "root_issue_id": None,
                }
                dataKeep.append(hardFailureData)

        return dataKeep, dropletIDsUsed
