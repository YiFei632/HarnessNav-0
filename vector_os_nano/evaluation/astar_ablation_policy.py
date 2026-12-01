"""Independent A* navigation policy used only for benchmark ablations."""
from __future__ import annotations
import math, os, time
import numpy as np
from .benchmark_policy import VectorBenchmarkPolicy

class AStarAblationPolicy(VectorBenchmarkPolicy):
    """Drop-in policy variant; the normal OneRING policy remains unchanged."""
    def __init__(self, **kwargs):
        kwargs["onering_enabled"] = False
        super().__init__(**kwargs)
        from vector_os_nano.navigation.trajectory_planners import AStarPlannerConfig, AStarTrajectoryPlanner
        from vector_os_nano.navigation.trajectory_tracking import TrajectoryTracker, TrajectoryTrackingConfig
        self._astar = AStarTrajectoryPlanner(AStarPlannerConfig(robot_radius_m=0.05))
        self._tracker = TrajectoryTracker(TrajectoryTrackingConfig())
        self._det_step = -10
        self._goal = None
        self._global_planner = None
        self._route = None
        self._route_cursor = 0

    def reset(self, episode_dict):
        super().reset(episode_dict); self._det_step = -10; self._goal = None; self._route = None
        try:
            cache_key = (str(episode_dict.get("scene_dataset")), str(episode_dict.get("data_split")), int(episode_dict.get("house_index", 0)))
            cached = self._MAP_CACHE.get(cache_key)
            if cached is not None:
                self._global_planner = cached
                self._goal = self._resolve_goal_from_scene(self._global_planner.model_path)
                return
            from molmo_spaces.molmo_spaces_constants import get_scenes
            from molmo_spaces.planner.astar_planner import AStarPlanner, AStarPlannerConfig
            dataset = str(episode_dict.get("scene_dataset", "procthor-10k"))
            dataset = dataset.removesuffix("-val") if dataset.endswith("-val") else dataset
            split = str(episode_dict.get("data_split", "val")); mapping = get_scenes(dataset, split)
            scene = mapping[split][int(episode_dict.get("house_index", 0))]["base"]
            self._global_planner = AStarPlanner(AStarPlannerConfig(agent_radius=0.05), scene)
            # Resolve a public category against scene body names; no RGB
            # detector or evaluator-private target pose is used.
            import mujoco
            model = mujoco.MjModel.from_xml_path(str(scene)); data = mujoco.MjData(model); mujoco.mj_forward(model, data)
            query = self.navigation_target.lower().replace(" ", "")
            candidates=[]
            for i in range(model.nbody):
                name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, i) or ""
                if query and query in name.lower().replace("_", ""):
                    candidates.append(np.asarray(data.xpos[i][:2], dtype=float))
            self._goal = candidates[0] if candidates else None
            self._MAP_CACHE[cache_key] = self._global_planner
        except Exception as exc:
            self._global_planner = None
            import logging; logging.getLogger(__name__).warning("A* global map setup failed: %s", exc)

    def _resolve_goal_from_scene(self, scene):
        import mujoco
        model = mujoco.MjModel.from_xml_path(str(scene)); data = mujoco.MjData(model); mujoco.mj_forward(model, data)
        query = self.navigation_target.lower().replace(" ", "")
        for i in range(model.nbody):
            name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, i) or ""
            if query and query in name.lower().replace("_", ""):
                return np.asarray(data.xpos[i][:2], dtype=float)
        return None

    def _navigate(self, observation):
        self.navigation_step_count += 1
        if self.navigation_step_count > self.config["max_navigation_steps"]:
            self.navigation_phase = "done"; return {"kind":"stop"}
        try:
            raw = observation; pose = raw["robot_base_pose"]
            if self._global_planner is None or self._goal is None: return self._rotate_to_search(raw)
            init = np.asarray([pose[0], pose[1], 0.0], dtype=float)
            if self._route is None:
                self._route = self._global_planner._compute_plan(
                    self._global_planner.get_discrete_location(init),
                    self._global_planner.get_discrete_location(self._goal),
                )
                self._route_cursor = 0
            if self._route is None or len(self._route) == 0: return self._rotate_to_search(raw)
            point = np.asarray(self._route[min(self._route_cursor + 3, len(self._route)-1)], dtype=float)
            self._route_cursor = min(self._route_cursor + 1, len(self._route)-1)
            yaw = math.atan2(point[1]-pose[1], point[0]-pose[0])
            return {"kind":"base","base_action":{"base":[float(point[0]),float(point[1]),float(yaw)]}}
        except Exception:
            return self._rotate_to_search(observation)
    _MAP_CACHE = {}
