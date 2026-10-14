from PySide6.QtWidgets import (
    QTableWidget,
    QTableWidgetItem,
)
from PySide6.QtCore import Signal, Qt


class DictTableWidget(QTableWidget):
    """A general-purpose QTableWidget that works with a list of dictionaries,
    using dictionary keys as column headers.
    """

    id_clicked = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._headers = []

        # Connect the built-in cell click signal to our internal handler
        self.cellClicked.connect(self._on_cell_clicked)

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

    def load_data(self, data: list[dict]):
        """Clears existing data and loads a new list of dictionaries into the table."""
        self.clear_table()

        if not data:
            return

        # Extract headers from the keys of the first dictionary
        self._headers = list(data[0].keys())

        self.setColumnCount(len(self._headers))
        self.setHorizontalHeaderLabels([str(h) for h in self._headers])
        self.setRowCount(len(data))

        for row_idx, row_dict in enumerate(data):
            self._fill_row(row_idx, row_dict)

    def append_data(self, data: dict | list[dict]):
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
            self._headers = list(rows_to_add[0].keys())
            self.setColumnCount(len(self._headers))
            self.setHorizontalHeaderLabels([str(h) for h in self._headers])

        # Insert rows at the end
        start_row = self.rowCount()
        new_row_count = start_row + len(rows_to_add)
        self.setRowCount(new_row_count)

        for i, row_dict in enumerate(rows_to_add):
            row_idx = start_row + i
            self._fill_row(row_idx, row_dict)

    def _fill_row(self, row_idx: int, row_dict: dict):
        """Helper method to populate a single row with dictionary values matching headers."""
        for col_idx, header in enumerate(self._headers):
            val = row_dict.get(header, "")
            item = QTableWidgetItem(str(val) if val is not None else "")
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            self.setItem(row_idx, col_idx, item)

    def clear_table(self):
        """Clears the table contents, headers, rows, and columns."""
        super().clear()
        self.setRowCount(0)
        self.setColumnCount(0)
        self._headers = []

    def get_data(self) -> list[dict]:
        """Retrieves the current table contents (including any user edits)
        as a list of dictionaries.
        """
        data = []
        row_count = self.rowCount()
        col_count = self.columnCount()

        # Fetch current headers from the table columns
        headers = [self.horizontalHeaderItem(i).text() for i in range(col_count)]
        if not headers:
            return []

        for row_idx in range(row_count):
            row_dict = {}
            for col_idx, header in enumerate(headers):
                item = self.item(row_idx, col_idx)
                row_dict[header] = item.text() if item else ""
            data.append(row_dict)

        return data
