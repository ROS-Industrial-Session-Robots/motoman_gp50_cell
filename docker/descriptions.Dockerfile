# syntax=docker/dockerfile:1
# Data-only image with the GP50 description (URDF, meshes) and the MoveIt config (SRDF and MoveIt
# files), as one ament prefix in /opt/robot_descriptions. Other containers mount it read-only
# (docker image mount), e.g. move_group_server, so they need no rebuild to switch robots.
# The image cannot run: it contains nothing else.
FROM ros:jazzy-ros-base AS build

SHELL ["/bin/bash", "-o", "pipefail", "-c"]
ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    python3-colcon-common-extensions \
    python3-vcstool \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /ros2_ws
COPY . /ros2_ws/src/motoman_gp50
# Yaskawa's support packages (all robots; only the GP50 ones are built below)
RUN vcs import /ros2_ws/src < /ros2_ws/src/motoman_gp50/dependencies.repos

ARG PREFIX=/opt/robot_descriptions

RUN source /opt/ros/jazzy/setup.bash \
    && colcon build --merge-install --install-base "${PREFIX}" \
       --packages-select motoman_resources motoman_gp50_support gp50_cell_description gp50_moveit_config \
       --cmake-args -DBUILD_TESTING=OFF

# How to load the robot from this image (URDF, SRDF, MoveIt config)
COPY docker/robot.env ${PREFIX}/robot.env

FROM scratch
ARG PREFIX=/opt/robot_descriptions
COPY --from=build ${PREFIX} ${PREFIX}
