import base64
import json
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class Receiver(Node):
    def __init__(self):
        super().__init__("camera_position_receiver")
        self.create_subscription(String, "/camera_position", self.on_data, 10)

    def on_data(self, msg):
        data = json.loads(msg.data)
        cam = data["camera"]
        pos = data["position"]
        image_bytes = base64.b64decode(cam["data_base64"])

        self.get_logger().info(
            f"Position: ({pos['x']:.2f}, {pos['y']:.2f}, {pos['z']:.2f}); "
            f"camera: {cam['width']}x{cam['height']} ({cam['encoding']}), "
            f"{len(image_bytes)} bytes"
        )


def main():
    rclpy.init()
    node = Receiver()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
