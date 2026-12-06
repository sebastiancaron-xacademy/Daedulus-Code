import base64
import json
import rclpy
from geometry_msgs.msg import PoseStamped
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String


class Sender(Node):
    def __init__(self):
        super().__init__("camera_position_sender")
        self.publisher = self.create_publisher(String, "/camera_position", 10)
        self.camera = None
        self.position = None
        self.create_subscription(Image, "/camera/image_raw", self.on_camera, 10)
        self.create_subscription(PoseStamped, "/position", self.on_position, 10)

    def on_camera(self, msg):
        self.camera = {
            "stamp_sec": msg.header.stamp.sec,
            "stamp_nanosec": msg.header.stamp.nanosec,
            "frame_id": msg.header.frame_id,
            "width": msg.width,
            "height": msg.height,
            "encoding": msg.encoding,
            "data_base64": base64.b64encode(bytes(msg.data)).decode("ascii"),
        }
        self.publish_data()

    def on_position(self, msg):
        p, q = msg.pose.position, msg.pose.orientation
        self.position = {
            "frame_id": msg.header.frame_id,
            "x": p.x,
            "y": p.y,
            "z": p.z,
            "orientation_x": q.x,
            "orientation_y": q.y,
            "orientation_z": q.z,
            "orientation_w": q.w,
        }
        self.publish_data()

    def publish_data(self):
        if self.camera is None or self.position is None:
            return
        message = String()
        message.data = json.dumps({"camera": self.camera, "position": self.position})
        self.publisher.publish(message)


def main():
    rclpy.init()
    node = Sender()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
