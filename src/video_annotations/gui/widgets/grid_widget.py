import sys
from PySide6 import QtWidgets, QtCore


class SelectableGrid(QtWidgets.QWidget):
    def __init__(self, headers: list):
        super(SelectableGrid, self).__init__()
        self.headers = headers
        self.buttonMap = {}
        self.buttons = []
        self.rubber_band = QtWidgets.QRubberBand(
            QtWidgets.QRubberBand.Shape.Rectangle, self
        )
        self.origin = QtCore.QPoint()

        self.grid = self.generate_grid()
        self.setup(self.grid)
        self.setMaximumSize(500, 500)

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            self.origin = event.position().toPoint()

            # Position the rubber band but don't show it until the mouse actually moves
            self.rubber_band.setGeometry(
                QtCore.QRect(self.origin, self.origin).normalized()
            )

            anyButtonClicked = False
            for btn in self.buttons:
                # FIX: Map the window point down to the button's coordinate space
                local_point = btn.mapFrom(self, self.origin)

                if btn.rect().contains(local_point):
                    anyButtonClicked = True
                    break  # Optional: Stop checking once we find the clicked button

            if not anyButtonClicked:
                for btn in self.buttons:
                    btn.setChecked(False)

    def mouseMoveEvent(self, event):
        if event.buttons() & QtCore.Qt.MouseButton.LeftButton:
            current_pos = event.position().toPoint()

            # Prevent tiny accidental jitters from starting a drag
            if (current_pos - self.origin).manhattanLength() < 5:
                return

            if not self.rubber_band.isVisible():
                self.rubber_band.show()

            # Update the geometry of the selection rectangle dynamically
            selection_rect = QtCore.QRect(self.origin, current_pos).normalized()
            self.rubber_band.setGeometry(selection_rect)

            # Check which buttons intersect with the selection rectangle
            for btn in self.buttons:
                btn_parent_pos = btn.parentWidget().mapTo(self, btn.pos())
                btn_rect = QtCore.QRect(btn_parent_pos, btn.size())

                if selection_rect.intersects(btn_rect):
                    btn.setChecked(True)
                else:
                    btn.setChecked(False)

    def mouseReleaseEvent(self, event):
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            if self.rubber_band.isVisible():
                # Scenario A: The user was dragging. Hide the marquee.
                self.rubber_band.hide()
            else:
                # Scenario B: Single click.
                click_pos = event.position().toPoint()

                # Loop through the buttons to see which one was clicked
                for btn in self.buttons:
                    # Get the button's exact position relative to the main window
                    btn_global_pos = btn.mapTo(self, QtCore.QPoint(0, 0))
                    btn_rect = QtCore.QRect(btn_global_pos, btn.size())

                    # If the click point falls inside this button's rectangle, toggle it
                    if btn_rect.contains(click_pos):
                        btn.setChecked(not btn.isChecked())
                        break  # Stop looping once we found the clicked button

    def generate_grid(self):
        rows = 7
        collumns = len(self.headers)

        grid = QtWidgets.QWidget()
        layout = QtWidgets.QGridLayout()

        for idx, header in enumerate(self.headers):
            headerText = QtWidgets.QLabel(header)
            headerText.setAlignment(QtCore.Qt.AlignCenter)
            layout.addWidget(headerText, 0, idx + 1)

        # creating the buttons
        for row in range(rows):
            if row == 6:
                rowHeaderText = QtWidgets.QLabel("L")
            else:
                rowHeaderText = QtWidgets.QLabel(str(row + 1))

            rowHeaderText.setAlignment(QtCore.Qt.AlignCenter)
            layout.addWidget(rowHeaderText, row + 1, 0)
            for collumn in range(collumns):
                button = QtWidgets.QPushButton(objectName="gridButton")

                self.set_button_style(button, row)

                button.setContextMenuPolicy(
                    QtCore.Qt.CustomContextMenu
                )  # This line is crucial for right-click context menu

                # button.clicked.connect(self.on_button_state_changed)
                button.setAttribute(
                    QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
                )
                if row == 6:
                    location = f"{self.headers[collumn]}L"
                else:
                    location = f"{self.headers[collumn]}{row + 1}"

                button.setProperty("location", location)
                button.setCheckable(True)
                button.setFixedSize(22, 22)
                layout.addWidget(button, row + 1, collumn + 1)

                self.buttonMap[location] = {
                    "button": button,
                    "used": False,
                    "color": "#FFFFFF",
                }
                self.buttons.append(button)

        layout.setHorizontalSpacing(0)
        layout.setVerticalSpacing(0)

        spacerSize = 40
        layout.setRowMinimumHeight(0, spacerSize)
        layout.setColumnMinimumWidth(0, spacerSize)

        grid.setLayout(layout)

        return grid

    def get_checked_cells(self):
        checkedCellsLocation = []
        for key, data in self.buttonMap.items():
            cellLocation = key
            button = data["button"]
            if button.isChecked():
                checkedCellsLocation.append(cellLocation)

            buttonData = self.buttonMap[button.property("location")]

        return checkedCellsLocation

    def update_location_colors(self, locations, color):
        for location in locations:
            button = self.buttonMap[location]["button"]
            button.setStyleSheet(f"background-color: {color}")

    def setup(self, grid):
        """
        init. the ui of this widget
        """
        scriptGridLayout = QtWidgets.QGridLayout()

        verticalSpacer0 = QtWidgets.QSpacerItem(
            0, 10, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding
        )
        verticalSpacer1 = QtWidgets.QSpacerItem(
            0, 10, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding
        )
        verticalSpacer2 = QtWidgets.QSpacerItem(
            0, 10, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding
        )
        verticalSpacer3 = QtWidgets.QSpacerItem(
            0, 10, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding
        )
        verticalSpacer4 = QtWidgets.QSpacerItem(
            0, 10, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding
        )
        verticalSpacer5 = QtWidgets.QSpacerItem(
            0, 10, QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Expanding
        )
        horizontalSpacer1 = QtWidgets.QSpacerItem(
            10, 0, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum
        )
        horizontalSpacer2 = QtWidgets.QSpacerItem(
            10, 0, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum
        )

        scriptGridLayout.addItem(verticalSpacer0, 0, 0)
        scriptGridLayout.addItem(verticalSpacer1, 0, 1)
        scriptGridLayout.addItem(verticalSpacer2, 0, 2)
        scriptGridLayout.addItem(verticalSpacer3, 2, 0)
        scriptGridLayout.addItem(verticalSpacer4, 2, 1)
        scriptGridLayout.addItem(verticalSpacer5, 2, 2)
        scriptGridLayout.addItem(horizontalSpacer1, 1, 0)
        scriptGridLayout.addItem(horizontalSpacer2, 1, 2)

        scriptGridLayout.addWidget(grid, 1, 1)

        self.setLayout(scriptGridLayout)

    def clear(self):
        rows = 7
        collumns = len(self.headers)
        for row in range(rows):
            for collumn in range(collumns):
                if row == 6:
                    location = f"{self.headers[collumn]}L"
                else:
                    location = f"{self.headers[collumn]}{row + 1}"
                self.buttonMap[location]["used"] = False
                self.buttonMap[location]["color"] = "#FFFFFF"

                color = "#FFFFFF"
                button = self.buttonMap[location]["button"]
                self.set_button_style(button, row)
                button.setChecked(False)

    def select_location(self, location):
        self.clear()
        if "L" not in location:
            self.buttonMap[location]["button"].setChecked(True)

    def set_button_style(self, button, row):
        if row == 6:
            button.setStyleSheet("""
            /* Default (Inactive / Unchecked) State */
            QPushButton {
                background-color: red;
                border: 1px solid #cbd5e1;
            }
            
            /* Hover effect for feedback */
            QPushButton:hover {
                background-color: #e2e8f0;
            }
            
            /* Active (Toggled / Checked) State */
            QPushButton:checked {
                background-color: #4f46e5; /* Deep Indigo */
                border: 1px solid #4338ca;
            }
            
            /* Hover effect when checked */
            QPushButton:checked:hover {
                background-color: #4338ca;
            }
            """)
        else:
            button.setStyleSheet("""
            /* Default (Inactive / Unchecked) State */
            QPushButton {
                background-color: #f1f5f9;
                border: 1px solid #cbd5e1;
            }
            
            /* Hover effect for feedback */
            QPushButton:hover {
                background-color: #e2e8f0;
            }
            
            /* Active (Toggled / Checked) State */
            QPushButton:checked {
                background-color: #4f46e5; /* Deep Indigo */
                border: 1px solid #4338ca;
            }
            
            /* Hover effect when checked */
            QPushButton:checked:hover {
                background-color: #4338ca;
            }
            """)
