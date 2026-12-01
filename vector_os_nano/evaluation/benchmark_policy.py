# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Vector Robotics

"""Vector OS Nano Benchmark Policy Adapter.

This module adapts Vector OS Nano Agent to the InteractiveNav V3 benchmark
policy interface. It converts sensor observations to Vector's internal format,
executes skills, and converts skill results to benchmark actions.
"""
from __future__ import annotations

import logging
import os
from typing import Any

import numpy as np

from vector_os_nano.evaluation.action_converter import (
    bbox_center,
    convert_onering_to_benchmark,
    pixel_in_image,
    project_3d_to_pixel,
)
from vector_os_nano.evaluation.interaction_planner import (
    InteractionPlan,
    extract_navigation_target,
)

logger = logging.getLogger(__name__)


class VectorBenchmarkPolicy:
    """
    Adapt Vector OS Nano Agent to Benchmark Policy interface.

    This policy:
    1. Receives sensor observations (RGB-D + pose) from benchmark
    2. Uses Vector skills (OneRING navigation, GroundingDINO detection)
    3. Returns standardized actions (base movement, interaction)
    """

    def __init__(self, **kwargs):
        """
        Initialize Vector Benchmark Policy.

        Args:
            onering_endpoint: OneRING server URL (default: http://127.0.0.1:7801)
            molmospaces_host: MolmoSpaces bridge host (default: 127.0.0.1)
            molmospaces_port: MolmoSpaces bridge port (default: 8765)
            enable_llm: Whether to use LLM planning (default: False)
            skill_mode: Skill execution mode - "direct", "vgg", "hybrid" (default: direct)
            max_navigation_steps: Max steps for navigation phase (default: 400)
            detection_method: Object detection method - "grounding_dino", "state", "center"
        """
        self.config = self._build_config(kwargs)
        self.skill_registry = None
        self.skill_context = None
        self.bridge = None
        self.onering_client = None

        # Episode state
        self.current_episode = None
        self.task_description = ""
        self.navigation_target = ""
        self.interaction_plan: InteractionPlan | None = None

        # Execution state
        self.navigation_phase = "navigating"  # navigating | interacting | done
        self.step_count = 0
        self.navigation_step_count = 0
        self.action_history: list[dict[str, Any]] = []
        self.last_observation = None
        self.unverified_stop_count = 0

        # Initialize components
        self._initialize_components()

    def _build_config(self, kwargs: dict[str, Any]) -> dict[str, Any]:
        """Build configuration from kwargs and environment."""
        config = {
            "onering_endpoint": kwargs.get(
                "onering_endpoint", os.environ.get("ONERING_URL", "http://127.0.0.1:7801")
            ),
            "onering_timeout": float(kwargs.get("onering_timeout", os.environ.get("ONERING_TIMEOUT", "60"))),
            "onering_enabled": kwargs.get("onering_enabled", True),
            "max_unverified_stops": int(kwargs.get("max_unverified_stops", 3)),
            "molmospaces_host": kwargs.get(
                "molmospaces_host", os.environ.get("MOLMOSPACES_RBY1_HOST", "127.0.0.1")
            ),
            "molmospaces_port": int(
                kwargs.get("molmospaces_port", os.environ.get("MOLMOSPACES_RBY1_PORT", "8766"))
            ),
            "molmospaces_timeout": float(kwargs.get("molmospaces_timeout", "300")),
            "enable_llm": kwargs.get("enable_llm", False),
            "skill_mode": kwargs.get("skill_mode", "direct"),
            "max_navigation_steps": int(kwargs.get("max_navigation_steps", 400)),
            "detection_method": kwargs.get("detection_method", "grounding_dino"),
            "step_size": float(kwargs.get("step_size", 0.25)),
            "rotation_deg": float(kwargs.get("rotation_deg", 30.0)),
        }
        return config

    @staticmethod
    def _coerce_observation(value: Any) -> dict[str, Any]:
        raw = getattr(value, "observation", value)
        if not isinstance(raw, dict):
            raise TypeError("benchmark observation must be a mapping")
        rgb = raw.get("rgb")
        if rgb is None:
            rgb = raw.get("head_camera")
        if rgb is None:
            raise KeyError("head_camera RGB observation is missing")
        params = raw.get("camera_intrinsics")
        if params is None:
            params = raw.get("sensor_param_head_camera")
        if isinstance(params, dict):
            params = params.get("intrinsics", params.get("camera_intrinsics"))
        if isinstance(params, dict):
            width, height = np.asarray(rgb).shape[1], np.asarray(rgb).shape[0]
            params = np.array([[float(params.get("fx", width)), 0.0, float(params.get("cx", width / 2))],
                               [0.0, float(params.get("fy", height)), float(params.get("cy", height / 2))],
                               [0.0, 0.0, 1.0]])
        return {"rgb": np.asarray(rgb), "depth": raw.get("depth", raw.get("head_camera_depth")),
                "robot_base_pose": list(raw.get("robot_base_pose", [0, 0, 0, 1, 0, 0, 0])),
                "camera_intrinsics": np.asarray(params if params is not None else np.eye(3))}

    @staticmethod
    def _infer_public_interaction(instruction: str) -> dict[str, Any]:
        import re
        match = re.search(r"\b(open|unlock|close|shut)\b(?:\s+(?:the|a|an)\s+)?([\w -]+)", instruction.lower())
        if not match:
            return {}
        return {"interaction_requirement": "required", "oracle_interaction_plans": [{"interaction_steps": [{"object_type": match.group(2).strip(" .!?"), "interaction_type": match.group(1)}]}]}

    def _initialize_components(self) -> None:
        """Initialize Vector components (skills, bridge, OneRING)."""
        try:
            # Import here to avoid loading heavy dependencies at import time
            from vector_os_nano.core.skill import SkillContext
            from vector_os_nano.integrations.molmospaces import MolmoSpacesRBY1Bridge
            from vector_os_nano.integrations.molmospaces.protocol import MolmoSpacesRBY1Endpoint
            from vector_os_nano.integrations.navigation_models import OneRINGClient

            # Initialize skill registry
            self.skill_registry = self._build_skill_registry()

            # Initialize MolmoSpaces bridge
            self.bridge = MolmoSpacesRBY1Bridge(
                endpoint=MolmoSpacesRBY1Endpoint(
                    host=self.config["molmospaces_host"],
                    port=self.config["molmospaces_port"],
                    timeout_s=self.config["molmospaces_timeout"],
                )
            )

            # Initialize OneRING client
            if self.config["onering_enabled"]:
                self.onering_client = OneRINGClient(
                    endpoint=self.config["onering_endpoint"],
                    timeout_s=self.config["onering_timeout"],
                )

            logger.info("Vector Benchmark Policy initialized successfully")

        except Exception as exc:
            logger.error(f"Failed to initialize Vector components: {exc}")
            raise

    def _build_skill_registry(self) -> dict[str, Any]:
        """Build skill registry with required skills."""
        from vector_os_nano.skills.molmospaces_rby1 import (
            RBY1DetectObjectSkill,
            RBY1ObserveSkill,
            RBY1OpenDoorSkill,
            RBY1SetJointOpenFractionSkill,
            RBY1StopSkill,
            RBY1SyncSceneSkill,
        )
        from vector_os_nano.skills.navigation_vln import (
            GroundingDINODetectSkill,
            OneRINGNavigationSkill,
        )

        registry = {
            "onering_navigation": OneRINGNavigationSkill(),
            "grounding_dino_detect": GroundingDINODetectSkill(),
            "rby1_observe": RBY1ObserveSkill(),
            "rby1_sync_scene": RBY1SyncSceneSkill(),
            "rby1_detect_object": RBY1DetectObjectSkill(),
            "rby1_open_door": RBY1OpenDoorSkill(),
            "rby1_set_joint_open_fraction": RBY1SetJointOpenFractionSkill(),
            "rby1_stop": RBY1StopSkill(),
        }
        return registry

    def reset(self, episode_dict: dict[str, Any]) -> None:
        """
        Reset policy for a new episode.

        Args:
            episode_dict: Benchmark episode dictionary containing:
                - task_description: Natural language task
                - interactive_nav: Interaction metadata
                - scene_name: Scene identifier
        """
        logger.info(f"Resetting for episode: {episode_dict.get('case_id', 'unknown')}")

        # Save episode metadata
        self.current_episode = episode_dict
        self.task_description = str(
            episode_dict.get("task_description")
            or episode_dict.get("instruction")
            or ""
        )

        # Extract navigation target
        self.navigation_target = extract_navigation_target(self.task_description)
        logger.info(f"Navigation target: {self.navigation_target}")

        # Extract interaction plan
        interactive_nav = episode_dict.get("interactive_nav", {})
        if not interactive_nav:
            interactive_nav = self._infer_public_interaction(self.task_description)
        self.interaction_plan = InteractionPlan(interactive_nav)
        logger.info(
            f"Interaction requirement: {self.interaction_plan.requirement}, "
            f"steps: {len(self.interaction_plan.interactions)}"
        )

        # Reset execution state
        self.navigation_phase = "navigating"
        self.step_count = 0
        self.navigation_step_count = 0
        self.action_history.clear()
        self.last_observation = None
        self.unverified_stop_count = 0

        # Reset OneRING state
        if self.onering_client is not None:
            try:
                self.onering_client.reset(self.task_description)
            except Exception as exc:
                logger.warning(f"Failed to reset OneRING: {exc}")

    def act(self, observation: Any) -> dict[str, Any]:
        """
        Decide next action based on observation.

        Args:
            observation: PolicyObservation from benchmark with:
                - rgb: RGB image (H, W, 3)
                - depth: Depth image (H, W)
                - robot_base_pose: [x, y, z, qw, qx, qy, qz]
                - camera_intrinsics: 3x3 matrix
                - qpos: Joint positions

        Returns:
            Benchmark action dict:
                {"action": "base", "target": [x, y, yaw]} or
                {"action": "interact", "pixel_xy": [x, y], "interaction_type": "open"} or
                {"action": "stop"}
        """
        self.step_count += 1
        observation = self._coerce_observation(observation)
        self.last_observation = observation

        logger.debug(f"Step {self.step_count}, phase: {self.navigation_phase}")

        try:
            # Phase-based decision making
            if self.navigation_phase == "navigating":
                action = self._navigate(observation)
            elif self.navigation_phase == "interacting":
                action = self._interact(observation)
            else:  # done
                action = {"kind": "stop"}

            # Record action
            self.action_history.append(action)
            logger.debug(f"Action: {action.get('kind', action.get('action', 'unknown'))}")

            return action

        except Exception as exc:
            logger.error(f"Action decision failed: {exc}", exc_info=True)
            return {"kind": "stop"}

    def _navigate(self, observation: Any) -> dict[str, Any]:
        """Navigate with the selected backend."""
        self.navigation_step_count += 1

        # Check navigation timeout
        if self.navigation_step_count > self.config["max_navigation_steps"]:
            logger.warning("Navigation timeout, stopping")
            self.navigation_phase = "done"
            return {"kind": "stop"}

        # Use OneRING for navigation
        if self.onering_client is not None:
            try:
                # Send RGB to OneRING
                rgb = observation["rgb"]
                instruction = f"Go to the {self.navigation_target}."

                result = self.onering_client.step(
                    navigation_rgb=rgb,
                    manipulation_rgb=None,
                    instruction=instruction,
                )

                onering_action = result.get("action", "stop")
                logger.debug(f"OneRING action: {onering_action}")

                # Check if navigation is done
                if onering_action in ("done", "stop"):
                    logger.info("OneRING reports navigation done")
                    self.unverified_stop_count += 1
                    if self.unverified_stop_count <= self.config["max_unverified_stops"]:
                        try:
                            self.onering_client.reset(instruction)
                        except Exception:
                            pass
                        return self._rotate_to_search(observation)
                    # Transition to interaction phase if needed
                    if self.interaction_plan and self.interaction_plan.required:
                        self.navigation_phase = "interacting"
                        return {"kind": "observe"}
                    else:
                        self.navigation_phase = "done"
                        return {"kind": "stop"}

                # Convert OneRING action to benchmark format
                self.unverified_stop_count = 0
                action = convert_onering_to_benchmark(
                    onering_action,
                    observation["robot_base_pose"],
                    step_size=self.config["step_size"],
                    rotation_deg=self.config["rotation_deg"],
                )
                return action

            except Exception as exc:
                logger.error(f"OneRING navigation failed: {exc}")
                self.navigation_phase = "done"
                return {"kind": "stop"}

        else:
            # No OneRING, stop immediately
            logger.warning("OneRING not available")
            self.navigation_phase = "done"
            return {"kind": "stop"}

    def _interact(self, observation: Any) -> dict[str, Any]:
        """Execute interaction action."""
        if self.interaction_plan is None or self.interaction_plan.all_done:
            # All interactions complete
            self.navigation_phase = "done"
            return {"kind": "stop"}

        # Get next interaction
        interaction = self.interaction_plan.get_next()
        if interaction is None:
            self.navigation_phase = "done"
            return {"kind": "stop"}

        object_type = interaction["object_type"]
        logger.info(f"Interacting with: {object_type}")

        # Detect object in current view
        pixel_xy = self._detect_object_pixel(object_type, observation)

        if pixel_xy is None:
            # Object not visible, rotate to find it
            logger.debug(f"Object {object_type} not visible, rotating")
            return self._rotate_to_search(observation)

        # Mark interaction as done
        current_idx = self.interaction_plan.current_index()
        self.interaction_plan.mark_done(current_idx)

        # Return interaction action
        return {
            "kind": "interact",
            "pixel_xy": pixel_xy,
            "operation": "open",
        }

    def _detect_object_pixel(
        self, object_type: str, observation: Any
    ) -> list[float] | None:
        """
        Detect object in current view and return pixel coordinates.

        Args:
            object_type: Object category to detect (e.g., "Fridge")
            observation: Current observation

        Returns:
            [pixel_x, pixel_y] or None if not detected
        """
        method = self.config["detection_method"]

        # Method 1: GroundingDINO detection
        if method == "grounding_dino":
            try:
                from vector_os_nano.perception.grounding_dino_native import (
                    NativeGroundingDinoDetector,
                )

                detector = NativeGroundingDinoDetector()
                detections = detector.detect(observation["rgb"], object_type.lower())

                if detections:
                    # Use highest confidence detection
                    best = max(detections, key=lambda d: d.confidence)
                    pixel_xy = bbox_center(best.bbox)
                    logger.debug(
                        f"GroundingDINO detected {object_type} at {pixel_xy}"
                    )
                    return pixel_xy

            except Exception as exc:
                logger.warning(f"GroundingDINO detection failed: {exc}")

        # Method 2: Query MolmoSpaces state
        if method in ("state", "grounding_dino"):
            try:
                state = self.bridge.observe()
                objects = state.get("objects", [])

                for obj in objects:
                    if self._object_type_matches(obj, object_type):
                        pos_3d = obj.get("position")
                        if pos_3d:
                            pixel_xy = project_3d_to_pixel(
                                pos_3d,
                                observation["robot_base_pose"],
                                observation["camera_intrinsics"],
                            )
                            if pixel_xy and pixel_in_image(
                                pixel_xy, observation["rgb"].shape
                            ):
                                logger.debug(
                                    f"State projection: {object_type} at {pixel_xy}"
                                )
                                return pixel_xy

            except Exception as exc:
                logger.warning(f"State-based detection failed: {exc}")

        # Method 3: Image center fallback
        if method == "center":
            height, width = observation["rgb"].shape[:2]
            return [width / 2.0, height / 2.0]

        return None

    def _object_type_matches(self, obj: dict[str, Any], query: str) -> bool:
        """Check if object matches query type."""
        query_lower = query.lower().strip()
        fields = [
            obj.get("name", ""),
            obj.get("object_type", ""),
            obj.get("category", ""),
            obj.get("label", ""),
        ]

        for field in fields:
            field_lower = str(field).lower().strip()
            if query_lower in field_lower or field_lower in query_lower:
                return True

        return False

    def _rotate_to_search(self, observation: Any) -> dict[str, Any]:
        """Rotate to search for object."""
        x, y, z = observation["robot_base_pose"][:3]
        qw, qx, qy, qz = observation["robot_base_pose"][3:7]
        import math

        yaw = math.atan2(2 * (qw * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz))
        new_yaw = yaw + math.radians(self.config["rotation_deg"])

        return {"kind": "base", "base_action": {"base": [x, y, new_yaw]}}

    def close(self) -> None:
        """Clean up resources."""
        if self.bridge is not None:
            try:
                self.bridge.close()
            except:
                pass


__all__ = ["VectorBenchmarkPolicy"]
