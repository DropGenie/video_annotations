import sys
import random
import math
from PySide6.QtCore import Qt, QTimer, QPoint
from PySide6.QtGui import QPainter, QColor, QBrush
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QPushButton,
    QVBoxLayout,
    QMessageBox,
)


class ConfettiParticle:
    def __init__(self, x, y):
        self.x = x
        self.y = y

        # Random angle and velocity for explosion spread
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(2, 10)

        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed - 2  # slight upward bias

        self.size = random.randint(6, 12)
        self.color = QColor(
            random.randint(50, 255), random.randint(50, 255), random.randint(50, 255)
        )
        self.alpha = 255
        self.rotation = random.uniform(0, 360)
        self.rot_speed = random.uniform(-10, 10)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.4  # Gravity effect
        self.vx *= 0.98  # Air resistance / drag
        self.alpha = max(0, self.alpha - 5)  # Fade out
        self.rotation += self.rot_speed


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("QMessageBox Confetti Trigger")
        self.resize(800, 600)
        self.setStyleSheet("background-color: #1e1e2e;")

        self.particles = []

        # Layout & Button to trigger the MessageBox
        layout = QVBoxLayout(self)
        self.btn = QPushButton("Complete Task & Celebrate!")
        self.btn.setStyleSheet("""
            QPushButton {
                background-color: #89b4fa;
                color: #11111b;
                font-size: 16px;
                font-weight: bold;
                padding: 12px 24px;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #b4befe;
            }
        """)
        self.btn.clicked.connect(self.show_celebration_box)
        layout.addWidget(self.btn, alignment=Qt.AlignCenter)

        # Animation loop timer (~60 FPS)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_animation)
        self.timer.start(16)

    def show_celebration_box(self):
        msg = QMessageBox(self)
        msg.setWindowTitle("Success!")
        msg.setText("Task completed successfully!")
        msg.setInformativeText("Click OK to claim your reward.")
        msg.setIcon(QMessageBox.Information)

        # Style the message box to match the dark theme
        msg.setStyleSheet("""
            QMessageBox {
                background-color: #313244;
                color: #cdd6f4;
            }
            QLabel {
                color: #cdd6f4;
            }
            QPushButton {
                background-color: #a6e3a1;
                color: #11111b;
                padding: 6px 16px;
                font-weight: bold;
                border-radius: 4px;
            }
        """)

        # Show the box modally
        result = msg.exec()

        # Once closed, compute the center of the message box relative to this main window
        box_geometry = msg.geometry()
        center_global = box_geometry.center()
        center_local = self.mapFromGlobal(center_global)

        # Spawn particles from the message box's center coordinates
        for _ in range(60):
            self.particles.append(ConfettiParticle(center_local.x(), center_local.y()))

    def update_animation(self):
        for p in self.particles:
            p.update()
        self.particles = [p for p in self.particles if p.alpha > 0]
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        for p in self.particles:
            color = QColor(p.color)
            color.setAlpha(p.alpha)
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.NoPen)

            painter.save()
            painter.translate(p.x, p.y)
            painter.rotate(p.rotation)
            painter.drawRect(-p.size // 2, -p.size // 4, p.size, p.size // 2)
            painter.restore()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
