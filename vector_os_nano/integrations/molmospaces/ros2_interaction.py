"""ROS2 request/response client for interactive-nav simulator actions."""
from __future__ import annotations

import json
import threading
import time
import uuid
from typing import Any


class ROS2MolmoSpacesInteractionClient:
    """Bridge-compatible client using String JSON topics.

    The object intentionally implements the subset used by interaction skills
    (connect/execute/observe/stop), so it can replace the TCP bridge object.
    """
    def __init__(self, *, request_topic: str = "/rby1/interaction/request",
                 result_topic: str = "/rby1/interaction/result", timeout_s: float = 30.0) -> None:
        import rclpy
        from rclpy.executors import MultiThreadedExecutor
        from std_msgs.msg import String
        if not rclpy.ok(): rclpy.init(args=None)
        self._rclpy, self._timeout = rclpy, float(timeout_s)
        self._node = rclpy.create_node("vector_rby1_interaction_client")
        self._executor = MultiThreadedExecutor(num_threads=2); self._executor.add_node(self._node)
        self._pub = self._node.create_publisher(String, request_topic, 10)
        self._sub = self._node.create_subscription(String, result_topic, self._on_result, 10)
        self._pending: dict[str, tuple[threading.Event, dict[str, Any]]] = {}
        self._lock = threading.Lock(); self._String = String
        self._thread = threading.Thread(target=self._executor.spin, daemon=True); self._thread.start()

    def _on_result(self, msg: Any) -> None:
        try: payload = json.loads(str(msg.data))
        except Exception: return
        request_id = payload.get("request_id")
        with self._lock:
            item = self._pending.get(request_id)
        if item is not None:
            item[1].update(payload); item[0].set()

    def connect(self) -> dict[str, Any]:
        return {"connected": True, "transport": "ros2", "capabilities": ["interactive_articulations"]}

    def execute(self, instruction: str, *, context: dict[str, Any] | None = None,
                mode: str = "structured", timeout_s: float | None = None) -> dict[str, Any]:
        request_id = uuid.uuid4().hex; event = threading.Event(); result: dict[str, Any] = {}
        with self._lock: self._pending[request_id] = (event, result)
        msg = self._String(); msg.data = json.dumps({"request_id": request_id, "instruction": str(instruction), "action": (context or {}).get("structured_action", ""), "context": dict(context or {}), "mode": mode})
        self._pub.publish(msg)
        if not event.wait(float(timeout_s or self._timeout)):
            with self._lock: self._pending.pop(request_id, None)
            raise TimeoutError("ROS2 interaction request timed out")
        with self._lock: self._pending.pop(request_id, None)
        if result.get("error") and not result.get("success", False): raise RuntimeError(str(result["error"]))
        return dict(result)

    def observe(self) -> dict[str, Any]:
        return self.execute("observe", context={"structured_action": "scan_interactions"})

    def stop(self) -> dict[str, Any]:
        return self.execute("stop", context={"structured_action": "stop"})

    def close(self) -> None:
        self._executor.shutdown(); self._node.destroy_node()

