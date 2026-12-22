# ROS2 Warehouse Robot

A simulated warehouse AMR built with ROS2 Jazzy and Gazebo Harmonic. It drives itself to goals, stops for obstacles, and is on its way to mapping the warehouse and running pick missions with Nav2. I'm building it step by step to learn ROS2.

## What works so far
- A differential-drive AMR described in URDF/xacro: body, two drive wheels, two casters and a lidar, with collision shapes and inertia
- The robot spawns in Gazebo (Harmonic) and drives with the keyboard
- Gazebo's DiffDrive plugin turns velocity commands into wheel speeds and publishes odometry
- A ros_gz bridge connects Gazebo and ROS (`cmd_vel`, `odom`, `tf`, `joint_states`, `clock`, `scan`)
- A simulated 360° 2D lidar (10 Hz, 0.12–12 m range) publishing `sensor_msgs/LaserScan` on `/scan`
- A 10 × 10 m warehouse world with two shelf rows, a low pallet and a charging dock
- **Go-to-goal controller:** proportional control on heading and distance, with speed limits, a 3° heading tolerance, and a stop within 10 cm of the goal
- **Goal set from the command line** with ROS parameters (`goal_x`, `goal_y`)
- **Lidar safety stop:** blocks forward motion when anything is within 0.5 m in a ±30° sector ahead, while still allowing the robot to turn
- **Odometry calibration:** found a systematic 8% heading error by comparing ground truth with odometry, traced it to the wheel–floor contact model, and cut position drift from 1.3 m to under 1 cm
- Unit tests (pytest) for the geometry helpers, plus flake8 and pep257 style checks
- A battery status publisher and a monitor node that warns once when the battery gets low

## TF tree
![TF tree](docs/images/tf_tree.png)

## Packages
| Package | Contents |
|---|---|
| `warehouse_bot` | Python nodes: `go_to_goal` (controller + safety stop), battery status publisher and monitor; `geometry.py` helpers (angle wrapping, distance/heading to goal, quaternion to yaw, clamp, lidar sector distance) with unit tests |
| `warehouse_description` | Robot model (xacro), warehouse world, RViz and Gazebo launch files, bridge config |

## How to run
```bash
cd ~/warehouse_ws
colcon build --symlink-install
source install/setup.bash

# View the model in RViz
ros2 launch warehouse_description display.launch.py

# Run it in Gazebo
ros2 launch warehouse_description gazebo.launch.py

# Drive it to a goal (second terminal)
ros2 run warehouse_bot go_to_goal --ros-args -p goal_x:=-3.0 -p goal_y:=0.5

# Or drive it with the keyboard
ros2 run teleop_twist_keyboard teleop_twist_keyboard

# Run the tests
colcon test --packages-select warehouse_bot && colcon test-result --verbose
```

## Snapshots

![Snapshot of the robot driving in Gazebo](docs/images/gazebo.png)
![AMR in the warehouse](docs/images/gazebo_world.png)
![AMR's Lidar POV](docs/images/rviz.png)

## Progress
- [x] Workspace and package setup
- [x] Battery status publisher and monitor
- [x] Robot model in RViz
- [x] Robot in Gazebo, driving with keyboard teleop
- [x] Lidar and a warehouse world
- [x] Go-to-goal controller
- [x] Goal as ROS parameters
- [x] Odometry drift fix
- [x] Lidar obstacle stop
- [ ] Mapping (SLAM)
- [ ] Navigation (Nav2)
- [ ] Warehouse mission node
- [ ] Demo GIF and CI