"""Motoman GP50 bringup: robot_state_publisher, ros2_control_node and controllers. No MoveIt.

Mock hardware (default):  ros2 launch gp50_bringup bringup.launch.py
Real robot (YRC1000):     ros2 launch gp50_bringup bringup.launch.py use_mock_hardware:=false robot_ip:=<ip>

move_group runs separately (move_group_server container, or:
ros2 launch gp50_moveit_config move_group.launch.py).
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import Command, FindExecutable, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def _is_true(context, name):
    return LaunchConfiguration(name).perform(context).lower() in ("1", "true", "yes", "on")


def _launch_setup(context):
    moveit_config = FindPackageShare("gp50_moveit_config")
    use_mock_hardware = _is_true(context, "use_mock_hardware")

    # Controlled URDF: GP50 description + ros2_control (mock_components or the Yaskawa RTLL driver)
    robot_description = ParameterValue(
        Command(
            [
                FindExecutable(name="xacro"),
                " ",
                PathJoinSubstitution([moveit_config, "config", "motoman_gp50.urdf.xacro"]),
                " use_fake_hardware:=",
                "true" if use_mock_hardware else "false",
                " robot_ip:=",
                LaunchConfiguration("robot_ip"),
                " robot_port:=",
                LaunchConfiguration("robot_port"),
                " control_mode:=",
                LaunchConfiguration("control_mode"),
            ]
        ),
        value_type=str,
    )

    trajectory_spawner_arguments = ["gp50_arm_controller", "--controller-manager-timeout", "30"]
    # On the physical robot the trajectory controller starts inactive unless requested
    if not use_mock_hardware and not _is_true(context, "activate_controller"):
        trajectory_spawner_arguments.append("--inactive")

    return [
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            output="screen",
            parameters=[{"robot_description": robot_description}],
        ),
        Node(
            package="controller_manager",
            executable="ros2_control_node",
            output="screen",
            parameters=[PathJoinSubstitution([moveit_config, "config", "ros2_controllers.yaml"])],
            # The controller manager reads the URDF from the topic of robot_state_publisher
            remappings=[("/controller_manager/robot_description", "/robot_description")],
        ),
        Node(
            package="controller_manager",
            executable="spawner",
            output="screen",
            arguments=["joint_state_broadcaster", "--controller-manager-timeout", "30"],
        ),
        Node(
            package="controller_manager",
            executable="spawner",
            output="screen",
            arguments=trajectory_spawner_arguments,
        ),
    ]


def generate_launch_description():
    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "use_mock_hardware",
                default_value="true",
                description="ros2_control mock hardware instead of the YRC1000 driver.",
            ),
            DeclareLaunchArgument(
                "robot_ip", default_value="192.168.5.31", description="IP address of the YRC1000 controller."
            ),
            DeclareLaunchArgument("robot_port", default_value="11000", description="RTLL UDP port."),
            DeclareLaunchArgument(
                "control_mode", default_value="0", description="Initial RTLL mode; 0 keeps the driver idle."
            ),
            DeclareLaunchArgument(
                "activate_controller",
                default_value="false",
                description=(
                    "Real robot only: activate the trajectory controller at startup. It is loaded "
                    "inactive by default for physical-robot safety."
                ),
            ),
            OpaqueFunction(function=_launch_setup),
        ]
    )
