# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Vector Robotics

"""Convert Vector internal actions to Benchmark standard format."""
from __future__ import annotations

import math
from typing import Any

import numpy as np


def convert_onering_to_benchmark(
    onering_action: str,
    robot_pose: list[float],
    step_size: float = 0.25,
    rotation_deg: float = 30.0,
) -> dict[str, Any]:
    """
    Convert OneRING discrete action to Benchmark base action.

    Args:
        onering_action: OneRING action string (move_forward, rotate_left, etc.)
        robot_pose: Current robot pose [x, y, z, qw, qx, qy, qz]
        step_size: Forward step size in meters
        rotation_deg: Rotation angle in degrees

    Returns:
        Benchmark action dict: {"action": "base", "target": [x, y, yaw]}
    """
    x, y, z = robot_pose[0], robot_pose[1], robot_pose[2]
    qw, qx, qy, qz = robot_pose[3], robot_pose[4], robot_pose[5], robot_pose[6]

    # Convert quaternion to yaw
    yaw = math.atan2(2 * (qw * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz))

    # OneRING checkpoints use both the historical ``move_forward`` naming and
    # the current model's ``move_ahead``/``move_back`` naming.
    if onering_action in ("move_forward", "move_ahead"):
        new_x = x + step_size * math.cos(yaw)
        new_y = y + step_size * math.sin(yaw)
        return {"kind": "base", "base_action": {"base": [new_x, new_y, yaw]}}

    elif onering_action in ("move_backward", "move_back"):
        new_x = x - step_size * math.cos(yaw)
        new_y = y - step_size * math.sin(yaw)
        return {"kind": "base", "base_action": {"base": [new_x, new_y, yaw]}}

    elif onering_action == "rotate_left":
        new_yaw = yaw + math.radians(rotation_deg)
        return {"kind": "base", "base_action": {"base": [x, y, new_yaw]}}

    elif onering_action == "rotate_right":
        new_yaw = yaw - math.radians(rotation_deg)
        return {"kind": "base", "base_action": {"base": [x, y, new_yaw]}}

    elif onering_action in ("done", "stop"):
        return {"kind": "stop"}

    else:
        # Unknown action, default to observe
        return {"kind": "observe"}


def project_3d_to_pixel(
    pos_3d: list[float],
    robot_pose: list[float],
    camera_intrinsics: np.ndarray,
    camera_height: float = 0.88,
) -> list[float] | None:
    """
    Project 3D world position to 2D pixel coordinates.

    Args:
        pos_3d: 3D position [x, y, z] in world frame
        robot_pose: Robot pose [x, y, z, qw, qx, qy, qz]
        camera_intrinsics: 3x3 camera intrinsics matrix
        camera_height: Camera height relative to robot base

    Returns:
        [pixel_x, pixel_y] or None if behind camera
    """
    # Transform to robot frame
    robot_x, robot_y, robot_z = robot_pose[0], robot_pose[1], robot_pose[2]
    qw, qx, qy, qz = robot_pose[3], robot_pose[4], robot_pose[5], robot_pose[6]

    # Compute yaw
    yaw = math.atan2(2 * (qw * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz))

    # Object position relative to robot
    dx = pos_3d[0] - robot_x
    dy = pos_3d[1] - robot_y
    dz = pos_3d[2] - (robot_z + camera_height)

    # Rotate to camera frame (camera points in +X direction)
    cos_yaw = math.cos(-yaw)
    sin_yaw = math.sin(-yaw)
    cam_x = dx * cos_yaw - dy * sin_yaw
    cam_y = dx * sin_yaw + dy * cos_yaw
    cam_z = dz

    # Check if behind camera
    if cam_x <= 0.1:
        return None

    # Project to image
    fx = camera_intrinsics[0, 0]
    fy = camera_intrinsics[1, 1]
    cx = camera_intrinsics[0, 2]
    cy = camera_intrinsics[1, 2]

    pixel_x = fx * (cam_y / cam_x) + cx
    pixel_y = fy * (cam_z / cam_x) + cy

    return [float(pixel_x), float(pixel_y)]


def bbox_center(bbox: list[float]) -> list[float]:
    """
    Compute center of bounding box.

    Args:
        bbox: [x1, y1, x2, y2]

    Returns:
        [center_x, center_y]
    """
    return [(bbox[0] + bbox[2]) / 2.0, (bbox[1] + bbox[3]) / 2.0]


def pixel_in_image(pixel_xy: list[float], image_shape: tuple[int, int, int]) -> bool:
    """
    Check if pixel is within image bounds.

    Args:
        pixel_xy: [x, y] pixel coordinates
        image_shape: (height, width, channels)

    Returns:
        True if pixel is in bounds
    """
    height, width = image_shape[0], image_shape[1]
    x, y = pixel_xy[0], pixel_xy[1]
    return 0 <= x < width and 0 <= y < height


__all__ = [
    "convert_onering_to_benchmark",
    "project_3d_to_pixel",
    "bbox_center",
    "pixel_in_image",
]
