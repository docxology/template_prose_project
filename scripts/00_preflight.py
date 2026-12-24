#!/usr/bin/env python3
"""Pre-flight check for manuscript rendering prerequisites."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from infrastructure.rendering.preflight import run_manuscript_preflight  # noqa: E402
from template_prose_project.pipeline.config import load_project_config  # noqa: E402


def main() -> int:
    """CLI entry point."""
    config_path = PROJECT_ROOT / "docs" / "manuscript" / "config.yaml"
    if not config_path.is_file():
        config_path = PROJECT_ROOT / "manuscript" / "config.yaml"
    config = load_project_config(config_path)
    manuscript_dir = PROJECT_ROOT / config.manuscript_dir
    ok, message = run_manuscript_preflight(manuscript_dir)
    if ok:
        return 0
    sys.stderr.write(message)
    return 1


if __name__ == "__main__":
    sys.exit(main())
