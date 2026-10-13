import sys
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication,
    QGraphicsItem,
    QGraphicsPathItem,
    QGraphicsScene,
    QGraphicsView,
    QMainWindow,
)


class ConnectionEdge(QGraphicsPathItem):
    """Bezier curve connecting a parent node to a child node."""

    def __init__(self, source_node, target_node):
        super().__init__()
        self.source_node = source_node
        self.target_node = target_node

        # Pen style for the connection line
        self.setPen(QPen(QColor("#666666"), 2, Qt.PenStyle.DashLine))
        self.setZValue(-1)  # Draw underneath nodes
        self.update_position()

    def update_position(self):
        """Recalculate the Bezier path based on current node positions."""
        start = self.source_node.get_output_point()
        end = self.target_node.get_input_point()

        path = QPainterPath()
        path.moveTo(start)

        # Control points for a horizontal Bezier curve
        dx = (end.x() - start.x()) / 2
        ctrl1 = QPointF(start.x() + dx, start.y())
        ctrl2 = QPointF(end.x() - dx, end.y())

        path.cubicTo(ctrl1, ctrl2, end)
        self.setPath(path)


class TreeNodeItem(QGraphicsItem):
    """Draggable node representing a item in the tree."""

    def __init__(self, title, x=0, y=0, parent_node=None):
        super().__init__()
        self.title = title
        self.parent_node = parent_node
        self.children = []
        self.edges = []

        self.width = 120
        self.height = 50

        # Enable dragging and selection
        self.setFlags(
            QGraphicsItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )

        self.setPos(x, y)

        if parent_node:
            parent_node.add_child(self)

    def add_child(self, child_node):
        self.children.append(child_node)

    def add_edge(self, edge):
        self.edges.append(edge)

    def get_input_point(self):
        """Left edge connection port."""
        return self.scenePos() + QPointF(0, self.height / 2)

    def get_output_point(self):
        """Right edge connection port."""
        return self.scenePos() + QPointF(self.width, self.height / 2)

    def boundingRect(self):
        return QRectF(0, 0, self.width, self.height)

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Draw Node Body
        bg_color = QColor("#2d5a88") if self.isSelected() else QColor("#3c3c3c")
        painter.setBrush(QBrush(bg_color))
        painter.setPen(QPen(QColor("#555555"), 1.5))
        painter.drawRoundedRect(0, 0, self.width, self.height, 8, 8)

        # Draw Title Text
        painter.setPen(QPen(QColor("#ffffff")))
        painter.drawText(self.boundingRect(), Qt.AlignmentFlag.AlignCenter, self.title)

    def itemChange(self, change, value):
        # Update connecting line paths whenever the node is moved
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            for edge in self.edges:
                edge.update_position()
        return super().itemChange(change, value)


class GraphView(QGraphicsView):
    """Canvas view supporting zooming and panning."""

    def __init__(self, scene):
        super().__init__(scene)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        # Enable Middle Mouse Button Panning
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setBackgroundBrush(QBrush(QColor("#1e1e1e")))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PySide6 Tree Node Graph")
        self.resize(800, 600)

        self.scene = QGraphicsScene(self)
        self.scene.setSceneRect(-1000, -1000, 2000, 2000)

        self.view = GraphView(self.scene)
        self.setCentralWidget(self.view)

        self.build_sample_tree()

    def build_sample_tree(self):
        # 1. Create Nodes
        root = TreeNodeItem("Root", 50, 200)
        child1 = TreeNodeItem("Child A", 250, 100, parent_node=root)
        child2 = TreeNodeItem("Child B", 250, 300, parent_node=root)
        subchild1 = TreeNodeItem("SubChild A1", 450, 50, parent_node=child1)
        subchild2 = TreeNodeItem("SubChild A2", 450, 150, parent_node=child1)

        nodes = [root, child1, child2, subchild1, subchild2]

        # 2. Add Nodes & Edges to Scene
        for node in nodes:
            self.scene.addItem(node)
            if node.parent_node:
                edge = ConnectionEdge(node.parent_node, node)
                node.parent_node.add_edge(edge)
                node.add_edge(edge)
                self.scene.addItem(edge)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
