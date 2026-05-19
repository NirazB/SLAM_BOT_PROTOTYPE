import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():

    pkg_dir   = get_package_share_directory('esp32_bot')
    urdf_file = os.path.join(pkg_dir, 'urdf', 'esp32_bot.urdf')
    rviz_file = os.path.join(pkg_dir, 'rviz', 'esp32_bot.rviz')

    with open(urdf_file, 'r') as f:
        robot_description = f.read()

    return LaunchDescription([

        # ── 1. robot_state_publisher ──────────────────────────────
        # Publishes: base_link → wheel_left, wheel_right, caster_wheel
        # Also publishes base_link → laser on /tf_static (time=0)
        # The laser static TF from here ALONE is not enough for SLAM.
        Node(
            package    = 'robot_state_publisher',
            executable = 'robot_state_publisher',
            name       = 'robot_state_publisher',
            output     = 'screen',
            parameters = [{'robot_description': robot_description,
                           'use_sim_time': False}],
        ),

        # ── 2. joint_state_publisher ──────────────────────────────
        # Publishes /joint_states so wheels animate in RViz.
        Node(
            package    = 'joint_state_publisher',
            executable = 'joint_state_publisher',
            name       = 'joint_state_publisher',
            output     = 'screen',
            parameters = [{'use_sim_time': False}],
        ),

        # ── 3. tf_relay ───────────────────────────────────────────
        # Bridges /tf_raw (TransformStamped from ESP32 odom→base_link)
        # → /tf (TFMessage for RViz2 + SLAM toolbox)
        Node(
            package    = 'esp32_bot',
            executable = 'tf_relay',
            name       = 'tf_relay',
            output     = 'screen',
        ),

        # ── 4. base_link → laser static TF (THE KEY FIX) ─────────
        # Publishes on /tf_static with proper latched QoS.
        # Values match URDF joint_laser origin:
        #   xyz="0.045 0.0 0.071"  rpy="0 0 0"
        # This goes into tf2's STATIC cache — SLAM toolbox finds
        # it regardless of timestamp used in lookupTransform.
        Node(
            package    = 'tf2_ros',
            executable = 'static_transform_publisher',
            name       = 'base_link_to_laser_tf',
            output     = 'screen',
            arguments  = [
                '--x',         '0.045',
                '--y',         '0.0',
                '--z',         '0.071',
                '--yaw',       '0.0',
                '--pitch',     '0.0',
                '--roll',      '0.0',
                '--frame-id',  'base_link',
                '--child-frame-id', 'laser',
            ],
        ),

        # ── 5. RViz2 ──────────────────────────────────────────────
        Node(
            package    = 'rviz2',
            executable = 'rviz2',
            name       = 'rviz2',
            output     = 'screen',
            arguments  = ['-d', rviz_file],
        ),
    ])