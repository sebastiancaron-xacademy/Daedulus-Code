
import rclpy
import cv2
import numpy as np
import time
import json
import base64

from rclpy.node import Node
from std_msgs.msg import String


class ImageSender(Node):

    def __init__(self):
        super().__init__('image_sender')

        self.publisher = self.create_publisher(
            String,
            '/camera_images',
            10
        )

        self.timer = self.create_timer(0.2, self.publish_images)

        self.frame_count = 0

        self.get_logger().info('4-image sender started!')
        self.get_logger().info('Publishing on /camera_images')

    def generate_mock_images(self):

        width = 640
        height = 480

        images = []

        # IMAGE 1: Moving green rectangle
        image1 = np.zeros((height, width, 3), dtype=np.uint8)
        x = (self.frame_count * 10) % (width - 100)

        cv2.rectangle(
            image1, (x, 150), (x + 100, 250),
            (0, 255, 0), -1
        )

        images.append(image1)

        # IMAGE 2: Red circle
        image2 = np.zeros((height, width, 3), dtype=np.uint8)

        cv2.circle(
            image2, (320, 240), 100,
            (0, 0, 255), -1
        )

        images.append(image2)

        # IMAGE 3: Blue rectangle
        image3 = np.zeros((height, width, 3), dtype=np.uint8)

        cv2.rectangle(
            image3, (150, 100), (450, 380),
            (255, 0, 0), -1
        )

        images.append(image3)

        # IMAGE 4: Random noise
        image4 = np.random.randint(
            0, 256,
            (height, width, 3),
            dtype=np.uint8
        )

        images.append(image4)

        return images

    def publish_images(self):

        images = self.generate_mock_images()

        encoded_images = []

        for index, image in enumerate(images):

            success, encoded = cv2.imencode(
                '.jpg',
                image,
                [cv2.IMWRITE_JPEG_QUALITY, 80]
            )

            if not success:
                self.get_logger().error(
                    f'Failed to encode image {index + 1}'
                )
                return

            image_base64 = base64.b64encode(
                encoded.tobytes()
            ).decode('utf-8')

            encoded_images.append({
                'camera_id': index + 1,
                'image': image_base64
            })

        # Package all 4 images into one JSON message
        payload = {
            'timestamp': time.time(),
            'frame_count': self.frame_count,
            'images': encoded_images
        }

        msg = String()
        msg.data = json.dumps(payload)

        self.publisher.publish(msg)

        self.get_logger().info(
            f'Sent batch {self.frame_count}: '
            f'{len(encoded_images)} images'
        )

        self.frame_count += 1


def main(args=None):

    rclpy.init(args=args)

    node = ImageSender()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
