"""
Driver GUI for Daedulus-Code.

Shows 4 camera feeds (from /camera_images), 6 thruster bars, the gripper state,
and publishes the joystick-derived commands on /pi_inputs.

Run from the repo root so `from Input import input_manager` resolves:
    python -m Gui.driver_gui
(and put an empty __init__.py in Gui/, or just run: python Gui/driver_gui.py
 from the repo root with PYTHONPATH=.)
"""
import os
import sys
import json
import base64
import threading

os.environ.setdefault("ROS_DOMAIN_ID", "10")  # same domain as InputPI.py

import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from PySide6 import QtCore, QtGui, QtWidgets

from Input import input_manager  # make sure DEBUG = False in input_manager.py


# ---------------------------------------------------------------- ROS side
class RosBridge(QtCore.QObject):
    """Runs a ROS 2 node in a background thread and talks to the GUI via signals."""
    frames = QtCore.Signal(object)  # dict: camera_id -> BGR ndarray

    def __init__(self):
        super().__init__()
        rclpy.init()
        self.node = Node("driver_gui")
        self.node.create_subscription(String, "/camera_images", self._on_images, 10)
        self.pub = self.node.create_publisher(String, "/pi_inputs", 10)
        threading.Thread(target=rclpy.spin, args=(self.node,), daemon=True).start()

    def _on_images(self, msg):
        try:
            payload = json.loads(msg.data)
            out = {}
            for item in payload["images"]:
                buf = np.frombuffer(base64.b64decode(item["image"]), np.uint8)
                img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
                if img is not None:
                    out[item["camera_id"]] = img
            self.frames.emit(out)
        except Exception as e:
            self.node.get_logger().error(f"bad image msg: {e}")

    def send(self, data: dict):
        m = String()
        m.data = json.dumps(data)
        self.pub.publish(m)

    def shutdown(self):
        self.node.destroy_node()
        rclpy.shutdown()


# ---------------------------------------------------------------- widgets
class ThrusterBar(QtWidgets.QWidget):
    """Vertical bar for a value in [-1, 1], zero line in the middle."""

    def __init__(self, label):
        super().__init__()
        self.label, self.value = label, 0.0
        self.setMinimumSize(60, 160)

    def set_value(self, v):
        self.value = max(-1.0, min(1.0, v))
        self.update()

    def paintEvent(self, _):
        p = QtGui.QPainter(self)
        w, h = self.width(), self.height()
        top, bottom = 20, h - 20
        mid = (top + bottom) / 2
        p.fillRect(0, 0, w, h, QtGui.QColor("#1e1e1e"))
        half = (bottom - top) / 2
        bar_h = abs(self.value) * half
        color = QtGui.QColor("#3fb950" if self.value >= 0 else "#f85149")
        y = mid - bar_h if self.value >= 0 else mid
        p.fillRect(int(w * 0.3), int(y), int(w * 0.4), int(bar_h), color)
        p.setPen(QtGui.QColor("white"))
        p.drawLine(int(w * 0.2), int(mid), int(w * 0.8), int(mid))
        p.drawText(0, 0, w, 18, QtCore.Qt.AlignCenter, self.label)
        p.drawText(0, h - 18, w, 18, QtCore.Qt.AlignCenter, f"{self.value:+.2f}")


class CameraView(QtWidgets.QLabel):
    def __init__(self, cam_id):
        super().__init__(f"Camera {cam_id}: no signal")
        self.setAlignment(QtCore.Qt.AlignCenter)
        self.setMinimumSize(320, 240)
        self.setStyleSheet("background:#000; color:#888;")

    def show_frame(self, bgr):
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        h, w, _ = rgb.shape
        img = QtGui.QImage(rgb.data, w, h, 3 * w, QtGui.QImage.Format_RGB888).copy()
        pix = QtGui.QPixmap.fromImage(img).scaled(
            self.size(), QtCore.Qt.KeepAspectRatio, QtCore.Qt.FastTransformation
        )
        self.setPixmap(pix)


# ---------------------------------------------------------------- main window
class DriverWindow(QtWidgets.QMainWindow):
    def __init__(self, ros: RosBridge):
        super().__init__()
        self.setWindowTitle("Daedulus Driver Station")
        self.ros = ros

        root = QtWidgets.QWidget()
        self.setCentralWidget(root)
        layout = QtWidgets.QHBoxLayout(root)

        # 2x2 camera grid
        grid = QtWidgets.QGridLayout()
        self.cams = {i: CameraView(i) for i in (1, 2, 3, 4)}
        for i, view in self.cams.items():
            grid.addWidget(view, (i - 1) // 2, (i - 1) % 2)
        layout.addLayout(grid, stretch=4)

        # thruster bars + gripper
        side = QtWidgets.QVBoxLayout()
        bars = QtWidgets.QHBoxLayout()
        self.bars = [ThrusterBar(f"T{i}") for i in range(1, 7)]
        for b in self.bars:
            bars.addWidget(b)
        side.addLayout(bars)
        self.gripper = QtWidgets.QLabel("Gripper: -")
        self.gripper.setStyleSheet("font-size:16px; font-weight:bold;")
        side.addWidget(self.gripper)
        self.status = QtWidgets.QLabel("")
        side.addWidget(self.status)
        side.addStretch()
        layout.addLayout(side, stretch=2)

        ros.frames.connect(self.on_frames)

        # 50 Hz control loop on the GUI thread
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(20)

    @QtCore.Slot(object)
    def on_frames(self, frames):
        for cam_id, img in frames.items():
            if cam_id in self.cams:
                self.cams[cam_id].show_frame(img)

    def tick(self):
        try:
            cmd = input_manager.get_managed_inputs()
        except Exception as e:  # joystick unplugged, etc.
            self.status.setText(f"Input error: {e}")
            return
        self.status.setText("")
        for bar, v in zip(self.bars, cmd["thruster_positions"]):
            bar.set_value(v)
        g = cmd["gripper_contraction"]
        self.gripper.setText(f"Gripper: {'CLOSE' if g == 1 else 'HOLD' if g == 0 else 'OPEN'}")
        self.ros.send(cmd)


def main():
    app = QtWidgets.QApplication(sys.argv)
    ros = RosBridge()
    win = DriverWindow(ros)
    win.resize(1400, 700)
    win.show()
    code = app.exec()
    ros.shutdown()
    sys.exit(code)


if __name__ == "__main__":
    main()
