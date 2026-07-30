from pathlib import Path

import yaml

from claude_map.models import Manifest


def load_manifest(path: Path) -> Manifest:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("manifest root must be a mapping")
    return Manifest.model_validate(payload)
