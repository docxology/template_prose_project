# Getting started

A configurable, reproducible prose-review pipeline built on infrastructure/prose/ (readability + structure + quality) and infrastructure/reference/ (BibTeX validation). Exemplar roster: projects/AGENTS.md.

## Run the local checks

```bash
.venv/bin/python -m pytest tests/ --cov=src --cov-fail-under=90
```

Inspect [../verification.md](../verification.md) for what each check proves and
[../repository-standard.md](../repository-standard.md) for the repository
contract.
