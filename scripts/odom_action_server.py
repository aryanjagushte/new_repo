#!/usr/bin/env python3
import math
import time
import rclpy
from rclpy.node import Node
from rclpy.action import ActionServer
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from nav_msgs.msg import Odometry
from new_interface.action import OdomTesting

class OdomTrackerServer(Node):
    def __init__(self):
        super().__init__('odom_tracker_server')
        self.cb_group = ReentrantCallbackGroup()
        
        # Variables to track position AND velocity
        self.current_x = 0.0
        self.current_y = 0.0
        self.current_vel_x = 0.0
        
        # Subscribe to standard Odometry
        self.odom_sub = self.create_subscription(
            Odometry, '/odom', self.odom_callback, 10, callback_group=self.cb_group)
            
        self._action_server = ActionServer(
            self, OdomTesting, 'run_odom_test', self.execute_callback, callback_group=self.cb_group)
            
        self.get_logger().info('Odometry Test Server is READY. Waiting for requests...')

    def odom_callback(self, msg):
        # Constantly update the robot's current coordinate and velocity
        self.current_x = msg.pose.pose.position.x
        self.current_y = msg.pose.pose.position.y
        self.current_vel_x = msg.twist.twist.linear.x

    def execute_callback(self, goal_handle):
        target = goal_handle.request.target_distance
        self.get_logger().info(f'Goal Accepted: Track robot for {target} meters. Waiting for manual teleop...')
        
        # Track the incremental steps
        last_x = self.current_x
        last_y = self.current_y
        distance_traveled = 0.0
        
        feedback_msg = OdomTesting.Feedback()
        
        # THE ACTION LOOP: Accumulate absolute distance step-by-step
        while distance_traveled < target:
            # 1. Calculate how far we moved in the last 0.1 seconds
            dx = self.current_x - last_x
            dy = self.current_y - last_y
            step_distance = math.sqrt(dx**2 + dy**2)
            
            # 2. Add step to total and update last position
            distance_traveled += step_distance
            last_x = self.current_x
            last_y = self.current_y
            
            # 3. Send live feedback to the client
            feedback_msg.current_distance = distance_traveled
            
            # Formatting the feedback string based on current velocity
            if abs(self.current_vel_x) < 0.01:
                feedback_msg.status_message = "Waiting for user to move robot..."
            elif self.current_vel_x > 0.01:
                feedback_msg.status_message = "Moving FORWARD..."
            else:
                feedback_msg.status_message = "Moving BACKWARD..."
                
            goal_handle.publish_feedback(feedback_msg)
            
            # Check 10 times a second
            time.sleep(0.1)

        # Once the loop finishes, the test is complete
        self.get_logger().info('Target distance reached! Test Complete.')
        goal_handle.succeed()
        
        result = OdomTesting.Result()
        result.success = True
        result.actual_distance_traveled = distance_traveled
        return result

def main(args=None):
    rclpy.init(args=args)
    node = OdomTrackerServer()
    
    # Allows Odometry subscriber and Action loop to run at the same time
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    
    try:
        executor.spin()
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()