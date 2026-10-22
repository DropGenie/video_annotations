from PySide6.QtWidgets import (
    QHeaderView,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
)
from PySide6.QtCore import Signal, Qt


class DictTableWidget(QTableWidget):
    """A general-purpose QTableWidget that works with a list of dictionaries,
    using dictionary keys as column headers.

    Every row gets a delete button in a trailing column (one row is deleted
    per click). Pass deletable=False to hide the buttons.
    """

    MAX_COL_WIDTH = 200  # px; tweak to taste

    id_clicked = Signal(str)
    # Emitted just before a row is removed: (row_index, row_data_as_dict)
    row_deleted = Signal(dict)

    def __init__(self, parent=None, deletable: bool = True):
        super().__init__(parent)
        self._headers = []
        self._deletable = deletable

        # Connect the built-in cell click signal to our internal handler
        self.cellClicked.connect(self._on_cell_clicked)
        self.setMinimumWidth(800)
        # self.setWordWrap(True)

        header = self.horizontalHeader()
        # Makes every column stretch evenly to fill the width
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        # Automatically adjust the header height so multi-line wrapped text isn't cut off
        self.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )

    def _on_cell_clicked(self, row: int, col: int):
        """Internal handler to check if the clicked cell belongs to the 'id' column."""
        header_item = self.horizontalHeaderItem(col)
        if not header_item:
            return

        header_text = header_item.text().strip().lower()
        if header_text == "id":
            item = self.item(row, col)
            val = item.text() if item else ""
            # Emit the custom signal with the cell's value
            self.id_clicked.emit(val)

    # ------------------------------------------------------------------
    # Row deletion
    # ------------------------------------------------------------------
    def _delete_col(self) -> int:
        """Column index of the delete buttons (right after the data columns)."""
        return len(self._headers)

    def _make_delete_button(self) -> QPushButton:
        btn = QPushButton("✕")
        btn.setToolTip("Delete this row")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setFixedWidth(28)
        btn.clicked.connect(lambda _checked=False, b=btn: self._on_delete_clicked(b))
        return btn

    def _on_delete_clicked(self, button: QPushButton):
        """Works out which row the clicked button currently sits in.
        (Row indexes shift after deletions, so we look it up at click time.)"""
        row = self.indexAt(button.pos()).row()
        self.delete_row(row)

    def delete_row(self, row: int) -> bool:
        """Deletes a single row by index. Returns True if a row was removed."""
        if not (0 <= row < self.rowCount()):
            return False
        rowData = self._row_to_dict(row)
        self.removeRow(row)
        self.row_deleted.emit(rowData)
        return True

    def delete_row_by_id(self, targetIssueID: str) -> bool:
        """Deletes a single row by issue id. Returns True if a row was removed."""
        targetRow = None
        for row in range(self.rowCount()):
            issueID = self.item(row, self.idCol).text()
            if issueID == targetIssueID:
                targetRow = row

        if targetRow is not None:
            self.removeRow(targetRow)
            return True

        return False

    def select_row_by_id(self, targetIssueID: str) -> bool:
        targetRow = None
        for row in range(self.rowCount()):
            issueID = self.item(row, self.idCol).text()
            if issueID == targetIssueID:
                targetRow = row
                print(targetRow)

        if targetRow is not None:
            self.selectRow(targetRow)

    def _row_to_dict(self, row: int) -> dict:
        """Returns the data cells of a single row as a dictionary."""
        row_dict = {}
        for col, header in enumerate(self._headers):
            item = self.item(row, col)
            itemData = item.data(Qt.ItemDataRole.UserRole)
            row_dict[str(header)] = itemData if item else ""
        return row_dict

    # ------------------------------------------------------------------
    # Data loading
    # ------------------------------------------------------------------
    def _setup_columns(self):
        """Creates the data columns plus the trailing delete-button column."""
        labels = [str(h) for h in self._headers]
        if self._deletable:
            labels.append("")
        self.setColumnCount(len(labels))
        self.setHorizontalHeaderLabels(labels)
        # if self._deletable:
        #     self.horizontalHeader().setSectionResizeMode(
        #         self._delete_col(), QHeaderView.ResizeToContents
        #     )

    def load_data(self, data: list[dict]):
        """Clears existing data and loads a new list of dictionaries into the table."""
        self.clear_table()

        if not data:
            return

        # Extract headers from the keys of the first dictionary
        self._headers = list(data[0].keys())

        # get col idx of "id"
        try:
            self.idCol = self._headers.index("id")
        except ValueError:
            self.idCol = -1  # "id" was not found in the list

        self._setup_columns()
        self.setRowCount(len(data))

        for row_idx, row_dict in enumerate(data):
            self._fill_row(row_idx, row_dict)

    def append_data(self, data: dict | list[dict], keyOrder):
        """Appends one or more dictionaries to the bottom of the table.
        If the table is empty, it initializes the headers using the new data keys.
        """
        if not data:
            return

        # Normalize single dict into a list for uniform handling
        if isinstance(data, dict):
            rows_to_add = [data]
        else:
            rows_to_add = data

        # If table is currently empty, initialize headers from the incoming data
        if self.columnCount() == 0 and rows_to_add:
            self._headers = keyOrder
            try:
                self.idCol = self._headers.index("id")
            except ValueError:
                self.idCol = -1  # "id" was not found in the list
            self._setup_columns()

        # Insert rows at the end
        start_row = self.rowCount()
        new_row_count = start_row + len(rows_to_add)
        self.setRowCount(new_row_count)

        for i, row_dict in enumerate(rows_to_add):
            row_idx = start_row + i
            self._fill_row(row_idx, row_dict)

        # self._apply_sizing()

    def _fill_row(self, row_idx: int, row_dict: dict):
        """Helper method to populate a single row with dictionary values matching headers."""
        maxShowText = 15
        for col_idx, header in enumerate(self._headers):
            val = row_dict.get(header, "")
            textVal = str(val) if val is not None else ""
            item = QTableWidgetItem(textVal[:maxShowText])
            item.setToolTip(textVal)
            item.setData(Qt.ItemDataRole.UserRole, textVal)
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            self.setItem(row_idx, col_idx, item)

        if self._deletable:
            self.setCellWidget(row_idx, self._delete_col(), self._make_delete_button())

    def clear_table(self):
        """Clears the table contents, headers, rows, and columns."""
        super().clear()
        self.setRowCount(0)
        self.setColumnCount(0)
        self._headers = []

    def get_data(self) -> list[dict]:
        """Retrieves the current table contents (including any user edits)
        as a list of dictionaries. The delete-button column is not included.
        """
        return [self._row_to_dict(row) for row in range(self.rowCount())]

    def _apply_sizing(self):
        """Constrain column widths so word wrap kicks in, then fit row heights."""
        header = self.horizontalHeader()
        header.setStretchLastSection(False)

        for col in range(len(self._headers)):
            # Interactive lets us cap the width; ResizeToContents would defeat wrapping
            header.setSectionResizeMode(col, QHeaderView.Interactive)

        # Start from contents, but cap each column so long text wraps instead of widening
        self.resizeColumnsToContents()
        for col in range(len(self._headers)):
            if self.columnWidth(col) > self.MAX_COL_WIDTH:
                self.setColumnWidth(col, self.MAX_COL_WIDTH)

        if self._deletable:
            header.setSectionResizeMode(
                self._delete_col(), QHeaderView.ResizeToContents
            )

        # Row heights must be computed AFTER column widths are final
        self.resizeRowsToContents()

    def clear(self):
        # delete all rows
        while self.rowCount() > 0:
            rowToDelete = self.rowCount() - 1
            self.delete_row(rowToDelete)
