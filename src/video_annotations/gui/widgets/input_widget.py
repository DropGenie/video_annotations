from PySide6 import QtWidgets, QtCore

from video_annotations.gui.widgets.grid_widget import SelectableGrid
from video_annotations.utils.video_step_frame_map import videoStepFrameMap


class IssueInputDialog(QtWidgets.QDialog):
    def __init__(self, data, headers, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Select Item")
        self.resize(500, 500)

        layout = QtWidgets.QVBoxLayout(self)

        # Setup Table
        self.table = QtWidgets.QTableWidget(len(data), len(headers), self)
        self.table.setHorizontalHeaderLabels(headers)
        self.table.setSelectionBehavior(QtWidgets.QTableWidget.SelectRows)
        self.table.setSelectionMode(QtWidgets.QTableWidget.SingleSelection)
        self.table.horizontalHeader().setStretchLastSection(True)

        # Populate Table
        for row_idx, row_data in enumerate(data):
            for col_idx, text in enumerate(row_data):
                self.table.setItem(
                    row_idx, col_idx, QtWidgets.QTableWidgetItem(str(text))
                )

        form_layout = QtWidgets.QFormLayout()
        self.input_field = QtWidgets.QLineEdit(self)
        form_layout.addRow("New issue to add:", self.input_field)

        layout.addWidget(self.table)
        layout.addLayout(form_layout)

        # Standard OK / Cancel buttons
        self.button_box = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel, self
        )
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        layout.addWidget(self.button_box)

    def get_issue_text(self):
        """Returns the text entered by the user."""
        return self.input_field.text().strip()


class InputWidget(QtWidgets.QWidget):
    on_get_all_issues = QtCore.Signal()
    on_append_issue = QtCore.Signal(str, str)

    def __init__(self, vm, parent=None):
        super().__init__(parent)
        self.vm = vm
        self.allIssuesMap = {}
        self.build_ui()
        self.connect_signals()
        self.get_all_issues()
        self.setMaximumWidth(500)

    def build_ui(self):
        layout = QtWidgets.QVBoxLayout()

        self.grid = SelectableGrid(headers=["A", "B", "C", "D", "E", "F", "G", "H"])
        self.operationCombo = QtWidgets.QComboBox()
        self.operationCombo.addItems(videoStepFrameMap.keys())
        self.operationCombo.currentTextChanged.connect(self.set_issue_combo)

        formLayout = QtWidgets.QFormLayout()
        self.dropletTypeCombo = QtWidgets.QComboBox()
        self.dropletTypeCombo.addItems(
            ["loading", "cell", "left-LE", "right-LE", "tri-drop"]
        )
        self.issueCombo = QtWidgets.QComboBox()
        self.issueButton = QtWidgets.QPushButton("+")
        self.issueButton.clicked.connect(self.append_issue)
        self.parentIssueCombo = QtWidgets.QComboBox()
        self.parentIssueCombo.addItems(["NA"])

        self.isRootCheckbox = QtWidgets.QCheckBox("is_root")
        self.isMismatchCheckbox = QtWidgets.QCheckBox("is_affected_by_mismatch")
        self.notesEdit = QtWidgets.QPlainTextEdit(self)
        self.notesEdit.setPlaceholderText("Type your notes here...")

        self.submitIssue = QtWidgets.QPushButton("Submit Issue")
        self.submitIssue.clicked.connect(self.submit_issue)

        issueLayout = QtWidgets.QHBoxLayout()
        issueLayout.addWidget(self.issueButton)
        issueLayout.addWidget(self.issueCombo)
        layout.addWidget(self.grid)
        formLayout.addRow("type: ", self.dropletTypeCombo)
        formLayout.addRow("operation: ", self.operationCombo)
        formLayout.addRow("issue: ", issueLayout)
        formLayout.addRow("parent-issue: ", self.parentIssueCombo)
        formLayout.addRow("", self.isRootCheckbox)
        formLayout.addRow("", self.isMismatchCheckbox)
        formLayout.addRow("notes: ", self.notesEdit)
        layout.addLayout(formLayout)
        layout.addWidget(self.submitIssue)

        self.setLayout(layout)

    def connect_signals(self):
        self.on_get_all_issues.connect(self.vm.get_all_issues)
        self.on_append_issue.connect(self.vm.append_issue)
        self.vm.on_issue_combo_downloaded.connect(self.set_all_issues)

    def get_all_issues(self):
        self.on_get_all_issues.emit()

    def set_all_issues(self, allIssuesMap):
        self.allIssuesMap = allIssuesMap
        self.set_issue_combo(self.operationCombo.currentText())

    def get_proper_operation_text(self, operationText):
        if operationText != "cells-le-check":
            if "cell" in operationText:
                operationText = "cells-dispensed"
            elif "le" in operationText:
                operationText = "le-dispensed"

        print("OPS : ", operationText)

        return operationText

    def set_issue_combo(self, operationText):
        self.issueCombo.clear()
        try:
            operationText = self.get_proper_operation_text(operationText)
            self.issueCombo.addItems(self.allIssuesMap[operationText])
        except KeyError:
            print("key doesnt exist")

    def append_issue(self):
        data = [[self.issueCombo.itemText(i)] for i in range(self.issueCombo.count())]
        header = ["issue"]
        dialog = IssueInputDialog(data, header, self)
        if dialog.exec() == QtWidgets.QDialog.Accepted:
            issue = dialog.get_issue_text()

            operationText = self.operationCombo.currentText()
            operationText = self.get_proper_operation_text(operationText)

            existingIssues = self.allIssuesMap[operationText]
            if issue:
                if issue not in existingIssues:
                    print(f"User entered: {issue}")
                    self.on_append_issue.emit(issue, operationText)
                else:
                    print("already exists")

    def submit_issue(self):
        locations = self.grid.get_checked_cells()
        operationText = self.operationCombo.currentText()
        operationText = self.get_proper_operation_text(operationText)
        typeText = self.dropletTypeCombo.currentText()
        issueText = self.issueCombo.currentText()
        parentIssue = self.parentIssueCombo.currentText()
        isRoot = self.isRootCheckbox.isChecked()
        isMismatchAffected = self.isMismatchCheckbox.isChecked()
        notesText = self.notesEdit.toPlainText()

        data = {
            "locations": locations,
            "operation": operationText,
            "type": typeText,
            "issue": issueText,
            "parent-issue": parentIssue,
            "is_root": isRoot,
            "is_mismatch": isMismatchAffected,
            "notes": notesText,
        }

        self.grid.clear()
        self.isRootCheckbox.setChecked(False)
        self.isMismatchCheckbox.setChecked(False)
        self.parentIssueCombo.setCurrentText("NA")
        self.notesEdit.clear()

        print(data)
