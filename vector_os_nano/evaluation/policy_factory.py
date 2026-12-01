# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Vector Robotics

"""Policy factory for InteractiveNav V3 benchmark."""
from __future__ import annotations

from typing import Any

from vector_os_nano.evaluation.benchmark_policy import VectorBenchmarkPolicy


def build_policy(
    public_episode=None,
    episode=None,
    kwargs=None,
    **other_kwargs
) -> VectorBenchmarkPolicy:
    """
    Build Vector Benchmark Policy.

    This is the entry point called by the InteractiveNav V3 benchmark evaluator.

    Args:
        public_episode: PublicEpisode object (not used, all info from observations)
        episode: Full episode dict (not used, avoiding GT leakage)
        kwargs: Configuration dict from --policy-kwargs-json
        **other_kwargs: Additional kwargs

    Returns:
        VectorBenchmarkPolicy instance
    """
    # Merge all config sources
    config: dict[str, Any] = {}

    if kwargs:
        config.update(kwargs)

    config.update(other_kwargs)

    # Create and return policy
    if str(config.get("navigation_backend", "onering")).lower() == "astar":
        from vector_os_nano.evaluation.astar_ablation_policy import AStarAblationPolicy
        policy = AStarAblationPolicy(**config)
    else:
        policy = VectorBenchmarkPolicy(**config)

    return policy


__all__ = ["build_policy"]
