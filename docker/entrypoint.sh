#!/usr/bin/env bash
set -e

source /opt/ros/jazzy/setup.bash

gp50_workspace="${GP50_WORKSPACE:-/home/ros2_ws}"

build_gp50_workspace() {
    cd "${gp50_workspace}"
    # Host and container paths differ; keep their CMake caches and installs separate.
    colcon --log-base log_docker build \
        --base-paths src \
        --build-base build_docker \
        --install-base install_docker \
        --symlink-install \
        --packages-up-to gp50_bringup \
        --cmake-args -DBUILD_TESTING=OFF -DCMAKE_BUILD_TYPE=Release
    source "${gp50_workspace}/install_docker/setup.bash"
}

case "${1:-}" in
    gp50-mock)
        shift
        build_gp50_workspace
        exec ros2 launch gp50_bringup bringup.launch.py use_mock_hardware:=true "$@"
        ;;
    gp50-real)
        shift
        build_gp50_workspace
        exec ros2 launch gp50_bringup bringup.launch.py use_mock_hardware:=false "$@"
        ;;
esac

if [[ -f "${gp50_workspace}/install_docker/setup.bash" ]]; then
    source "${gp50_workspace}/install_docker/setup.bash"
fi

exec "$@"
