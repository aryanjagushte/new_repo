#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from new_interface.msg import ObstacleDetection
from new_interface.srv import Toggle

class ObstacleDetector(Node):
    def __init__(self):
        super().__init__('obstacle_detector')
        
        # Simple ON/OFF switch
        self.is_on = True
        
        # Subscriber and Publisher
        self.scan_sub = self.create_subscription(LaserScan, '/scan', self.scan_callback, 10)
        self.safety_pub = self.create_publisher(ObstacleDetection, '/robot_safety_report', 10)
            
        # The Service Server
        self.srv = self.create_service(Toggle, 'power_switch', self.switch_callback)

    def switch_callback(self, request, response):
        # Apply the ON or OFF request
        self.is_on = request.turn_on
        
        if self.is_on:
            self.get_logger().info('Robot turned ON')
            response.message = 'System is ON'
        else:
            self.get_logger().info('Robot turned OFF')
            response.message = 'System is OFF'
            
        response.is_done = True
        return response

    def scan_callback(self, msg):
        custom_msg = ObstacleDetection()
        
        # Check if the switch is OFF
        if self.is_on == False:
            custom_msg.min_distance = 0.0
            custom_msg.front_distance = 0.0
            custom_msg.left_distance = 0.0
            custom_msg.right_distance = 0.0
            custom_msg.back_distance = 0.0
            custom_msg.risk_level = "OFF"
            self.safety_pub.publish(custom_msg)
            return

        # --- Normal Math when ON ---
        total_rays = len(msg.ranges)
        
        def get_min_in_slice(start_pct, end_pct):
            start_idx = int(total_rays * start_pct)
            end_idx = int(total_rays * end_pct)
            slice_rays = [r for r in msg.ranges[start_idx:end_idx] if msg.range_min < r < msg.range_max]
            return min(slice_rays) if slice_rays else 99.0

        all_valid_ranges = [r for r in msg.ranges if msg.range_min < r < msg.range_max]
        if not all_valid_ranges:
            return
            
        custom_msg.min_distance = min(all_valid_ranges)
        custom_msg.front_distance = get_min_in_slice(0.375, 0.625)
        custom_msg.right_distance = get_min_in_slice(0.125, 0.375)
        custom_msg.left_distance = get_min_in_slice(0.625, 0.875)
        
        back_slice_1 = [r for r in msg.ranges[0:int(total_rays * 0.125)] if msg.range_min < r < msg.range_max]
        back_slice_2 = [r for r in msg.ranges[int(total_rays * 0.875):total_rays] if msg.range_min < r < msg.range_max]
        back_combined = back_slice_1 + back_slice_2
        custom_msg.back_distance = min(back_combined) if back_combined else 99.0

        if custom_msg.min_distance < 0.5:
            custom_msg.risk_level = "EMERGENCY"
        elif custom_msg.min_distance < 1.0:
            custom_msg.risk_level = "WARNING"
        else:
            custom_msg.risk_level = "SAFE"

        self.safety_pub.publish(custom_msg)

def main(args=None):
    rclpy.init(args=args)
    node = ObstacleDetector()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()