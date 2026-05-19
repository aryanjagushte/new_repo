#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from new_interface.msg import ObstacleDetection

class DistanceMonitor(Node):
    def __init__(self):
        super().__init__('distance_monitor')
        
        # Variable to hold the most recent message
        self.latest_msg = None
        
        # Subscribe to our custom topic
        self.sub = self.create_subscription(
            ObstacleDetection, '/robot_safety_report', self.report_callback, 10)
            
        # Create a timer to print the data cleanly (once every 2 seconds)
        timer_period = 2.0  # seconds
        self.timer = self.create_timer(timer_period, self.display_callback)

    def report_callback(self, msg):
        # Quietly update the latest data without printing
        self.latest_msg = msg

    def display_callback(self):
        if self.latest_msg is None:
            return
            
        msg = self.latest_msg
        
        # Clear screen for a static dashboard effect (optional, uncomment if desired)
        # import os
        # os.system('clear')
        
        # Clean, minimalist 360-degree radar UI
        self.get_logger().info('======== 360° AMR RADAR ========')
        self.get_logger().info(f'          [F] {msg.front_distance:>5.2f}m          ')
        self.get_logger().info(f' [L] {msg.left_distance:>5.2f}m     +     [R] {msg.right_distance:>5.2f}m ')
        self.get_logger().info(f'          [B] {msg.back_distance:>5.2f}m          ')
        self.get_logger().info('--------------------------------')
        self.get_logger().info(f'Closest Object : {msg.min_distance:.2f}m')
        
        if msg.risk_level == "EMERGENCY":
            self.get_logger().error(f'STATUS: {msg.risk_level} - STOPPING!')
        elif msg.risk_level == "WARNING":
            self.get_logger().warn(f'STATUS: {msg.risk_level} - SLOW DOWN.')
        else:
            self.get_logger().info(f'STATUS: {msg.risk_level} - ALL CLEAR.')
        self.get_logger().info('================================\n')

def main(args=None):
    rclpy.init(args=args)
    node = DistanceMonitor()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()