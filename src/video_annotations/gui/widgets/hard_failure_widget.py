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
        self.available_types = [
            "something",
            "alignment_error",
            "surface_defect",
            "dimension_out_of_spec",
        ]

        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)

        # 1. Location -> QLabel
        self.location_label = QLabel()
        layout.addWidget(self.location_label)

        self.parentIssueLabel = QLabel()
        layout.addWidget(self.parentIssueLabel)

        # 2. Issue Type -> QComboBox
        self.combo_box = QComboBox()
        self.combo_box.addItems(self.available_types)
        layout.addWidget(self.combo_box)

        # 3. Hard-failure -> QCheckBox
        self.checkbox = QCheckBox("Hard Failure")
        layout.addWidget(self.checkbox)

        if data:
            self.load(data)

    def load(self, data: dict):
        location_text = data.get("location", "Unknown")
        self.location_label.setText(f"{location_text}")

        parentIssueID = data.get("parent_issue_id", "Unknown")
        self.parentIssueLabel.setText(f"{parentIssueID}")

        current_issue = data.get("issue_type", "")
        if current_issue and current_issue not in self.available_types:
            self.combo_box.addItem(current_issue)
        self.combo_box.setCurrentText(current_issue)

        self.checkbox.setChecked(data.get("is_hard_failure", False))

    def get_data(self) -> dict:
        location_text = self.location_label.text().replace("Location: ", "")
        return {
            "location": location_text,
            "issue_type": self.combo_box.currentText(),
            "is_hard_failure": self.checkbox.isChecked(),
        }


class HardFailureListWidget(QWidget):
    """A container widget that holds multiple IssueWidgets in a scrollable list."""

    def __init__(self, vm, parent=None):
        super().__init__(parent)
        self.vm = vm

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

    def get_data(self) -> list[dict]:
        """Returns a list of dictionaries representing the current state of all rows."""
        return [widget.get_data() for widget in self.issue_widgets]


# --- Example Usage / Test Window ---
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Multi-Entry Issue List Example")
        self.resize(500, 300)

        main_layout = QVBoxLayout(self)

        # Initial list of dictionaries
        initial_data = [
            {"location": "A1", "issueType": "something", "hard-failure": True},
            {"location": "A2", "issueType": "surface_defect", "hard-failure": False},
            {
                "location": "B1",
                "issueType": "dimension_out_of_spec",
                "hard-failure": True,
            },
        ]

        # Instantiate our multi-entry list widget
        self.issue_list_widget = HardFailureListWidget(initial_data)
        main_layout.addWidget(self.issue_list_widget)

        # Buttons for testing
        btn_layout = QHBoxLayout()

        self.submit_btn = QPushButton("Get All Data List")
        self.submit_btn.clicked.connect(self.print_data)
        btn_layout.addWidget(self.submit_btn)

        self.load_btn = QPushButton("Load Completely New List")
        self.load_btn.clicked.connect(self.load_new_list)
        btn_layout.addWidget(self.load_btn)

        main_layout.addLayout(btn_layout)

    def print_data(self):
        all_data = self.issue_list_widget.get_data()
        print("Current List of Dictionaries:", all_data)

    def load_new_list(self):
        # A completely different list to test clearing and reloading
        new_data = [
            {"location": "C5", "issueType": "alignment_error", "hard-failure": False},
            {"location": "C6", "issueType": "something", "hard-failure": True},
        ]
        self.issue_list_widget.load(new_data)
        print("Loaded new list into widget!")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
