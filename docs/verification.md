# Verification — template_prose_project

Run from the standalone repository root with uv and Python 3.14+:

```bash
uv sync --locked --extra dev
.venv/bin/python -m pytest tests/ --cov=src --cov-fail-under=90
.venv/bin/python scripts/run_prose_pipeline.py --strict
```

| Surface | Verified by |
| --- | --- |
| Tests | `.venv/bin/python -m pytest tests/ --cov=src --cov-fail-under=90` (>=90% gate) |
| Prose pipeline | `.venv/bin/python scripts/run_prose_pipeline.py --strict` |
| Manuscript | `docs/manuscript/config.yaml` `files` list: overview + existing clean sections; abstract tokens are hydrated by the pipeline |
| Versioning | `0.5.0` across `pyproject.toml`, `CITATION.cff`, manuscript config, and `CHANGELOG.md`; last published v0.4.2 history retained |
| CI | `.github/workflows/ci.yml` runs sync, pytest coverage gate, and strict prose pipeline |

## Expected results

Tests and the strict pipeline exit 0 and `check_compliance.py --root .` passes all required checks.
