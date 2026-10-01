"""Launch MoveIt and ros2_control for the physical Motoman GP50."""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from moveit_configs_utils import MoveItConfigsBuilder


def _launch_setup(context):
    robot_ip = LaunchConfiguration("robot_ip").perform(context)
    robot_port = LaunchConfiguration("robot_port").perform(context)
    control_mode = LaunchConfiguration("control_mode").perform(context)
    activate_controller = (
        LaunchConfiguration("activate_controller").perform(context).lower()
        in ("1", "true", "yes", "on")
    )

    moveit_config = (
        MoveItConfigsBuilder(
            "motoman_gp50", package_name="gp50_moveit_config"
        )
        .robot_description(
            mappings={
                "use_fake_hardware": "false",
                "robot_ip": robot_ip,
                "robot_port": robot_port,
                "control_mode": control_mode,
            }
        )
        .to_moveit_configs()
    )

    package_share = get_package_share_directory("gp50_moveit_config")
    ros2_controllers = os.path.join(
        package_share, "config", "ros2_controllers.yaml"
    )
    rviz_config = os.path.join(package_share, "config", "moveit.rviz")

    trajectory_spawner_arguments = [
        "gp50_arm_controller",
        "--controller-manager",
        "/controller_manager",
        "--controller-manager-timeout",
        "30",
    ]
    if not activate_controller:
        trajectory_spawner_arguments.append("--inactive")

    move_group_configuration = {
        "publish_robot_description_semantic": True,
        "allow_trajectory_execution": True,
        "publish_planning_scene": True,
        "publish_geometry_updates": True,
        "publish_state_updates": True,
        "publish_transforms_updates": True,
        "monitor_dynamics": False,
    }

    return [
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            output="screen",
            parameters=[moveit_config.robot_description],
        ),
        Node(
            package="controller_manager",
            executable="ros2_control_node",
            output="screen",
            parameters=[moveit_config.robot_description, ros2_controllers],
        ),
        Node(
            package="controller_manager",
            executable="spawner",
            output="screen",
            arguments=[
                "joint_state_broadcaster",
                "--controller-manager",
                "/controller_manager",
                "--controller-manager-timeout",
                "30",
            ],
        ),
        Node(
            package="controller_manager",
            executable="spawner",
            output="screen",
            arguments=trajectory_spawner_arguments,
        ),
        Node(
            package="moveit_ros_move_group",
            executable="move_group",
            output="screen",
            parameters=[moveit_config.to_dict(), move_group_configuration],
        ),
        Node(
            package="rviz2",
            executable="rviz2",
            name="rviz2",
            output="log",
            arguments=["-d", rviz_config],
            parameters=[
                moveit_config.planning_pipelines,
                moveit_config.robot_description_kinematics,
                moveit_config.joint_limits,
            ],
            condition=IfCondition(LaunchConfiguration("use_rviz")),
        ),
    ]


def generate_launch_description():
    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "robot_ip",
                default_value="192.168.5.31",
                description="IP address of the YRC1000 controller.",
            ),
            DeclareLaunchArgument(
                "robot_port",
                default_value="11000",
                description="RTLL UDP port.",
            ),
            DeclareLaunchArgument(
                "control_mode",
                default_value="0",
                description="Initial RTLL mode; 0 keeps the driver idle.",
            ),
            DeclareLaunchArgument(
                "activate_controller",
                default_value="false",
                description=(
                    "Activate the trajectory controller at startup. It is loaded "
                    "inactive by default for physical-robot safety."
                ),
            ),
            DeclareLaunchArgument(
                "use_rviz",
                default_value="true",
                description="Start RViz with the MoveIt configuration.",
            ),
            OpaqueFunction(function=_launch_setup),
        ]
    )
