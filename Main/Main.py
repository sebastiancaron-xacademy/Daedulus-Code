
import rclpy
import json
import Input.input_manager as input_manager
from rclpy.node import Node
from std_msgs.msg import String


class Broadcaster(Node):

    def __init__(self):
        super().__init__('broadcaster')

        self.publisher = self.create_publisher(
            String,
            '/pi_inputs',
            10
        )

        # Driver variables
        self.driver_variables = {}

        # Pi variables
        self.pi_variables = {}

    def update(self) -> dict:
        """
        Updates driver and Pi variables.

        Args:
            driver_inputs: Dictionary of driver inputs.
            pi_inputs: Dictionary of Raspberry Pi inputs.

        Returns:
            Updated driver variables.
        """

        self.driver_inputs =input_manager.get_managed_inputs
        # Broadcast Pi variables over ROS2
        msg = String()
        msg.data = json.dumps(self.pi_variables)

        self.publisher.publish(msg)

        self.get_logger().info(
            f'Broadcasting Pi variables: {msg.data}'
        )

        # Return driver variables
        return self.driver_variables


