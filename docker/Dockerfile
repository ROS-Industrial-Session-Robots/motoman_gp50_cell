FROM ros:jazzy-ros-base-noble

ARG DEBIAN_FRONTEND=noninteractive
ARG HOST_UID=1000
ARG HOST_GID=1000

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        ca-certificates \
        cmake \
        git \
        python3-colcon-common-extensions \
        ros-jazzy-moveit \
        ros-jazzy-moveit-setup-assistant \
        ros-jazzy-rmw-cyclonedds-cpp \
        ros-jazzy-rmw-fastrtps-cpp \
        ros-jazzy-ros2-control \
        ros-jazzy-ros2-controllers \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --gid "${HOST_GID}" gp50 \
    && useradd --uid "${HOST_UID}" --gid "${HOST_GID}" \
        --create-home --shell /bin/bash gp50

COPY entrypoint.sh /usr/local/bin/gp50-entrypoint
RUN chmod +x /usr/local/bin/gp50-entrypoint

ENV GP50_WORKSPACE=/home/ros2_ws

USER gp50
WORKDIR /home/ros2_ws

ENTRYPOINT ["/usr/local/bin/gp50-entrypoint"]
CMD ["bash"]
