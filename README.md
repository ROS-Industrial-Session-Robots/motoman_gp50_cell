# GP50 with YRC1000 controller

## Dependencies

From the ROS 2 workspace, import Yaskawa's support packages (`motoman_gp50_support`,
`motoman_resources`; the other robots in that repository are not built):
```sh
vcs import src < src/motoman_gp50/dependencies.repos
```

## Dependencies to real robot driver

From the ROS 2 workspace:
```sh
vcs import src < src/motoman_gp50/real_robot.repos
```


## On Real robot

[Enter Maintenance mode](https://knowledge.motoman.com/hc/en-us/articles/33650154134802-Every-way-to-enter-Maintenance-Mode-on-the-YRC1000)

In short: Press and hold the physical MAIN MENU button on the pendant while restarting the controller.

[Upgrading Controller Software on YRC1000 and YRC1000micro](https://knowledge.motoman.com/hc/en-us/articles/4408080348951-Upgrading-Controller-Software-on-YRC1000-and-YRC1000micro)

Management Mode:(16x 9)

Safety factory (16x 5)
5555555555555555



## Set IP of the robot

[Yaskawa Ethernet Setup](https://knowledge.motoman.com/hc/en-us/articles/1500009833761-How-to-Connect-Ethernet-to-a-YRC-Controller)

Modify the IP and then press the keyboard’s ENTER button and not REGISTER.

Then in the Option Function, press again the keyboard's `ENTER` button to save the IP.

New Yaskawa IP:
192.168.5.31


## Load the config.dat file

Start the yaskawa in normal/user mode.

No need to enter maintenance, you can stay on user mode in the teach pendant.

Modify the IP of the config.dat: it should be the IP of the Computer you use to control the robot.

Copy `config.dat` into the usb stick. Restart the controller in user mode.

Load the config.dat into the controller's SRAM.

Do this in normal/user mode:
1. Press RESET to acknowledge Alarm 8010.
2. Select EX. MEMORY → DEVICE.
3. Choose USB:Pendant.
4. Select EX. MEMORY → LOAD.
5. Select USER DEFINED FILE — not “File/General Data.”
6. Highlight config.dat.
7. Press SELECT so a star appears.
8. Press ENTER, then YES.
9. Restart the controller in normal/user mode.

## Run the JOB

```text
NOP
SKILLSND "command_off"
SKILLSND "joint_position_control"
WAIT IN#(N)=ON
SKILLSND "command_off"
ADVINIT
END
```

N = any integer you want.

On the Teach pendant:
1. Turn the mode key to **AUTOMATIC**
2. Select the first line (NOP)
3. Press `SERVO ON READY` button (in the middle of the teach pendant)
4. Press Start : big green button on top of the teach pendant


## Generate moveit config for real robot

The MoveIt configuration is in `gp50_moveit_config`. It now supports two
explicit hardware paths:

- `demo.launch.py` uses `mock_components/GenericSystem` and does not connect to the physical robot.
- `real_robot.launch.py` uses
  `yaskawa_ros2control_hw_interface/YaskawaRTLLUDPHardwareInterface`.

The addresses have different purposes:

- YRC1000 LAN2/robot address: `192.168.5.31`
- ROS computer address in the controller's `config.dat`: `192.168.5.30`
- RTLL UDP port: `11000`

The current hardware plugin receives `robot_ip:=192.168.5.31`, but it presently
learns the UDP peer from the first packet sent by the controller. Therefore the
`IP=192.168.5.30` setting in `config.dat` is still what directs controller
traffic to this computer.

## Docker workflow

The Jazzy image in `docker/` contains the ROS, ros2_control, and build
dependencies. The host `ypb_ws` is bind-mounted at `/home/ros2_ws`; the ROS
packages are not copied into the image. Each service runs an incremental
`colcon build --symlink-install --packages-up-to gp50_bringup` before
launching, so source edits do not require rebuilding the image.

The containers run `gp50_bringup` only: `robot_state_publisher`,
`ros2_control_node` and the controllers, **without MoveIt**. Start `move_group`
(and RViz) separately, e.g. with the generic `move_group_server` container and
the descriptions image of this repository:

```bash
docker compose --profile descriptions build gp50_descriptions
# in move_group_server/
ROBOT_DESCRIPTIONS_IMAGE=motoman_gp50_descriptions:jazzy docker compose --profile rviz up
```

The Compose file provides separate profiles (`mock`, `real`) so mock and
physical hardware cannot start together accidentally. A local ignored `.env` is already configured
for this checkout. When using the repository on another computer, copy
`.env.example` to `.env` and set `HOST_UID` and `HOST_GID` from `id -u` and
`id -g` so build products remain owned by the host user.

Allow local Docker containers to connect to the X server before starting RViz:

```bash
xhost +local:docker
```

RViz uses Mesa software rendering by default because the container does not
require access to the host `/dev/dri` graphics devices. Set
`LIBGL_ALWAYS_SOFTWARE=0` in `docker/.env` if direct GPU rendering has been
configured separately.

Start the robot with mocked ros2_control hardware:

```bash
cd ~/gp50_pitasc_project/ypb_ws/src/motoman_gp50/docker
docker compose --profile mock up --build
```

After the first image build, source-code changes only require:

```bash
docker compose --profile mock up
```

For the physical robot, optionally copy and edit the environment template:

```bash
cp .env.example .env
```

Then start the real-hardware launch:

```bash
docker compose --profile real up --build
```

After the dependency image exists, omit `--build` here as well. Rebuild the
image only when `Dockerfile` or its system dependencies change.

The real service uses host networking so the YRC1000 can send RTLL UDP packets
to the ROS computer. Its `gp50_arm_controller` is loaded inactive unless
`ACTIVATE_CONTROLLER=true` is set. Inspect the robot state and cell before activating it from
another terminal:

```bash
docker compose --profile real exec gp50_real \
  ros2 control list_controllers
```

Stop the selected profile with Ctrl-C, followed by:

```bash
docker compose --profile mock down
# or
docker compose --profile real down
```

Build and source the workspace:

```bash
cd /home/ros2-04/yaskawa/yaskawa_ws
source /opt/ros/jazzy/setup.bash
colcon build --symlink-install --packages-up-to gp50_moveit_config
source install/setup.bash
```

Run the simulation-only MoveIt setup (with mock ros2_control system):

```bash
ros2 launch gp50_moveit_config demo.launch.py use_rviz:=true
```

Or only the robot side (mock hardware, controllers, no MoveIt), with `move_group`
started separately:

```bash
ros2 launch gp50_bringup bringup.launch.py                          # mock hardware
ros2 launch gp50_bringup bringup.launch.py use_mock_hardware:=false # YRC1000
ros2 launch gp50_moveit_config move_group.launch.py
```

Before using the physical robot, start the MotoPlus application and its JBI job
so the controller sends RTLL packets to the ROS computer. Then launch the real
configuration:

```bash
ros2 launch gp50_moveit_config real_robot.launch.py \
  robot_ip:=192.168.5.31 robot_port:=11000
```

For safety, `gp50_arm_controller` is loaded **inactive** by default. Confirm it
with:

```bash
ros2 control list_controllers
```

Only after the cell is clear, the robot state in RViz agrees with the pendant,
the emergency stop is accessible, and the first test is prepared at restricted
speed, activate trajectory execution:

```bash
ros2 control switch_controllers --activate gp50_arm_controller --strict
```

Deactivate it with:

```bash
ros2 control switch_controllers --deactivate gp50_arm_controller --strict
```

ROS and MoveIt joint positions are radians. The ROS 2 hardware interface
converts outgoing joint commands from radians to the degree values expected by
the MotoPlus RTLL application.


## Changelog — 2026-09-29

- Updated `config/motoman_gp50.urdf.xacro` with fake/real hardware selection and
  defaults for robot IP `192.168.5.31`, port `11000`, and idle control mode `0`.
- Updated `config/motoman_gp50.ros2_control.xacro` to use the Yaskawa RTLL UDP
  plugin on the real path, retain mock hardware as the default, declare all four
  joint state interfaces required by the plugin (`position`, `velocity`,
  `torque`, and `setpoint`), and declare its two required GPIO blocks.
- Updated `config/ros2_controllers.yaml` to run at `250 Hz`, matching the
  configured `0.004 s` RTLL period, and to require zero end velocity.
- Updated `config/moveit_controllers.yaml` with
  `action_ns: follow_joint_trajectory`, `default: true`, and trajectory execution
  tolerances. These fields belong to MoveIt's controller mapping, not to the
  `controller_manager` section of `ros2_controllers.yaml`.
- Added `launch/real_robot.launch.py`. It starts robot state publishing,
  `ros2_control`, MoveIt, and optional RViz; its trajectory controller remains
  inactive unless explicitly requested.
- Added the real hardware, controller, and launch runtime dependencies to
  `package.xml` and synchronized `.setup_assistant` interface metadata.
- Verified fake and real Xacro expansion, XML structure, YAML parsing, Python
  syntax, launch argument construction, and a clean temporary `colcon` build of
  `gp50_moveit_config` and its dependencies. A live ROS graph/on-robot motion
  test was not performed.
