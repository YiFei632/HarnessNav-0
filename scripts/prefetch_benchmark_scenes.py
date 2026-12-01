#!/usr/bin/env python3
"""Prefetch the scene archives needed by an InteractiveNav evaluation run."""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path


DOMAINS = ("channel", "container", "mixed")


def load_episodes(path: Path) -> list[dict]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as handle:
        payload = json.load(handle)
    return payload if isinstance(payload, list) else list(payload["episodes"])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--benchmark-root", type=Path, required=True)
    parser.add_argument("--episodes-per-domain", type=int)
    args = parser.parse_args()

    from molmo_spaces.molmo_spaces_constants import get_scenes
    from molmo_spaces.utils.lazy_loading_utils import install_scene_from_path

    selected: dict[tuple[str, str, int], dict] = {}
    for domain in DOMAINS:
        episodes = load_episodes(args.benchmark_root / f"{domain}.json.gz")
        if args.episodes_per_domain is not None:
            episodes = episodes[: args.episodes_per_domain]
        for episode in episodes:
            key = (
                str(episode["scene_dataset"]),
                str(episode["data_split"]),
                int(episode["house_index"]),
            )
            selected[key] = episode

    total = len(selected)
    for index, ((dataset, split, house), _episode) in enumerate(selected.items(), 1):
        mapping = get_scenes(dataset, split)
        scene = mapping[split][house]["base"]
        scene_path = Path(scene)
        print(f"[scene-prefetch] {index}/{total} {dataset}/{split}/{house}", flush=True)
        if not scene_path.exists():
            install_scene_from_path(scene_path)
        if not scene_path.exists():
            raise FileNotFoundError(f"scene installation did not create {scene_path}")
    print(f"[scene-prefetch] ready: {total} unique scene(s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
