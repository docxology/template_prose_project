# Standalone fork guide

## Purpose

`template_prose_project` is the manuscript-focused prose-review exemplar:
readability checks, bibliography diagnostics, report generation, figures, and
manuscript-variable injection.

## Copy This When

Use it when the main research object is a prose corpus or review manuscript and
the fork should preserve auditable editorial checks.

## Clean Copy Command

From the template repository root:

```bash
uv run python scripts/audit/copy_exemplar.py \
  --source templates/template_prose_project \
  --dest projects/working/my_prose_project \
  --new-name my_prose_project
```

Fallback when the helper is unavailable:

```bash
rsync -a \
  --exclude '.venv/' --exclude '.pytest_cache/' --exclude '.ruff_cache/' \
  --exclude 'htmlcov/' --exclude 'output/' --exclude 'rendered/' --exclude '*.egg-info/' \
   projects/working/my_prose_project/
```

## Required Post-Fork Edits

- Update `docs/manuscript/config.yaml`, `domain_profile.yaml`, `experiment_plan.yaml`,
  `CITATION.cff`, `.zenodo.json`, `codemeta.json`, and `pyproject.toml`.
- Replace manuscript chapters, bibliography, review thresholds, and any
  generated-report claims.
- Regenerate prose reports, figures, and manuscript variables after editing the
  corpus.

## Standalone environment

From an independent project root, use Python 3.14 or 3.15. The declared
`research-project-template` 5.3.0 SDK is pinned to a fixed public commit in
`pyproject.toml` and `uv.lock`, so the locked environment needs no unpublished
local wheel:

```bash
uv sync --locked --extra dev
```

Initial dependency preparation needs package access or a prepared cache. Use
the prepared `.venv/bin/python` interpreter for the commands below.

## Validation Commands

After standalone preparation, run from the project root:

```bash
.venv/bin/python scripts/run_prose_pipeline.py
.venv/bin/python scripts/z_generate_manuscript_variables.py
```

For the complete own suite, retain the declared coverage gate:

```bash
.venv/bin/python -I -m pytest tests/ --cov=src --cov-fail-under=90
```

To validate this checkout, follow the [pinned quickstart](quickstart.md).

## Intentional Non-Standalone Dependencies

This exemplar intentionally uses shared `infrastructure.prose` and manuscript
injection helpers. An independent fork installs the declared
`research-project-template` SDK matching `pyproject.toml`; it does not vendor
or copy an infrastructure tree. Keep optional live review separately explicit.

## What Not To Claim

Do not claim source completeness, readability outcomes, or bibliography health
from a renamed fork until the fork has regenerated its prose report and
manuscript variables against its own corpus.
