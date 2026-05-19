#!/usr/bin/env python3
import sys
import rclpy
from rclpy.node import Node
from new_interface.srv import Toggle

class SwitchClient(Node):
    def __init__(self):
        super().__init__('switch_client')
        self.cli = self.create_client(Toggle, 'power_switch')
        
        while not self.cli.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('Waiting for robot...')
        
        self.req = Toggle.Request()

    def send_request(self, command):
        if command == "ON":
            self.req.turn_on = True
        elif command == "OFF":
            self.req.turn_on = False
        else:
            self.get_logger().error("Type exactly ON or OFF.")
            return None

        self.future = self.cli.call_async(self.req)
        rclpy.spin_until_future_complete(self, self.future)
        return self.future.result()

def main(args=None):
    rclpy.init(args=args)
    
    if len(sys.argv) < 2:
        print("Please type ON or OFF. Example: ros2 run amr_safety_monitor switch OFF")
        return

    command = sys.argv[1].upper()
    client = SwitchClient()
    response = client.send_request(command)
    
    if response:
        client.get_logger().info(f"Robot says: {response.message}")

    client.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()