import math

from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan

from warehouse_bot.geometry import (
    clamp,
    distance_and_angle_to_goal,
    min_distance_in_sector,
    normalize_angle,
    yaw_from_quaternion,
)


K_ANGULAR = 1.5
MAX_ANGULAR = 1.0
ANGLE_TOLERANCE = math.radians(3.0)
K_LINEAR = 0.5
MAX_LINEAR = 0.4
GOAL_TOLERANCE = 0.10
DRIVE_ANGLE = math.radians(15.0)
STOP_DISTANCE = 0.5
FRONT_HALF_WIDTH = math.radians(30.0)


class GoToGoal(Node):

    def __init__(self):
        super().__init__('go_to_goal')
        self.declare_parameter('goal_x', 3.0)
        self.goal_x = self.get_parameter('goal_x').value
        self.declare_parameter('goal_y', 1.0)
        self.goal_y = self.get_parameter('goal_y').value
        self.get_logger().info(f'Goal: ({self.goal_x:.2f}, {self.goal_y:.2f})')
        # Robot pose: None until the first odom message arrives
        self.x = None
        self.y = None
        self.yaw = None
        self.goal_reached = False
        # Closest obstacle ahead: inf until the first scan arrives
        self.front_distance = math.inf
        self.cmd_pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.odom_sub = self.create_subscription(Odometry, 'odom', self.on_odom, 10)
        self.scan_sub = self.create_subscription(
            LaserScan, 'scan', self.on_scan, qos_profile_sensor_data)
        self.timer = self.create_timer(0.1, self.control_loop)

    def on_odom(self, msg):
        self.x = msg.pose.pose.position.x
        self.y = msg.pose.pose.position.y
        q = msg.pose.pose.orientation
        self.yaw = yaw_from_quaternion(q.x, q.y, q.z, q.w)

    def on_scan(self, msg):
        self.front_distance = min_distance_in_sector(
            msg.ranges, msg.angle_min, msg.angle_increment, FRONT_HALF_WIDTH)

    def control_loop(self):
        if self.x is None:
            return  # no odometry yet, nothing to do
        distance, angle_to_goal = distance_and_angle_to_goal(
            self.x, self.y, self.goal_x, self.goal_y)
        heading_error = normalize_angle(angle_to_goal - self.yaw)
        self.get_logger().info(
            f'distance {distance:.2f} m, heading error {math.degrees(heading_error):.1f} deg'
        )

        cmd = Twist()

        # Case 1: arrived, stop and skip the rest
        if distance < GOAL_TOLERANCE:
            if not self.goal_reached:
                self.get_logger().info('Goal reached!')
                self.goal_reached = True
            self.cmd_pub.publish(cmd)
            return

        # Cases 2-3: turn towards the goal
        if abs(heading_error) > ANGLE_TOLERANCE:
            cmd.angular.z = clamp(K_ANGULAR * heading_error, MAX_ANGULAR)

        # Cases 3-4: drive forward when roughly facing the goal, unless blocked
        if abs(heading_error) < DRIVE_ANGLE:
            if self.front_distance < STOP_DISTANCE:
                self.get_logger().warn(
                    f'Obstacle {self.front_distance:.2f} m ahead, holding position',
                    throttle_duration_sec=1.0)
            else:
                cmd.linear.x = clamp(K_LINEAR * distance, MAX_LINEAR)

        self.cmd_pub.publish(cmd)


def main():
    rclpy.init()
    node = GoToGoal()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
