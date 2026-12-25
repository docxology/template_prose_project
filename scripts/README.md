# `template_prose_project/scripts/`

Three thin orchestrators plus optional preflight (alphabetical execution order under stage 02).

## Quick reference

```bash
# Optional manuscript preflight (AESTHETIC — not pipeline-required)
.venv/bin/python scripts/00_preflight.py

# Full review
.venv/bin/python scripts/run_prose_pipeline.py

# Strict mode (exit non-zero on check failure)
.venv/bin/python scripts/run_prose_pipeline.py --strict

# Generate figures (requires manuscript_report.json from previous step)
.venv/bin/python scripts/y_generate_prose_figures.py

# Hydrate manuscript variables (requires manuscript_report.json)
.venv/bin/python scripts/z_generate_manuscript_variables.py
```

## Execution order

| Order | Script | Inputs | Outputs |
|---|---|---|---|
| 0 (optional) | `00_preflight.py` | `docs/manuscript/` | Preflight diagnostics (stdout) |
| 1 | `run_prose_pipeline.py` | `docs/manuscript/` + `docs/manuscript/config.yaml` | `output/{manuscript_report,checks,run_summary}.json`, `output/review_report.md` |
| 2 | `y_generate_prose_figures.py` | `output/manuscript_report.json` | `output/figures/{section_word_counts,readability_metrics,citation_density}.png` |
| 3 | `z_generate_manuscript_variables.py` | `output/manuscript_report.json` + config | `output/data/manuscript_variables.json` |

The naming convention (`run_*`, `y_*`, `z_*`) ensures the infrastructure
pipeline runner executes them in the right order without any extra
configuration.

See [AGENTS.md](AGENTS.md) for the thin-orchestrator rules and
checklist for adding new scripts.
