import os
os.environ['ROS_DOMAIN_ID'] = '10'

import rclpy
import cv2
import numpy as np
import json
import base64

from rclpy.node import Node
from std_msgs.msg import String


class ImageReceiver(Node):

    def __init__(self):
        super().__init__('image_receiver')

        self.subscription = self.create_subscription(
            String,
            '/camera_images',
            self.image_callback,
            10
        )

        self.last_batch = -1
        self.received_count = 0

        self.get_logger().info('Topside image receiver started!')
        self.get_logger().info('ROS_DOMAIN_ID = 10')
        self.get_logger().info('Waiting for 4 images...')

    def image_callback(self, msg):

        try:
            payload = json.loads(msg.data)
            images = []

            for image_data in payload['images']:

                decoded = base64.b64decode(image_data['image'])

                image_array = np.frombuffer(
                    decoded,
                    dtype=np.uint8
                )

                image = cv2.imdecode(
                    image_array,
                    cv2.IMREAD_COLOR
                )

                if image is not None:
                    images.append((
                        image_data['camera_id'],
                        image
                    ))

            if len(images) != 4:
                self.get_logger().warning(
                    f'Expected 4 images, got {len(images)}'
                )
                return

            display_images = []

            for camera_id, image in images:

                image = cv2.resize(image, (480, 360))

                cv2.putText(
                    image,
                    f'CAMERA {camera_id}',
                    (15, 35),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.9,
                    (0, 255, 0),
                    2
                )

                display_images.append(image)

            top = np.hstack((
                display_images[0],
                display_images[1]
            ))

            bottom = np.hstack((
                display_images[2],
                display_images[3]
            ))

            grid = np.vstack((top, bottom))

            self.received_count += 1
            self.last_batch = payload['frame_count']

            header = np.zeros((55, 960, 3), dtype=np.uint8)

            cv2.putText(
                header,
                f'TOPSIDE | BATCH: {self.last_batch} | '
                f'RECEIVED: {self.received_count} | 4 CAMERAS',
                (15, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

            output = np.vstack((header, grid))

            cv2.imshow('TOPSIDE - LIVE CAMERA FEEDS', output)
            cv2.waitKey(1)

        except Exception as e:
            self.get_logger().error(
                f'Image reception error: {e}'
            )


def main(args=None):

    rclpy.init(args=args)
    node = ImageReceiver()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        cv2.destroyAllWindows()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
