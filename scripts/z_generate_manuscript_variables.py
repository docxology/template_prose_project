#!/usr/bin/env python3
"""Hydrate manuscript variables for the prose project.

Reads ``<project_root>/output/manuscript_report.json``, computes a
:class:`ManuscriptVariables` record, writes it to
``<project_root>/output/data/manuscript_variables.json``, and writes
token-substituted copies of every configured manuscript ``*.md`` under
``<project_root>/output/manuscript/``.

Exit codes:
    0   variables written
    2   no manuscript report present — graceful skip
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
_DEFAULT_PROJECT_ROOT = _SCRIPT_DIR.parent

sys.path.insert(0, str(_DEFAULT_PROJECT_ROOT / "src"))


def _default_config(project_root: Path) -> Path:
    """Locate the bundled manuscript config without escaping the project."""
    documented = project_root / "docs" / "manuscript" / "config.yaml"
    if documented.is_file():
        return documented
    return project_root / "manuscript" / "config.yaml"

from infrastructure.core.logging.utils import get_logger  # noqa: E402
from infrastructure.core.project_paths import resolve_source_manuscript_dir  # noqa: E402

from template_prose_project.pipeline.config import load_project_config  # noqa: E402
from infrastructure.rendering.manuscript_injection import (  # noqa: E402
    EXCLUDED_DOC_FILENAMES,
    substitute_manuscript_text,
    write_resolved_manuscript_tree,
)

from template_prose_project.manuscript.manuscript_variables import (  # noqa: E402
    compute_variables,
    load_report_payload,
    write_variables,
)

logger = get_logger(__name__)

_MARKDOWN_OUTPUT_TARGET_RE = re.compile(r"(?P<open>\]\()\.\./output/(?P<rest>[^)\s]+)")
_HTML_OUTPUT_ATTR_RE = re.compile(r"(?P<open>\b(?:src|href|data-slide-manifest)=\")\.\./output/(?P<rest>[^\"]+)")


def _rebase_output_links(text: str) -> str:
    text = _MARKDOWN_OUTPUT_TARGET_RE.sub(lambda match: f"{match.group('open')}../{match.group('rest')}", text)
    return _HTML_OUTPUT_ATTR_RE.sub(lambda match: f"{match.group('open')}../{match.group('rest')}", text)


def _resolve_manuscript_source(project_root: Path, configured: str) -> Path:
    candidate = (project_root / configured).resolve()
    try:
        candidate.relative_to(project_root)
    except ValueError as exc:
        raise ValueError(f"manuscript_dir escapes project root: {configured!r}") from exc
    if candidate.is_dir():
        return candidate
    fallback = resolve_source_manuscript_dir(project_root).resolve()
    if fallback.is_dir():
        return fallback
    raise FileNotFoundError(f"manuscript directory not found: {candidate}")


def _write_resolved_tree_from(
    project_root: Path,
    manuscript_dir: Path,
    variables: dict[str, str],
) -> Path:
    out_dir = project_root / "output" / "manuscript"
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in list(out_dir.glob("*.md")) + list(out_dir.glob("*.bib")):
        stale.unlink()
    for stale_name in ("config.yaml", "preamble.md"):
        stale = out_dir / stale_name
        if stale.exists():
            stale.unlink()

    unresolved_tokens: list[str] = []
    files_written = 0
    for md_file in sorted(manuscript_dir.glob("*.md")):
        if md_file.name in EXCLUDED_DOC_FILENAMES:
            continue
        resolved, unresolved = substitute_manuscript_text(md_file.read_text(encoding="utf-8"), variables)
        if unresolved:
            logger.warning("Unresolved {{TOKEN}} in %s: %s", md_file.name, ", ".join(unresolved))
            unresolved_tokens.extend(unresolved)
        out_dir.joinpath(md_file.name).write_text(_rebase_output_links(resolved), encoding="utf-8")
        files_written += 1

    for aux in ("config.yaml", "preamble.md"):
        source = manuscript_dir / aux
        if source.is_file():
            shutil.copy2(source, out_dir / aux)
    for bib in sorted(manuscript_dir.glob("*.bib")):
        shutil.copy2(bib, out_dir / bib.name)

    try:
        from infrastructure.transmission.transmission_bookends import write_transmission_bookends

        repo_root = project_root.parent.parent if project_root.parent.name == "projects" else project_root.parent
        write_transmission_bookends(project_root, project_root.name, repo_root=repo_root)
    except Exception as exc:  # noqa: BLE001 — bookends must not block hydration
        logger.warning("Transmission bookend generation skipped: %s", exc)

    logger.info(
        "Resolved %d manuscript file(s) to %s%s",
        files_written,
        out_dir,
        f"; {len(unresolved_tokens)} unresolved token(s)" if unresolved_tokens else "",
    )
    return out_dir


def _write_manuscript_tree(project_root: Path, manuscript_dir: Path, variables: dict[str, str]) -> Path:
    if manuscript_dir == resolve_source_manuscript_dir(project_root).resolve():
        return write_resolved_manuscript_tree(project_root, variables)
    return _write_resolved_tree_from(project_root, manuscript_dir, variables)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project-root",
        type=Path,
        default=_DEFAULT_PROJECT_ROOT,
        help="Project root directory (default: the bundled template_prose_project).",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Override path to config.yaml (default: <project_root>/docs/manuscript/config.yaml).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = _parse_args(argv)
    project_root: Path = args.project_root.resolve()
    config_path: Path = (args.config or _default_config(project_root)).resolve()

    report_path = project_root / "output" / "manuscript_report.json"
    if not report_path.exists():
        logger.warning("No %s; skipping.", report_path)
        return 2

    config = load_project_config(config_path)
    manuscript_dir = _resolve_manuscript_source(project_root, config.manuscript_dir)
    payload = load_report_payload(report_path)
    variables = compute_variables(
        config_title=config.title,
        manuscript_report=payload,
    )

    out_path = project_root / "output" / "data" / "manuscript_variables.json"
    write_variables(variables, out_path)
    plain = {k.upper(): str(v) for k, v in variables.as_dict().items()}
    resolved_dir = _write_manuscript_tree(project_root, manuscript_dir, plain)
    logger.info(
        "Wrote %d manuscript variables → %s; resolved manuscript → %s",
        len(variables.as_dict()),
        out_path,
        resolved_dir,
    )
    print(str(out_path))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
