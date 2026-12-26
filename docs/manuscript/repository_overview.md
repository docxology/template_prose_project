# template_prose_project — repository overview (resolved source summary)

`template_prose_project` is the prose-review exemplar for docxology/template: a
configurable, reproducible editorial pipeline built on `infrastructure/prose/`
(readability, structure, quality) and `infrastructure/reference/` (BibTeX
validation, citation density). The manuscript itself is the artifact under
review.

## Pipeline

The pipeline enforces Flesch-Kincaid readability bands, structural checks,
citation/BibTeX validation, and prose-quality gating. `config.yaml` defines
the manuscript target and review thresholds; `scripts/run_prose_pipeline.py`
runs the pipeline and `scripts/z_generate_manuscript_variables.py` fills the
abstract/style tokens from the latest JSON outputs. The zero-mock suite lives
in `tests/` with a >=90% source coverage gate.

## Verification

CI (`.github/workflows/ci.yml`) prepares the locked environment and runs:

```bash
uv sync --locked --extra dev
.venv/bin/python -m pytest tests/ --cov=src --cov-fail-under=90
.venv/bin/python scripts/run_prose_pipeline.py --strict
```

The intended release is v0.5.0 (unreleased; last published v0.4.2, concept DOI
10.5281/zenodo.20417104). The full hydrated manuscript stays under
`docs/manuscript/`; the sections listed in `config.yaml` `files` are the
placeholder-free repository-standard set, except the tokenized abstract which
is hydrated from generated outputs. Version is 0.5.0.
