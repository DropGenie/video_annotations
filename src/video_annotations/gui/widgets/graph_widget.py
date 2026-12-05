"""
A draggable parent/child node graph widget for PySide6.

Features
- Top-down tree layout (parents on top, children below)
- add_node(id, label, parent=...) builds the tree programmatically;
  omit `parent` to add another root node
- Nodes are draggable; edges follow, and a node's children move with it
- nodeClicked(str) is emitted when a node is clicked (not dragged)
- Optional auto-format: when you drop a node, siblings are re-ordered by
  their x position and the whole tree animates into a tidy layout
- Mouse wheel zooms, dragging the background pans
"""

import math
import sys

from PySide6.QtCore import (
    QEasingCurve,
    QLineF,
    QPointF,
    QRectF,
    Qt,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QGraphicsEllipseItem,
    QGraphicsLineItem,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

NODE_RADIUS = 28
H_GAP = 95  # horizontal space reserved per leaf node
V_GAP = 115  # vertical distance between levels
CLICK_THRESHOLD = 4  # px of movement still counted as a click


class EdgeItem(QGraphicsLineItem):
    def __init__(self, source: "NodeItem", dest: "NodeItem"):
        super().__init__()
        self.source = source
        self.dest = dest
        self.setPen(QPen(QColor("#888888"), 2))
        self.setZValue(-1)  # draw beneath nodes
        self.adjust()

    def adjust(self):
        self.setLine(QLineF(self.source.pos(), self.dest.pos()))


class NodeItem(QGraphicsEllipseItem):
    NORMAL = QColor("#5C5CFF")
    ROOT = QColor("#FF5C5C")
    HOVER = QColor("#5CFF5C")

    def __init__(
        self,
        node_id: str,
        label: str,
        graph: "GraphWidget",
        is_root=False,
        base_color="#1d3557",
    ):
        r = NODE_RADIUS
        super().__init__(-r, -r, 2 * r, 2 * r)
        self.node_id = node_id
        self.graph = graph
        self.parent_node: NodeItem | None = None
        self.children_nodes: list[NodeItem] = []
        self.edges: list[EdgeItem] = []
        self._press_scene_pos = QPointF()
        self._last_pos = QPointF(0, 0)
        self._base_color = base_color

        self.setBrush(QBrush(self._base_color))

        # Store border properties and set the pen
        border_color = self.ROOT if is_root else self.NORMAL
        self._border_color = (
            QColor(border_color) if isinstance(border_color, str) else border_color
        )
        self._border_width = 5
        self.setPen(QPen(self._border_color, self._border_width))

        self.setZValue(1)
        self.setAcceptHoverEvents(True)
        self.setFlags(
            QGraphicsEllipseItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsEllipseItem.GraphicsItemFlag.ItemIsSelectable
            | QGraphicsEllipseItem.GraphicsItemFlag.ItemSendsGeometryChanges
        )
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._text = QGraphicsSimpleTextItem(label, self)
        self._text.setBrush(QBrush("#2B2B2B"))
        font = QFont()
        font.setBold(True)
        self._text.setFont(font)
        self.set_label(label)

    def set_label(self, label: str):
        self._text.setText(label)
        rect = self._text.boundingRect()
        self._text.setPos(-rect.width() / 2, -rect.height() / 2)

    # --- events -------------------------------------------------------
    def itemChange(self, change, value):
        if change == QGraphicsEllipseItem.GraphicsItemChange.ItemPositionHasChanged:
            new_pos = self.pos()
            delta = new_pos - self._last_pos
            self._last_pos = new_pos
            # Drag the whole subtree along with this node (skipped while the
            # layout engine is positioning every node explicitly).
            if (
                self.graph.children_follow_parent
                and not self.graph._laying_out
                and not delta.isNull()
            ):
                for child in self.children_nodes:
                    child.setPos(child.pos() + delta)
            for edge in self.edges:
                edge.adjust()
        return super().itemChange(change, value)

    def hoverEnterEvent(self, event):
        self.setBrush(QBrush(self.HOVER))
        super().hoverEnterEvent(event)

    def hoverLeaveEvent(self, event):
        self.setBrush(QBrush(self._base_color))
        super().hoverLeaveEvent(event)

    def mousePressEvent(self, event):
        self.graph._stop_animation()  # let the user grab a node mid-animation
        self._press_scene_pos = event.scenePos()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if event.button() == Qt.MouseButton.LeftButton:
            moved = (event.scenePos() - self._press_scene_pos).manhattanLength()
            if moved < CLICK_THRESHOLD:
                self.graph.nodeClicked.emit(self.node_id)
            else:
                self.graph._node_dropped(self)


class GraphWidget(QGraphicsView):
    nodeClicked = Signal(str)  # emits the node id

    def __init__(self, parent=None):
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setSceneRect(-5000, -5000, 10000, 10000)
        self.setBackgroundBrush(QBrush(QColor("#f4f6f8")))

        self._nodes: dict[str, NodeItem] = {}
        self._roots: list[NodeItem] = []  # ordered left -> right

        # Dragging a node also drags its descendants.
        self.children_follow_parent = True
        # Re-run the tidy layout after nodes are added/removed/dropped.
        self.auto_layout = True

        self._laying_out = False
        self._anim_start: dict[NodeItem, QPointF] = {}
        self._anim_targets: dict[NodeItem, QPointF] = {}
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setDuration(300)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim_value)

    # --- public API ---------------------------------------------------
    def add_node(
        self,
        node_id,
        label=None,
        parent=None,
        pos=None,
        relayout=True,
        base_color="black",
    ):
        """Add a node. `parent=None` creates a new root node.

        `pos` (QPointF) places it explicitly. `relayout=False` skips the
        automatic re-layout (handy when adding many nodes; call layout() after).
        """
        if node_id in self._nodes:
            raise ValueError(f"Node '{node_id}' already exists")
        parent_item = None
        if parent is not None:
            if parent not in self._nodes:
                raise KeyError(f"Parent '{parent}' does not exist")
            parent_item = self._nodes[parent]

        node = NodeItem(
            node_id,
            label or node_id,
            self,
            is_root=parent_item is None,
            base_color=base_color,
        )
        self._scene.addItem(node)
        self._nodes[node_id] = node

        if pos is None:
            pos = self._provisional_position(parent_item)
        self._laying_out = True  # don't let this initial setPos drag anything
        node.setPos(pos)
        self._laying_out = False

        if parent_item is None:
            self._roots.append(node)
        else:
            node.parent_node = parent_item
            parent_item.children_nodes.append(node)
            edge = EdgeItem(parent_item, node)
            parent_item.edges.append(edge)
            node.edges.append(edge)
            self._scene.addItem(edge)

        if relayout and self.auto_layout:
            self.layout(animated=True)
        return node

    def remove_node(self, node_id, relayout=True):
        """Remove a node and all its descendants."""
        if node_id not in self._nodes:
            return
        self._stop_animation()
        self._remove_subtree(self._nodes[node_id])
        if relayout and self.auto_layout:
            self.layout(animated=True)

    def clear_graph(self):
        self._stop_animation()
        self._scene.clear()
        self._nodes.clear()
        self._roots.clear()

    def node(self, node_id) -> NodeItem | None:
        return self._nodes.get(node_id)

    def node_ids(self):
        return list(self._nodes)

    def layout(self, animated=True, fit=False):
        """Arrange the whole forest top-down. Roots sit side by side on top."""
        self._stop_animation()
        targets = self._compute_layout()
        if not targets:
            return
        if animated:
            self._anim_start = {n: n.pos() for n in targets}
            self._anim_targets = targets
            self._anim.start()
        else:
            self._apply_positions(targets)
        if fit:
            self.fit_view(targets)

    def fit_view(self, targets=None):
        """Zoom/pan so the whole graph is visible (zoom capped at 120%)."""
        if targets:
            pts = list(targets.values())
        else:
            pts = [n.pos() for n in self._nodes.values()]
        if not pts:
            return
        r = NODE_RADIUS
        rect = QRectF(
            QPointF(min(p.x() for p in pts) - r, min(p.y() for p in pts) - r),
            QPointF(max(p.x() for p in pts) + r, max(p.y() for p in pts) + r),
        ).adjusted(-40, -40, 40, 40)
        self.fitInView(rect, Qt.AspectRatioMode.KeepAspectRatio)
        if self.transform().m11() > 1.2:
            self.resetTransform()
            self.scale(1.2, 1.2)
            self.centerOn(rect.center())

    # --- layout internals ---------------------------------------------
    def _compute_layout(self) -> dict[NodeItem, QPointF]:
        widths: dict[NodeItem, float] = {}

        def width(n):
            if n not in widths:
                total = sum(width(c) for c in n.children_nodes)
                widths[n] = max(H_GAP, total)
            return widths[n]

        targets: dict[NodeItem, QPointF] = {}

        def place(n, left, depth):
            w = width(n)
            targets[n] = QPointF(left + w / 2, depth * V_GAP)
            kids = sum(width(c) for c in n.children_nodes)
            x = left + (w - kids) / 2  # centre the children under the parent
            for c in n.children_nodes:
                place(c, x, depth + 1)
                x += width(c)

        x = 0.0
        for root in self._roots:
            place(root, x, 0)
            x += width(root)
        # centre the whole layout around x = 0
        shift = x / 2
        return {n: QPointF(p.x() - shift, p.y()) for n, p in targets.items()}

    def _provisional_position(self, parent_item):
        """Where a new node first appears (before/without auto-layout)."""
        if parent_item is None:
            if not self._nodes:
                return QPointF(0, 0)
            right = max(n.pos().x() for n in self._nodes.values())
            return QPointF(right + 1.5 * H_GAP, 0)
        k = len(parent_item.children_nodes)
        side = 1 if k % 2 else -1
        dx = ((k + 1) // 2) * side * H_GAP
        return parent_item.pos() + QPointF(dx, V_GAP)

    def _apply_positions(self, positions):
        self._laying_out = True
        try:
            for n, p in positions.items():
                if n.scene() is not None:
                    n.setPos(p)
        finally:
            self._laying_out = False

    def _on_anim_value(self, t):
        t = float(t)
        self._apply_positions(
            {
                n: self._anim_start[n] + (target - self._anim_start[n]) * t
                for n, target in self._anim_targets.items()
            }
        )

    def _stop_animation(self):
        if self._anim.state() == QVariantAnimation.State.Running:
            self._anim.stop()

    def _node_dropped(self, node: NodeItem):
        """After a drag: re-order siblings by x position, then tidy up."""
        if not self.auto_layout:
            return
        siblings = node.parent_node.children_nodes if node.parent_node else self._roots
        siblings.sort(key=lambda n: n.pos().x())
        self.layout(animated=True)

    def _remove_subtree(self, node: NodeItem):
        for child in list(node.children_nodes):
            self._remove_subtree(child)
        for edge in list(node.edges):
            other = edge.source if edge.dest is node else edge.dest
            if edge in other.edges:
                other.edges.remove(edge)
            self._scene.removeItem(edge)
        node.edges.clear()
        if node.parent_node:
            node.parent_node.children_nodes.remove(node)
        elif node in self._roots:
            self._roots.remove(node)
        self._scene.removeItem(node)
        del self._nodes[node.node_id]

    def wheelEvent(self, event):
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        self.scale(factor, factor)


# ----------------------------------------------------------------------
# Demo
# ----------------------------------------------------------------------
class GraphControllerWidget(QWidget):
    def __init__(self, vm):
        super().__init__()
        self.vm = vm
        self.setWindowTitle("PySide6 Graph Widget")
        self.setMinimumWidth(300)
        self.graph = GraphWidget()

        self.status = QLabel("Click a node")
        format_btn = QPushButton("Auto-format now")
        self.auto_chk = QCheckBox("Auto-format on move")
        self.auto_chk.setChecked(True)

        format_btn.clicked.connect(lambda: self.graph.layout(animated=True, fit=True))
        self.auto_chk.toggled.connect(self.set_auto)

        buttons = QHBoxLayout()
        for w in (format_btn, self.auto_chk):
            buttons.addWidget(w)
        buttons.addStretch()

        layout = QVBoxLayout(self)
        layout.addLayout(buttons)
        layout.addWidget(self.graph, 1)
        # layout.addWidget(self.status)

        self.graph.nodeClicked.connect(self.on_node_clicked)

    def showEvent(self, event):
        super().showEvent(event)
        self.graph.fit_view()

    def set_auto(self, on: bool):
        self.graph.auto_layout = on
        if on:
            self.graph.layout(animated=True)

    def on_node_clicked(self, node_id: str):
        self.status.setText(f"Clicked node: {node_id}")

    def add_child(self, issue):
        self.graph.add_node(
            issue.id,
            f"{issue.droplet_id}\n{issue.id[:4]}",
            parent=issue.parent_id,
            base_color=issue.color,
        )

    def add_root(self, issue):
        self.graph.add_node(
            issue.id, f"{issue.droplet_id}\n{issue.id[:4]}", base_color=issue.color
        )
        self.status.setText(f"Added root: {issue.id}")

    def reload(self):
        self.graph.clear_graph()
        for id, issue in self.vm.issues.items():
            if issue.is_root:
                self.add_root(issue)

        for id, issue in self.vm.issues.items():
            if not issue.is_root:
                self.add_child(issue)

        self.graph.layout(animated=False, fit=True)

    # def delete_selected(self):
    #     self.graph.remove_node(self.selected)
    #     ids = self.graph.node_ids()
    #     self.status.setText("Deleted")
