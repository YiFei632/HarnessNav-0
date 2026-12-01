#!/usr/bin/env python3
"""Keyboard teleop for the RBY1 MolmoSpaces ROS2 bridge.

Publishes geometry_msgs/Twist on ``/rby1/cmd_vel``.  The bridge already
subscribes to this topic, so this script does not access MuJoCo directly.

Controls (press and release; motion stops automatically):
  w/s : forward/backward       a/d : strafe left/right
  q/e : rotate left/right      space : stop
  +/- : increase/decrease speed x     : quit
"""
from __future__ import annotations

import contextlib
import os
import select
import sys
import termios
import tty
import time

import rclpy
from geometry_msgs.msg import Twist


def _key() -> str | None:
    ready, _, _ = select.select([sys.stdin], [], [], 0.05)
    if not ready:
        return None
    return sys.stdin.read(1).lower()


@contextlib.contextmanager
def _raw_terminal():
    if not sys.stdin.isatty():
        raise RuntimeError("keyboard teleop requires an interactive terminal")
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        yield
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def main() -> int:
    rclpy.init()
    node = rclpy.create_node("rby1_keyboard_teleop")
    pub = node.create_publisher(Twist, "/rby1/cmd_vel", 10)
    speed = 0.25
    yaw_speed = 0.6
    print("RBY1 keyboard control: w/s forward, a/d strafe, q/e rotate")
    print("space stop, +/- speed, x quit")

    def publish(vx: float = 0.0, vy: float = 0.0, wz: float = 0.0) -> None:
        msg = Twist()
        msg.linear.x = vx
        msg.linear.y = vy
        msg.angular.z = wz
        pub.publish(msg)

    try:
        with _raw_terminal():
            while rclpy.ok():
                key = _key()
                if key == "x":
                    break
                if key == "+" or key == "=":
                    speed = min(speed + 0.05, 1.0)
                    print(f"speed={speed:.2f} m/s")
                elif key == "-":
                    speed = max(speed - 0.05, 0.05)
                    print(f"speed={speed:.2f} m/s")
                elif key == "w":
                    publish(vx=speed)
                elif key == "s":
                    publish(vx=-speed)
                elif key == "a":
                    publish(vy=speed)
                elif key == "d":
                    publish(vy=-speed)
                elif key == "q":
                    publish(wz=yaw_speed)
                elif key == "e":
                    publish(wz=-yaw_speed)
                elif key in {" ", "\x1b"}:
                    publish()
                # Keep ROS callbacks/timers alive while waiting for keys.
                rclpy.spin_once(node, timeout_sec=0.0)
                time.sleep(0.01)
    finally:
        publish()
        node.destroy_node()
        rclpy.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
