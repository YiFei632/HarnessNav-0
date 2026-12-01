# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Vector Robotics

"""Extract and manage interaction plans from benchmark episodes."""
from __future__ import annotations

from typing import Any


class InteractionPlan:
    """Manage interaction sequence for a benchmark episode."""

    def __init__(self, interactive_nav: dict[str, Any]):
        """
        Extract interaction plan from episode's interactive_nav field.

        Args:
            interactive_nav: Episode's interactive_nav metadata
        """
        self.requirement = interactive_nav.get("interaction_requirement", "unnecessary")
        self.target_object_types = interactive_nav.get("target_object_types", [])
        self.interactions: list[dict[str, Any]] = []
        self.completed: list[bool] = []

        if self.requirement == "required":
            self._extract_interactions(interactive_nav)

    def _extract_interactions(self, interactive_nav: dict[str, Any]) -> None:
        """Extract interaction steps from oracle plans."""
        oracle_plans = interactive_nav.get("oracle_interaction_plans", [])
        if not oracle_plans:
            return

        # Use first oracle plan
        plan = oracle_plans[0]
        steps = plan.get("interaction_steps", [])

        for step in steps:
            self.interactions.append({
                "object_type": step.get("object_type", ""),
                "interaction_type": step.get("interaction_type", "door"),
                "joint_index": step.get("joint_index", 0),
                "target_open_fraction": step.get("target_open_fraction", 0.8),
            })
            self.completed.append(False)

    @property
    def required(self) -> bool:
        """Whether interaction is required."""
        return self.requirement == "required"

    @property
    def all_done(self) -> bool:
        """Whether all interactions are completed."""
        if not self.required:
            return True
        return all(self.completed)

    def get_next(self) -> dict[str, Any] | None:
        """Get next incomplete interaction."""
        for i, done in enumerate(self.completed):
            if not done:
                return self.interactions[i]
        return None

    def mark_done(self, index: int) -> None:
        """Mark interaction as completed."""
        if 0 <= index < len(self.completed):
            self.completed[index] = True

    def current_index(self) -> int:
        """Get index of current interaction."""
        for i, done in enumerate(self.completed):
            if not done:
                return i
        return len(self.completed)


def extract_navigation_target(task_description: str) -> str:
    """
    Extract navigation target from task description.

    Examples:
        "Go to the refrigerator." → "refrigerator"
        "Navigate to the table and pick up the mug." → "table"

    Args:
        task_description: Natural language task description

    Returns:
        Target object type
    """
    import re

    text = task_description.lower().strip()

    # Pattern: "go to the <target>"
    match = re.search(r"go to (?:the |a |an )?(\w+)", text)
    if match:
        return match.group(1)

    # Pattern: "navigate to the <target>"
    match = re.search(r"navigate to (?:the |a |an )?(\w+)", text)
    if match:
        return match.group(1)

    # Pattern: "find the <target>"
    match = re.search(r"find (?:the |a |an )?(\w+)", text)
    if match:
        return match.group(1)

    # Fallback: first noun after "the"
    match = re.search(r"the (\w+)", text)
    if match:
        return match.group(1)

    return "target"


__all__ = ["InteractionPlan", "extract_navigation_target"]
