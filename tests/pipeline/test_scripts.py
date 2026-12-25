"""Tests for the orchestrator scripts (subprocess; no mocks)."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _setup_isolated(tmp_path: Path) -> Path:
    iso = tmp_path / "iso"
    iso.mkdir()
    shutil.copytree(PROJECT_ROOT / "docs" / "manuscript", iso / "docs" / "manuscript")
    return iso


def _setup_custom_isolated(tmp_path: Path) -> Path:
    iso = tmp_path / "iso-custom"
    custom = iso / "custom"
    custom.mkdir(parents=True)
    (custom / "01_custom.md").write_text(
        "# Custom section\n\n"
        "One citation [@example]. Files: {{FILES_ANALYSED}}. "
        "See [the figure](../output/figures/section_word_counts.png).\n",
        encoding="utf-8",
    )
    (custom / "references.bib").write_text(
        "@article{example,\n  title = {Example},\n  author = {Doe, Jane},\n  year = {2024}\n}\n",
        encoding="utf-8",
    )
    (custom / "config.yaml").write_text(
        'paper:\n  title: "Custom Layout"\n'
        'manuscript_dir: "custom"\n'
        "bibliography:\n"
        '  references_path: "custom/references.bib"\n'
        "  fail_on_missing: true\n",
        encoding="utf-8",
    )
    return iso


def test_run_prose_pipeline_offline(tmp_path: Path):
    iso = _setup_isolated(tmp_path)
    result = subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "scripts" / "run_prose_pipeline.py"),
            "--config",
            str(iso / "docs" / "manuscript" / "config.yaml"),
            "--project-root",
            str(iso),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert (iso / "output" / "manuscript_report.json").exists()
    assert (iso / "output" / "review_report.md").exists()
    summary = json.loads((iso / "output" / "run_summary.json").read_text())
    assert summary["total_words"] > 0
    assert str(iso) not in json.dumps(summary)
    assert summary["evidence_summary_path"] == "evidence_summary.json"
    relocated = tmp_path / "relocated-output"
    (iso / "output").rename(relocated)
    evidence = json.loads((relocated / summary["evidence_summary_path"]).read_text())
    assert evidence["checks"] == summary["checks"]
    assert evidence["diagnostic_only"] is True


def test_run_prose_pipeline_strict_mode(tmp_path: Path):
    """Strict mode exits non-zero when checks fail."""
    iso = _setup_isolated(tmp_path)
    # Make the grade-level band impossibly tight.
    cfg = iso / "docs" / "manuscript" / "config.yaml"
    cfg.write_text(
        cfg.read_text(encoding="utf-8").replace("target_grade_level_max: 18.0", "target_grade_level_max: 1.0"),
        encoding="utf-8",
    )
    result = subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "scripts" / "run_prose_pipeline.py"),
            "--config",
            str(cfg),
            "--project-root",
            str(iso),
            "--strict",
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1


def test_y_figures_skips_without_input(tmp_path: Path):
    """y_generate_prose_figures.py exits 2 when manuscript_report.json missing.

    Uses --project-root to point at the isolated tmp tree so the test never
    depends on (or pollutes) the bundled project's output/ directory.
    """
    iso = tmp_path / "iso"
    iso.mkdir()
    # No manuscript_report.json in iso/output/ — the script should exit 2.
    result = subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "scripts" / "y_generate_prose_figures.py"),
            "--project-root",
            str(iso),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2


def test_z_generate_manuscript_variables(tmp_path: Path):
    """z_generate_manuscript_variables.py runs end-to-end on an isolated manuscript tree.

    Mirrors test_run_prose_pipeline_offline but exercises the final-stage
    z_ script: takes a real manuscript_report.json produced by Phase 1,
    derives substitution variables, and writes both
    output/data/manuscript_variables.json and output/manuscript/*.md
    (token-substituted).
    """
    iso = _setup_isolated(tmp_path)
    # Phase 1 — produce manuscript_report.json so the z_ script has its input.
    p1 = subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "scripts" / "run_prose_pipeline.py"),
            "--config",
            str(iso / "docs" / "manuscript" / "config.yaml"),
            "--project-root",
            str(iso),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    assert p1.returncode == 0, p1.stderr
    assert (iso / "output" / "manuscript_report.json").exists()

    # Phase 2.z — variable hydration.
    p2 = subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "scripts" / "z_generate_manuscript_variables.py"),
            "--project-root",
            str(iso),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    assert p2.returncode == 0, p2.stderr
    variables_path = iso / "output" / "data" / "manuscript_variables.json"
    assert variables_path.exists()
    payload = json.loads(variables_path.read_text(encoding="utf-8"))
    # The bundled manuscript always produces a non-empty word count.
    assert payload["total_words"] > 0
    # Token-substituted manuscript tree must exist; no literal {{TOKEN}} left.
    substituted_dir = iso / "output" / "manuscript"
    assert substituted_dir.is_dir()
    for md in substituted_dir.glob("*.md"):
        assert "{{" not in md.read_text(encoding="utf-8"), f"unresolved tokens in {md}"


def test_z_generate_manuscript_variables_custom_manuscript_dir(tmp_path: Path):
    """The configured manuscript_dir is honoured by hydration, not only analysis."""
    iso = _setup_custom_isolated(tmp_path)
    config = iso / "custom" / "config.yaml"
    p1 = subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "scripts" / "run_prose_pipeline.py"),
            "--config",
            str(config),
            "--project-root",
            str(iso),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    assert p1.returncode == 0, p1.stderr
    assert (iso / "output" / "manuscript_report.json").exists()

    p2 = subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "scripts" / "z_generate_manuscript_variables.py"),
            "--project-root",
            str(iso),
            "--config",
            str(config),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    assert p2.returncode == 0, p2.stderr
    resolved = iso / "output" / "manuscript" / "01_custom.md"
    assert resolved.is_file()
    text = resolved.read_text(encoding="utf-8")
    assert "{{" not in text
    assert "Files: 1." in text
    assert "../figures/section_word_counts.png" in text
    assert (iso / "output" / "manuscript" / "references.bib").is_file()
    assert (iso / "output" / "manuscript" / "config.yaml").is_file()


def test_tracked_outputs_match_fresh_pipeline_run(tmp_path: Path):
    """Tracked report and hydrated manuscript outputs must match a fresh run."""
    iso = _setup_isolated(tmp_path)
    for script, extra in (
        ("run_prose_pipeline.py", ("--config", str(iso / "docs" / "manuscript" / "config.yaml"), "--project-root", str(iso))),
        ("z_generate_manuscript_variables.py", ("--project-root", str(iso))),
    ):
        result = subprocess.run(
            [sys.executable, str(PROJECT_ROOT / "scripts" / script), *extra],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr

    tracked_summary = json.loads((PROJECT_ROOT / "output" / "run_summary.json").read_text(encoding="utf-8"))
    fresh_summary = json.loads((iso / "output" / "run_summary.json").read_text(encoding="utf-8"))
    assert fresh_summary == tracked_summary

    tracked_variables = json.loads(
        (PROJECT_ROOT / "output" / "data" / "manuscript_variables.json").read_text(encoding="utf-8")
    )
    fresh_variables = json.loads(
        (iso / "output" / "data" / "manuscript_variables.json").read_text(encoding="utf-8")
    )
    assert fresh_variables == tracked_variables

    for fresh in sorted((iso / "output" / "manuscript").glob("*.md")):
        if fresh.name in {"00_00_transmission_begin.md", "99_zz_transmission_end.md"}:
            continue
        tracked = PROJECT_ROOT / "output" / "manuscript" / fresh.name
        assert tracked.is_file(), f"missing tracked output {fresh.name}"
        assert tracked.read_text(encoding="utf-8") == fresh.read_text(encoding="utf-8"), (
            f"stale tracked output {fresh.name}; regenerate output/"
        )
