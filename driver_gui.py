"""Daedalus driver station GUI.

Run from the repository root:
    python driver_gui.py

Or run with the Python interpreter used for the ROS and GUI dependencies:
    python3 driver_gui.py
"""

import os
import sys
import json
import base64
import threading
import importlib

os.environ.setdefault("ROS_DOMAIN_ID", "10")


def _load_dependency(module_name, package_name=None):
    """Import a dependency and show a useful error instead of a traceback."""
    try:
        return importlib.import_module(module_name)
    except ImportError as exc:
        package = package_name or module_name
        raise RuntimeError(
            f"Missing required dependency '{package}'. Install it in the same Python "
            f"environment used to run this GUI."
        ) from exc


cv2 = _load_dependency("cv2", "opencv-python")
np = _load_dependency("numpy")
rclpy = _load_dependency("rclpy")
Node = _load_dependency("rclpy.node").Node
String = _load_dependency("std_msgs.msg").String
QtCore = _load_dependency("PySide6.QtCore")
QtGui = _load_dependency("PySide6.QtGui")
QtWidgets = _load_dependency("PySide6.QtWidgets")

# Keep this on the repo root: python Gui/driver_gui.py
if os.path.isdir(os.path.join(os.path.dirname(__file__), "..", "Input")):
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from Input import input_manager


class RosBridge(QtCore.QObject):
    """Owns the ROS node and forwards camera frames to Qt."""

    frames = QtCore.Signal(object)

    def __init__(self):
        super().__init__()
        self._closed = False
        rclpy.init()
        self.node = Node("driver_gui")
        self.node.create_subscription(String, "/camera_images", self._on_images, 10)
        self.pub = self.node.create_publisher(String, "/pi_inputs", 10)
        self.spin_thread = threading.Thread(
            target=rclpy.spin, args=(self.node,), name="rclpy-spin", daemon=True
        )
        self.spin_thread.start()

    def _on_images(self, msg):
        try:
            payload = json.loads(msg.data)
            decoded = {}
            for item in payload.get("images", ()):
                raw = base64.b64decode(item["image"])
                buf = np.frombuffer(raw, dtype=np.uint8)
                image = cv2.imdecode(buf, cv2.IMREAD_COLOR)
                if image is not None:
                    decoded[int(item["camera_id"])] = image
            if decoded:
                self.frames.emit(decoded)
        except Exception as exc:
            self.node.get_logger().warning(f"Could not decode camera message: {exc}")

    def send(self, data):
        if self._closed:
            return
        message = String()
        message.data = json.dumps(data)
        self.pub.publish(message)

    def shutdown(self):
        if self._closed:
            return
        self._closed = True
        if rclpy.ok():
            self.node.destroy_node()
            rclpy.shutdown()


class ThrusterBar(QtWidgets.QWidget):
    """A compact bidirectional indicator for thruster values."""

    def __init__(self, label):
        super().__init__()
        self.label = label
        self.value = 0.0
        self.setMinimumSize(48, 180)

    def set_value(self, value):
        try:
            value = float(value)
        except (TypeError, ValueError):
            value = 0.0
        self.value = max(-1.0, min(1.0, value))
        self.update()

    def paintEvent(self, _):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        width = self.width()
        height = self.height()
        top, bottom = 24, height - 24
        middle = (top + bottom) / 2

        painter.fillRect(self.rect(), QtGui.QColor("#171b22"))
        painter.setPen(QtGui.QPen(QtGui.QColor("#30363d"), 1))
        painter.drawRoundedRect(QtCore.QRectF(width * 0.28, top, width * 0.44, bottom - top), 5, 5)

        if abs(self.value) > 0.005:
            available = (bottom - top) / 2
            bar_height = abs(self.value) * available
            y = middle - bar_height if self.value > 0 else middle
            color = "#3fb950" if self.value > 0 else "#f85149"
            painter.setPen(QtCore.Qt.NoPen)
            painter.setBrush(QtGui.QColor(color))
            painter.drawRoundedRect(QtCore.QRectF(width * 0.30, y, width * 0.40, bar_height), 4, 4)

        painter.setPen(QtGui.QColor("#e6edf3"))
        painter.drawLine(int(width * 0.20), int(middle), int(width * 0.80), int(middle))
        painter.setFont(QtGui.QFont("Sans", 9, QtGui.QFont.Bold))
        painter.drawText(QtCore.QRect(0, 2, width, 18), QtCore.Qt.AlignCenter, self.label)
        painter.drawText(QtCore.QRect(0, height - 21, width, 18), QtCore.Qt.AlignCenter,
                         f"{self.value:+.2f}")


class CameraView(QtWidgets.QFrame):
    def __init__(self, camera_id):
        super().__init__()
        self.camera_id = camera_id
        self.setObjectName("camera")
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)

        header = QtWidgets.QLabel(f"CAMERA {camera_id}")
        header.setObjectName("cameraHeader")
        header.setFixedHeight(26)
        header.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(header)

        self.image = QtWidgets.QLabel("NO SIGNAL")
        self.image.setObjectName("cameraView")
        self.image.setAlignment(QtCore.Qt.AlignCenter)
        self.image.setMinimumSize(280, 210)
        layout.addWidget(self.image, 1)

    def show_frame(self, bgr):
        try:
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            height, width, channel = rgb.shape
            image = QtGui.QImage(rgb.data, width, height, channel * width,
                                 QtGui.QImage.Format_RGB888).copy()
            pixmap = QtGui.QPixmap.fromImage(image).scaled(
                self.image.size(), QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation
            )
            self.image.setPixmap(pixmap)
        except Exception:
            self.image.setText("FRAME ERROR")


class DriverWindow(QtWidgets.QMainWindow):
    def __init__(self, ros):
        super().__init__()
        self.ros = ros
        self.setWindowTitle("DAEDALUS — DRIVER STATION")
        self.setMinimumSize(1100, 650)

        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        main_layout = QtWidgets.QHBoxLayout(central)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(12)

        camera_group = QtWidgets.QFrame()
        camera_group.setObjectName("panel")
        grid_layout = QtWidgets.QGridLayout(camera_group)
        grid_layout.setContentsMargins(8, 8, 8, 8)
        grid_layout.setSpacing(8)
        self.cams = {camera_id: CameraView(camera_id) for camera_id in (1, 2, 3, 4)}
        for camera_id, view in self.cams.items():
            grid_layout.addWidget(view, (camera_id - 1) // 2, (camera_id - 1) % 2)
            grid_layout.setRowStretch((camera_id - 1) // 2, 1)
            grid_layout.setColumnStretch((camera_id - 1) % 2, 1)
        main_layout.addWidget(camera_group, 7)

        control_panel = QtWidgets.QFrame()
        control_panel.setObjectName("panel")
        control_layout = QtWidgets.QVBoxLayout(control_panel)
        control_layout.setContentsMargins(14, 12, 14, 12)
        control_layout.setSpacing(10)

        title = QtWidgets.QLabel("THRUSTERS")
        title.setObjectName("sectionTitle")
        title.setAlignment(QtCore.Qt.AlignCenter)
        control_layout.addWidget(title)

        bars_layout = QtWidgets.QHBoxLayout()
        bars_layout.setSpacing(4)
        self.bars = [ThrusterBar(f"T{i}") for i in range(1, 7)]
        for bar in self.bars:
            bars_layout.addWidget(bar)
        control_layout.addLayout(bars_layout)

        self.gripper = QtWidgets.QFrame()
        self.gripper.setObjectName("gripper")
        gripper_layout = QtWidgets.QHBoxLayout(self.gripper)
        gripper_layout.setContentsMargins(12, 8, 12, 8)
        gripper_label = QtWidgets.QLabel("GRIPPER")
        gripper_label.setObjectName("gripperLabel")
        self.gripper_state = QtWidgets.QLabel("—")
        self.gripper_state.setObjectName("gripperState")
        gripper_layout.addWidget(gripper_label)
        gripper_layout.addStretch()
        gripper_layout.addWidget(self.gripper_state)
        control_layout.addWidget(self.gripper)

        self.status = QtWidgets.QLabel("Connecting…")
        self.status.setObjectName("status")
        self.status.setAlignment(QtCore.Qt.AlignCenter)
        control_layout.addWidget(self.status)
        control_layout.addStretch()
        main_layout.addWidget(control_panel, 3)

        ros.frames.connect(self.on_frames)

        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(20)
        self.timer.timeout.connect(self.tick)
        self.timer.start()

    @QtCore.Slot(object)
    def on_frames(self, frames):
        for camera_id, image in frames.items():
            if camera_id in self.cams:
                self.cams[camera_id].show_frame(image)

    def tick(self):
        try:
            command = input_manager.get_managed_inputs()
        except Exception as exc:
            self.status.setText(f"INPUT ERROR: {exc}")
            self.status.setProperty("error", True)
            self.status.style().unpolish(self.status)
            self.status.style().polish(self.status)
            return

        thrusters = command.get("thruster_positions", ())
        for bar, value in zip(self.bars, thrusters):
            bar.set_value(value)

        gripper = command.get("gripper_contraction", 0)
        if gripper == 1:
            state, style = "CLOSE", "closed"
        elif gripper == 0:
            state, style = "HOLD", "holding"
        else:
            state, style = "OPEN", "open"
        self.gripper_state.setText(state)
        self.gripper_state.setProperty("state", style)
        self.gripper_state.style().unpolish(self.gripper_state)
        self.gripper_state.style().polish(self.gripper_state)
        self.status.setText("SYSTEM ONLINE")
        self.status.setProperty("error", False)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        self.ros.send(command)

    def closeEvent(self, event):
        self.timer.stop()
        super().closeEvent(event)


def apply_theme(app):
    app.setStyle("Fusion")
    app.setStyleSheet("""
        QMainWindow, QWidget { background: #0d1117; color: #e6edf3; }
        #panel { background: #161b22; border: 1px solid #30363d; border-radius: 8px; }
        #camera { background: #0d1117; border: 1px solid #30363d; border-radius: 6px; }
        #cameraHeader { background: #21262d; color: #8b949e; font: bold 11px; border-radius: 5px 5px 0 0; }
        #cameraView { background: #090c10; color: #484f58; font: bold 20px; }
        #sectionTitle { color: #8b949e; font: bold 12px; letter-spacing: 2px; }
        #gripper { background: #21262d; border: 1px solid #30363d; border-radius: 6px; }
        #gripperLabel { color: #8b949e; font: bold 11px; }
        #gripperState { color: #f0f6fc; font: bold 16px; }
        #gripperState[state="open"] { color: #58a6ff; }
        #gripperState[state="holding"] { color: #d29922; }
        #gripperState[state="closed"] { color: #f85149; }
        #status { color: #3fb950; font: bold 11px; }
        #status[error="true"] { color: #f85149; }
    """)


def main():
    app = QtWidgets.QApplication(sys.argv)
    apply_theme(app)
    ros = RosBridge()
    window = DriverWindow(ros)
    window.resize(1400, 760)
    window.show()

    code = app.exec()
    ros.shutdown()
    sys.exit(code)


if __name__ == "__main__":
    main()
