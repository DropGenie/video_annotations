from PySide6 import QtWidgets, QtCore

from video_annotations.gui.widgets.grid_widget import SelectableGrid
from video_annotations.gui.models.input_model import Issue
from video_annotations.utils.video_step_frame_map import videoStepFrameMap
from video_annotations.gui.widgets.graph_widget import GraphControllerWidget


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
    on_get_all_issues_options = QtCore.Signal()
    on_append_issue_option = QtCore.Signal(str, str)
    on_append_issue_table = QtCore.Signal(dict, list)
    on_append_issue = QtCore.Signal(object)
    on_append_issue_ids = QtCore.Signal()

    def __init__(self, vm, parent=None):
        super().__init__(parent)
        self.vm = vm
        self.allIssuesMap = {}
        self.build_ui()
        self.connect_signals()
        self.get_all_issues_options()
        self.setMaximumWidth(500)

    def build_ui(self):
        layout = QtWidgets.QVBoxLayout()

        self.grid = SelectableGrid(headers=["A", "B", "C", "D", "E", "F", "G", "H"])
        self.operationCombo = QtWidgets.QComboBox()
        self.operationCombo.addItems(videoStepFrameMap.keys())
        self.operationCombo.currentTextChanged.connect(self.set_issue_combo)
        self.operationCombo.currentTextChanged.connect(self.set_type_combo)

        self.dropletTypeCombo = QtWidgets.QComboBox()
        self.dropletTypeCombo.addItems(["NA", "loading", "cell", "LE", "tri-drop"])
        self.issueCombo = QtWidgets.QComboBox()
        self.issueButton = QtWidgets.QPushButton("+")
        self.issueButton.clicked.connect(self.append_issue_option)

        self.graphControlWidget = GraphControllerWidget(self.vm)

        self.parentIssueLabel = QtWidgets.QLabel()

        self.isRootCheckbox = QtWidgets.QCheckBox("is_root")
        self.isRootCheckbox.toggled.connect(self.on_is_root_toggled)
        self.isRootCheckbox.setChecked(True)
        self.isRootCheckbox.setStyleSheet("""
            QCheckBox {
                font-size: 16px; /* Makes the label text larger */
                spacing: 8px;    /* Adds space between the box and the text */
            }
            QCheckBox::indicator {
                width: 22px;     /* Makes the checkbox box wider */
                height: 22px;    /* Makes the checkbox box taller */
            }
        """)

        self.isMismatchCheckbox = QtWidgets.QCheckBox("is_affected_by_mismatch")
        self.notesEdit = QtWidgets.QPlainTextEdit(self)
        self.notesEdit.setPlaceholderText("Type your notes here...")
        # self.notesEdit.setMinimumHeight(200)
        self.notesEdit.setFixedHeight(100)
        self.stepSpin = QtWidgets.QSpinBox()
        self.stepSpin.setRange(1, 10000)

        self.runIDEdit = QtWidgets.QLineEdit("")
        self.runIDEdit.setPlaceholderText("Run ID ...")

        self.chipIDEdit = QtWidgets.QLineEdit("")
        self.chipIDEdit.setPlaceholderText("Chip ID ...")

        line = QtWidgets.QFrame()
        line.setFrameShape(QtWidgets.QFrame.Shape.HLine)
        line.setFrameShadow(QtWidgets.QFrame.Shadow.Sunken)
        line.setStyleSheet("background-color: #cbd5e1; height: 4px; max-height: 4px;")

        line1 = QtWidgets.QFrame()
        line1.setFrameShape(QtWidgets.QFrame.Shape.HLine)
        line1.setFrameShadow(QtWidgets.QFrame.Shadow.Sunken)
        line1.setStyleSheet("background-color: #cbd5e1; height: 4px; max-height: 4px;")

        self.submitIssue = QtWidgets.QPushButton("Submit Issue")
        self.submitIssue.clicked.connect(self.submit_issue)
        self.submitIssue.setMinimumHeight(50)

        issueLayout = QtWidgets.QHBoxLayout()
        issueLayout.addWidget(self.issueButton)
        issueLayout.addWidget(self.issueCombo)
        formLayout = QtWidgets.QFormLayout()
        formLayout.setFormAlignment(
            QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter
        )
        form1Layout = QtWidgets.QFormLayout()
        form2Layout = QtWidgets.QFormLayout()

        formLayout.addRow("operation: ", self.operationCombo)
        formLayout.addRow("type: ", self.dropletTypeCombo)
        formLayout.addRow("step", self.stepSpin)

        form1Layout.addRow("parent-issue: ", self.parentIssueLabel)

        form2Layout.addRow("issue: ", issueLayout)
        form2Layout.addRow("", self.isMismatchCheckbox)
        form2Layout.addRow("notes: ", self.notesEdit)

        subLayout = QtWidgets.QHBoxLayout()
        subLayout.addWidget(self.grid)
        subLayout.addLayout(formLayout)
        subLayout.setAlignment(formLayout, QtCore.Qt.AlignmentFlag.AlignVCenter)

        sub1Layout = QtWidgets.QGridLayout()
        sub1Layout.addWidget(self.graphControlWidget, 0, 0)
        sub1Layout.addWidget(self.isRootCheckbox, 0, 1)
        sub1Layout.addLayout(form1Layout, 1, 0, 2, 0)

        layout.addWidget(self.runIDEdit)
        layout.addWidget(self.chipIDEdit)
        layout.addWidget(line)
        layout.addLayout(subLayout)
        layout.addLayout(sub1Layout)
        layout.addWidget(line1)
        layout.addLayout(form2Layout)
        layout.addWidget(self.submitIssue)

        self.setLayout(layout)

    def set_issue_parent(self):
        self.issueCombo.setCurrentText("parent")

    def set_operation_combo(self, frameTitle):
        self.operationCombo.setCurrentText(frameTitle)

    def on_is_root_toggled(self, checked: bool):
        if checked:
            self.parentIssueLabel.setText("NA")

    def connect_signals(self):
        self.on_get_all_issues_options.connect(self.vm.get_all_issues_options)
        self.on_append_issue_option.connect(self.vm.append_issue_option)
        self.vm.on_issue_combo_downloaded.connect(self.set_all_issues)
        self.on_append_issue.connect(self.vm.append_issue)
        self.on_append_issue_ids.connect(self.vm.get_all_issues_id)
        self.vm.on_get_issue_ids.connect(self.set_parent_issue_combo)

    def get_all_issues_options(self):
        self.on_get_all_issues_options.emit()

    def set_all_issues(self, allIssuesMap):
        self.allIssuesMap = allIssuesMap
        self.set_issue_combo(self.operationCombo.currentText())

    def get_proper_operation_text(self, operationText):
        if operationText != "cells-le-check":
            if "cell" in operationText:
                operationText = "cells-dispensed"
            elif "le" in operationText:
                operationText = "le-dispensed"

        return operationText

    def set_issue_combo(self, operationText):
        self.issueCombo.clear()
        try:
            operationText = self.get_proper_operation_text(operationText)
            self.issueCombo.addItems(self.allIssuesMap[operationText] + ["parent"])
        except KeyError:
            print("key doesnt exist")

    def set_type_combo(self, operationText):
        self.dropletTypeCombo.setCurrentText(
            videoStepFrameMap[operationText]["droplet-type"]
        )

    def set_parent_issue_combo(self, issueIds):
        pass
        # self.parentIssueLabel.clear()
        # self.parentIssueLabel.addItems(issueIds + ["NA"])

    def append_issue_option(self):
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
                    self.on_append_issue_option.emit(issue, operationText)
                else:
                    print("already exists")

    def submit_issue(self):
        locations = self.grid.get_checked_cells()
        operationText = self.operationCombo.currentText()
        operationText = self.get_proper_operation_text(operationText)
        typeText = self.dropletTypeCombo.currentText()
        issueText = self.issueCombo.currentText()
        parentIssueID = self.parentIssueLabel.text()
        isRoot = self.isRootCheckbox.isChecked()
        isMismatchAffected = self.isMismatchCheckbox.isChecked()
        notesText = self.notesEdit.toPlainText()
        stepNum = self.stepSpin.value()
        runID = self.runIDEdit.text()
        chipID = self.chipIDEdit.text()

        if isRoot and parentIssueID != "NA":
            QtWidgets.QMessageBox.warning(
                self, "Warning", "cannot be root and have a parent"
            )
            return

        if not isRoot and parentIssueID == "NA":
            QtWidgets.QMessageBox.warning(
                self, "Warning", "cannot not be root and have no parent"
            )
            return

        for location in locations:
            issue = Issue.generate(
                location[0],
                location,
                operationText,
                typeText,
                issueText,
                None if parentIssueID == "NA" else parentIssueID,
                isRoot,
                isMismatchAffected,
                notesText,
                stepNum,
                runID,
                chipID,
            )
            issueData, keyOrder = issue.get_dict()
            self.on_append_issue_table.emit(issueData, keyOrder)
            self.on_append_issue.emit(issue)

            if parentIssueID != "NA":
                self.vm.append_children(self.vm.issues[parentIssueID], issue)

        self.on_append_issue_ids.emit()

        self.grid.clear()
        self.isRootCheckbox.setChecked(True)
        self.isMismatchCheckbox.setChecked(False)
        self.parentIssueLabel.setText("NA")
        self.notesEdit.clear()
