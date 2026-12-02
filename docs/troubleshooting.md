# Troubleshooting

## Diagnostic flow

```mermaid
flowchart TB
    FAIL([Pipeline / test failure]) --> WHERE{Which stage?}
    WHERE -- read --> NOM{docs/manuscript/<br/>exists?}
    WHERE -- analyse --> ENC{file encoding<br/>UTF-8?}
    WHERE -- bibliography --> BIB{references.bib<br/>parses?}
    WHERE -- check --> POL{config.yaml<br/>thresholds correct?}
    WHERE -- figures --> RES{manuscript_report.json<br/>exists?}
    WHERE -- coverage --> COV{coverage<br/>under 90%?}

    NOM -- no --> CFG[Edit manuscript_dir in config.yaml]
    ENC -- no --> CONV[Convert files to UTF-8]
    BIB -- no --> VALIDATE[Run infrastructure.reference.citation.cli validate]
    POL -- no --> RELAX[Loosen thresholds; run with --strict only after green]
    RES -- no --> RUNFIRST[Run run_prose_pipeline.py first]
    COV -- yes --> ADD[Add tests for missing branches]

    classDef question fill:#1e3a8a,stroke:#0f172a,color:#fff
    classDef fix fill:#0f766e,stroke:#0f172a,color:#fff
    class WHERE,NOM,ENC,BIB,POL,RES,COV question
    class CFG,CONV,VALIDATE,RELAX,RUNFIRST,ADD fix
```

## Common failures

### "Pipeline failed in `every_file_has_h1`"

**Symptom:** `output/checks.json` shows `every_file_has_h1` failed with
a list of files that do not start with `#`.

**Fixes:**

1. Each file under `docs/manuscript/` must begin with a top-level heading
   (`# Title`). Add an H1 to the offending file.
2. If the file is intentionally H1-less (e.g. front-matter-only),
   exclude it via the `exclude_filenames` argument to
   `infrastructure.prose.read_manuscript_dir` — but typically the right
   fix is to add the H1.
3. Or set `prose.require_h1_per_section: false` in `docs/manuscript/config.yaml`
   (loosens the policy globally).

### "Bibliography consistency failed: missing keys"

**Symptom:** `bibliography_consistency` failed; `details.missing` lists
`[@key]` references in the prose that do not appear in `references.bib`.

**Fixes:**

1. Add the missing entries to `docs/manuscript/references.bib` (this project
   never writes to the bib — manual curation is intentional).
2. Or remove the offending `[@key]` from the prose if the citation was
   speculative.
3. Or set `bibliography.fail_on_missing: false` in `config.yaml` to
   warn rather than fail.

### "Grade level out of band"

**Symptom:** `grade_level_in_band` failed; FKGL is outside
`[target_grade_level_min, target_grade_level_max]`.

**Fixes:**

1. **Too high (dense prose):** shorten sentences, replace polysyllabic
   words with simpler synonyms, split paragraphs.
2. **Too low (over-simple):** verify `docs/manuscript/` contains the actual
   prose, not placeholder text. The default min of 10.0 corresponds to
   roughly mid-secondary-school reading; below that suggests stub
   content.
3. Or widen the band in `config.yaml`.

### "Figures missing"

**Symptom:** `output/figures/` is empty after a run.

**Fixes:**

1. `output/manuscript_report.json` does not exist — the figure stage
   exits 2 when there's no input. Run `run_prose_pipeline.py` first.
2. Matplotlib backend issue — the figure module sets `MPLBACKEND=Agg`
   automatically; verify that environment variable is not being
   overridden by the shell.

### "Coverage below 90%"

**Symptom:** `uv run pytest projects/working/template_prose_project/tests/` exits with
"coverage below 90".

**Fixes:**

* Add tests for branches reported in the coverage output.
* Untested code in `src/` is the most common cause; `scripts/` is *not*
  in the coverage source tree.

### "ImportPathMismatchError when running tests"

**Symptom:**
```
_pytest.pathlib.ImportPathMismatchError: ('tests.conftest', ...)
```
when running `uv run pytest tests/ projects/working/template_prose_project/tests/` together.

**Cause:** Both directories are named `tests/` and pytest's import path
discovery confuses them.

**Fix:** Run them separately. The infrastructure pipeline always invokes
them in separate subprocess calls so this only affects ad-hoc usage.

<a id="pdf-rendering-stage-fails-mmdc-could-not-find-chrome"></a>

### Mermaid diagrams appear as source in the PDF

Stage 03 logs a warning beginning `mmdc failed for inline_mermaid_` when the
browser render fails. The combined PDF can still pass validation with the
Mermaid source in place of a figure. A missing `mmdc` executable can stop the
render earlier.

Install the locked JavaScript tooling and Puppeteer's browser, or configure
system Chromium, using the [pinned setup](quickstart.md#render-and-validate).
If you isolate the render in a network namespace, enable loopback so Puppeteer
can connect to the local browser.

```sh
uv run python scripts/pipeline/stage_03_render.py --project working/template_prose_project
uv run python scripts/pipeline/stage_04_validate.py --project working/template_prose_project
```

Look for `Rendered 2 inline Mermaid diagram(s) for PDF output` in the Stage 03
log and open Pipeline Internals in the PDF to check both figures.

### "Tests report PASSED but ran 0 tests / 0.0% coverage"

**Symptom:** `scripts/pipeline/stage_01_test.py --project working/template_prose_project`
prints `Project: ✓ PASSED (0/0 tests, 0.0% coverage)` and exits 0, while the
documented direct command runs all tests at full coverage.

**Cause:** the aggregate runner resolves the project interpreter from
`projects/working/template_prose_project/.venv`. If that venv exists but lacks
`pytest`/`pytest-cov` (created by `uv venv` without `uv sync`), pytest
collects nothing. A green exit with **zero collected tests is not a pass.**

**Fixes:**

1. Run the **canonical per-project gate** directly — this is the real
   quality gate (it always uses the workspace interpreter and the repo-root
   coverage config):
   ```bash
   uv run pytest projects/working/template_prose_project/tests/ \
     --cov=projects/working/template_prose_project/src --cov-fail-under=90
   ```
2. Or `uv sync` so the per-project `.venv` has the test deps.
3. Always verify the run **collected > 0 tests AND coverage ≥ 90%** — exit
   code 0 alone is insufficient. (The current runner now falls back to the
   workspace interpreter and hard-fails a 0-collected or below-threshold run;
   the direct command above is still the authoritative gate.)

**Coverage-config note:** the project's own `pyproject.toml`
`[tool.coverage]` uses *project-relative* `source`/`omit` paths that do not
resolve when pytest runs from the repo root. The canonical command and the
runner both measure against the **repo-root** `pyproject.toml` coverage
config — that is the number the 90% gate enforces (live % →
[`docs/_generated/COUNTS.md`](https://github.com/docxology/template/blob/87704feae0a4490ef7dad9c931d268e8c30273c2/docs/_generated/COUNTS.md)).

## Where to look

* `output/checks.json` — every check's pass/fail with `details` payload.
* `output/manuscript_report.json` — full per-file metrics.
* `output/run_summary.json` — one-line summary.
* `output/review_report.md` — human-readable narrative of all the above.
