# API index — template_prose_project

The package namespace lives in `src/template_prose_project/`, and the review
pipeline is driven by the repository scripts and configuration.

| Surface | Location / contract |
| --- | --- |
| Package namespace | `src/template_prose_project/__init__.py` |
| Manuscript configuration and prose thresholds | `docs/manuscript/config.yaml`, `config.yaml` |
| Prose review pipeline CLI | `scripts/run_prose_pipeline.py` (`--strict` gate) |
| Manuscript variable generation | `scripts/z_generate_manuscript_variables.py` |
| Prose/readability and reference infrastructure | shared `infrastructure/prose/` and `infrastructure/reference/` in the parent Template checkout |

See `docs/architecture.md`, `docs/rendering_pipeline.md`, and
`docs/testing_philosophy.md` for module contracts and test entry points.
