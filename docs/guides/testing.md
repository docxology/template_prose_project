# Testing

Tests live under `tests/` and run with:

```bash
.venv/bin/python -m pytest tests/ --cov=src --cov-fail-under=90
```

CI in `.github/workflows/` invokes the test suite. Keep tests deterministic,
offline, and based on real files or crafted temporary fixtures.
