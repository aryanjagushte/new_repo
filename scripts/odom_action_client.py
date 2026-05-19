#!/usr/bin/env python3
import sys
import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from new_interface.action import OdomTesting

class OdomTrackerClient(Node):
    def __init__(self):
        super().__init__('odom_tracker_client')
        self._action_client = ActionClient(self, OdomTesting, 'run_odom_test')

    def send_goal(self, distance):
        goal_msg = OdomTesting.Goal()
        goal_msg.target_distance = float(distance)

        self.get_logger().info('Connecting to AMR Test Server...')
        self._action_client.wait_for_server()

        self._send_goal_future = self._action_client.send_goal_async(
            goal_msg, feedback_callback=self.feedback_callback)
        self._send_goal_future.add_done_callback(self.goal_response_callback)

    def feedback_callback(self, feedback_msg):
        feedback = feedback_msg.feedback
        self.get_logger().info(f'{feedback.status_message} | Traveled: {feedback.current_distance:.2f} m')

    def goal_response_callback(self, future):
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().error('Test rejected by server.')
            return

        self.get_logger().info('*** TEST ACTIVE: PLEASE DRIVE THE ROBOT MANUALLY ***')
        self._get_result_future = goal_handle.get_result_async()
        self._get_result_future.add_done_callback(self.get_result_callback)

    def get_result_callback(self, future):
        result = future.result().result
        self.get_logger().info('====================================')
        self.get_logger().info(f'TEST SUCCESSFUL! Robot traveled {result.actual_distance_traveled:.2f} meters.')
        self.get_logger().info('====================================')
        rclpy.shutdown()

def main(args=None):
    rclpy.init(args=args)
    
    if len(sys.argv) < 2:
        print("Usage: ros2 run amr_safety_monitor odom_client [TARGET_DISTANCE_IN_METERS]")
        return
        
    distance = float(sys.argv[1])
    action_client = OdomTrackerClient()
    action_client.send_goal(distance)
    
    rclpy.spin(action_client)

if __name__ == '__main__':
    main()