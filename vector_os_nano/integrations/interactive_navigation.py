"""Safe coordinator helpers for navigation with simulator interactions.

The coordinator is deliberately policy-neutral: a blockage detector decides
which catalog item is blocking, while this class performs and verifies the
requested joint operation. No interaction is attempted when no detector or
candidate is supplied.
"""
from __future__ import annotations

from typing import Any


class InteractiveNavigationCoordinator:
    def __init__(self, interaction_service: Any, *, detector: Any = None) -> None:
        self.interaction_service = interaction_service
        self.detector = detector
        self.catalog: list[dict[str, Any]] = []

    def scan(self) -> list[dict[str, Any]]:
        result = self.interaction_service.execute(
            "scan interactions",
            context={"structured_action": "scan_interactions"},
            mode="structured",
        )
        self.catalog = [dict(x) for x in result.get("objects", []) if isinstance(x, dict)]
        return list(self.catalog)

    def recover(self, event: dict[str, Any]) -> dict[str, Any]:
        """Handle one navigator blockage event, if the detector selects a joint.

        Detector contract: ``detect(event, catalog)`` returns either ``None``
        or ``{"object_name": ..., "joint_index": ..., "open_fraction": ...}``.
        A door may omit ``joint_index`` and use the specialized door action.
        """
        if self.detector is None:
            return {"handled": False, "reason": "no_blockage_detector"}
        self.scan()
        choice = self.detector.detect(event, self.catalog)
        if not isinstance(choice, dict):
            return {"handled": False, "reason": "no_interaction_candidate"}
        name = str(choice.get("object_name") or choice.get("name") or "")
        fraction = float(choice.get("open_fraction", 1.0))
        if not name:
            return {"handled": False, "reason": "candidate_missing_object_name"}
        if choice.get("joint_index") is None and str(choice.get("kind", "")) == "door":
            result = self.interaction_service.execute(
                "open door", context={"structured_action": "open_door", "object_name": name, "open_fraction": fraction}, mode="structured")
        else:
            if choice.get("joint_index") is None:
                return {"handled": False, "reason": "candidate_missing_joint_index"}
            result = self.interaction_service.execute(
                "set joint open fraction",
                context={"structured_action": "set_joint_open_fraction", "object_name": name,
                         "joint_index": int(choice["joint_index"]), "open_fraction": fraction}, mode="structured")
        if not bool(result.get("success")):
            return {"handled": False, "reason": "interaction_failed", "result": result}
        self.scan()
        return {"handled": True, "object_name": name, "open_fraction": fraction, "result": result}

