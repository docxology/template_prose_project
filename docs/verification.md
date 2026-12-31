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
| Manuscript | `docs/manuscript/config.yaml` `files` list: existing clean sections; abstract tokens are hydrated by the pipeline |
| Versioning | `0.5.0` across `pyproject.toml`, `CITATION.cff`, `codemeta.json`, `.zenodo.json`, manuscript config, and `CHANGELOG.md`; last published v0.4.2 history retained |
| CI | `.github/workflows/ci.yml` runs sync, pytest coverage gate, and strict prose pipeline |

## Expected results

Tests and the strict pipeline exit 0 and `check_compliance.py --root .` passes all required checks.

## Standalone publication checks

Run the following before generating local intermediates.

```sh
.venv/bin/python -m pytest -q tests/test_standalone_docs.py tests/test_publication_snapshot.py
```

The manifest and statistics must cover the same shippable files. Their
control reports, the evidence registry, validation and rendered provenance
are excluded from that inventory. The check still verifies that the
validation report binds the current manifest, composition, combined
manuscript and raw output fingerprint. It checks the matching provenance
and the Markdown summary. The portable Puppeteer digest substitutes
`<runner-chrome>` for `executablePath`. The raw output fingerprint also
protects the original bytes in an archive without Git.

## Regenerating published files

Follow [the producer order](output_conventions.md#regeneration) after every
manuscript edit. The references section links through `../manuscript/` so the
authored, hydrated and web copies can all reach the bibliography and config.
The preamble points back to the authored guide, which hydration excludes.

Render PDF, HTML and slides together from the complete resolved manuscript
with the pinned SDK and the required native tools. Include
`output/web/assets/source-web-fonts.js` emitted by the SDK with its embedded
font and decoder notices. The publication tests check the index and every
chapter for unresolved local dependencies. Check that each dependency is
also in the shipped set before capturing the final inventory.

In a prepared Template project, collect the stable shippable inventory,
refresh its manifest and statistics, validate that exact manifest before
Stage 4, then generate fresh validation and rendered provenance. Rerun the
publication checks on the clean delivery. File integrity and source-version
agreement confer no deposit authorization.
