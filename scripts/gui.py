#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from new_interface.msg import ObstacleDetection
import tkinter as tk
import threading

class GuiDistanceMonitor(Node):
    def __init__(self, gui_update_callback):
        super().__init__('gui_distance_monitor')
        # We store the function that updates the GUI
        self.gui_update_callback = gui_update_callback
        
        # Subscribe to our custom topic
        self.sub = self.create_subscription(
            ObstacleDetection, '/robot_safety_report', self.report_callback, 10)

    def report_callback(self, msg):
        # Every time a message arrives, send it directly to the GUI
        self.gui_update_callback(msg)


class AmrDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("AMR Radar Dashboard")
        self.root.geometry("450x350")
        
        # Clean, minimalist dark theme
        self.bg_color = "#121212"
        self.fg_color = "#E0E0E0"
        self.root.configure(bg=self.bg_color)
        
        # Fonts
        self.title_font = ("Helvetica", 16, "bold")
        self.data_font = ("Helvetica", 14)
        self.alert_font = ("Helvetica", 16, "bold")

        # Top Title
        tk.Label(root, text="360° AMR RADAR", font=self.title_font, bg=self.bg_color, fg=self.fg_color).pack(pady=15)

        # Frame for the cross layout (Radar display)
        cross_frame = tk.Frame(root, bg=self.bg_color)
        cross_frame.pack(pady=10)

        # Radar Labels arranged in a grid
        self.lbl_front = tk.Label(cross_frame, text="[F] -- m", font=self.data_font, bg=self.bg_color, fg=self.fg_color)
        self.lbl_front.grid(row=0, column=1, pady=5)

        self.lbl_left = tk.Label(cross_frame, text="[L] -- m", font=self.data_font, bg=self.bg_color, fg=self.fg_color)
        self.lbl_left.grid(row=1, column=0, padx=25)

        self.lbl_right = tk.Label(cross_frame, text="[R] -- m", font=self.data_font, bg=self.bg_color, fg=self.fg_color)
        self.lbl_right.grid(row=1, column=2, padx=25)

        self.lbl_back = tk.Label(cross_frame, text="[B] -- m", font=self.data_font, bg=self.bg_color, fg=self.fg_color)
        self.lbl_back.grid(row=2, column=1, pady=5)

        # Status Frame at the bottom
        status_frame = tk.Frame(root, bg=self.bg_color)
        status_frame.pack(pady=20)

        self.lbl_closest = tk.Label(status_frame, text="Closest Object: -- m", font=self.data_font, bg=self.bg_color, fg=self.fg_color)
        self.lbl_closest.pack()

        self.lbl_status = tk.Label(status_frame, text="STATUS: WAITING", font=self.alert_font, bg=self.bg_color, fg="#888888")
        self.lbl_status.pack(pady=5)

    def update_data(self, msg):
        # Update labels dynamically when ROS2 thread receives data
        self.lbl_front.config(text=f"[F] {msg.front_distance:.2f} m")
        self.lbl_left.config(text=f"[L] {msg.left_distance:.2f} m")
        self.lbl_right.config(text=f"[R] {msg.right_distance:.2f} m")
        self.lbl_back.config(text=f"[B] {msg.back_distance:.2f} m")
        
        self.lbl_closest.config(text=f"Closest Object: {msg.min_distance:.2f} m")

        # Color-coded risk assessment
        if msg.risk_level == "EMERGENCY":
            self.lbl_status.config(text=f"STATUS: {msg.risk_level} - STOPPING!", fg="#FF4444") # Red
        elif msg.risk_level == "WARNING":
            self.lbl_status.config(text=f"STATUS: {msg.risk_level} - SLOW DOWN", fg="#FFBB33") # Yellow
        else:
            self.lbl_status.config(text=f"STATUS: {msg.risk_level} - CLEAR", fg="#00C851") # Green


def ros2_thread_function(node):
    # This runs continuously in the background
    rclpy.spin(node)


def main(args=None):
    rclpy.init(args=args)
    
    # 1. Initialize the UI
    root = tk.Tk()
    dashboard = AmrDashboard(root)
    
    # 2. Initialize the ROS2 Node
    # We use root.after(0, ...) to safely push data from the ROS thread to the GUI thread
    node = GuiDistanceMonitor(lambda msg: root.after(0, dashboard.update_data, msg))
    
    # 3. Start the background ROS2 listener thread
    ros_thread = threading.Thread(target=ros2_thread_function, args=(node,), daemon=True)
    ros_thread.start()
    
    # 4. Start the GUI event loop (Blocks terminal until window is closed)
    root.mainloop()
    
    # 5. Clean shutdown when the user closes the GUI window
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()