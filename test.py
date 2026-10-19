import sys
import random
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPainter, QColor
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QLabel,
)


class ConfettiParticle:
    def __init__(self, width, height):
        self.x = random.uniform(0, width)
        self.y = random.uniform(-height, 0)
        self.size = random.randint(8, 16)
        self.color = QColor(
            random.randint(50, 255), random.randint(50, 255), random.randint(50, 255)
        )
        self.speed_y = random.uniform(3, 7)
        self.speed_x = random.uniform(-1.5, 1.5)
        self.rotation = random.uniform(0, 360)
        self.rotation_speed = random.uniform(-6, 6)

    def update(self, width, height):
        self.y += self.speed_y
        self.x += self.speed_x
        self.rotation += self.rotation_speed

        # Reset particle to the top if it falls off screen
        if self.y > height:
            self.y = random.uniform(-50, 0)
            self.x = random.uniform(0, width)


class ConfettiWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        # Allow mouse clicks to pass straight through the confetti overlay
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_NoSystemBackground)

        self.particles = []
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_confetti)
        self.is_running = False

    def start(self, count=120, duration_ms=4000):
        """Starts the confetti animation for a given duration."""
        self.particles = [
            ConfettiParticle(self.width(), self.height()) for _ in range(count)
        ]
        self.is_running = True
        self.timer.start(16)  # ~60 FPS

        # Automatically stop after duration
        QTimer.singleShot(duration_ms, self.stop)

    def stop(self):
        """Stops the animation and clears particles."""
        self.timer.stop()
        self.particles.clear()
        self.update()
        self.is_running = False

    def _update_confetti(self):
        for p in self.particles:
            p.update(self.width(), self.height())
        self.update()

    def paintEvent(self, event):
        if not self.is_running:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        for p in self.particles:
            painter.save()
            painter.translate(p.x, p.y)
            painter.rotate(p.rotation)
            painter.setBrush(p.color)
            painter.setPen(Qt.NoPen)
            # Draw a small rectangular confetti piece
            painter.drawRect(-p.size // 2, -p.size // 4, p.size, p.size // 2)
            painter.restore()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Keep overlay sized to parent window
        if self.parent():
            self.resize(self.parent().size())


# --- Example Window ---
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Confetti Animation Example")
        self.resize(500, 400)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)

        self.label = QLabel("Click the button to celebrate!", alignment=Qt.AlignCenter)
        layout.addWidget(self.label)

        self.btn = QPushButton("🎉 Trigger Confetti!")
        self.btn.clicked.connect(self.trigger_confetti)
        layout.addWidget(self.btn)

        # Initialize the confetti overlay as a child of the main window
        self.confetti = ConfettiWidget(self)
        self.confetti.raise_()  # Ensure it sits on top of everything

    def trigger_confetti(self):
        # Start confetti for 4 seconds with 150 pieces
        self.confetti.start(count=150, duration_ms=4000)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Ensure the overlay covers the whole window when resized
        self.confetti.resize(self.size())


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
