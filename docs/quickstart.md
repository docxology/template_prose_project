# Run the prose review and render the manuscript

The standalone checkout contains the editable sources and a tracked output snapshot. Use the steps below to build the exact checkout you are reviewing. Register it with the pinned Python runner to review the manuscript before installing the reader tools. The manuscript starts at [`docs/manuscript/`](manuscript/README.md).

## Set up the pinned runner

Install Git and uv and use Python 3.14 or later. Set `PROSE_CHECKOUT` to the absolute path of a clean checkout of this repository at the commit to build. Run these commands from a directory where you can clone the template:

```sh
git clone https://github.com/docxology/template.git prose-template-runner
cd prose-template-runner
git checkout --detach 87704feae0a4490ef7dad9c931d268e8c30273c2
uv sync --locked

project=projects/working/template_prose_project
mkdir -p projects/working
git -C "$PROSE_CHECKOUT" worktree add --detach "$PWD/$project" HEAD
# Move aside any snapshot in the disposable working checkout.
if [ -d "$project/output" ]; then
  mv "$project/output" "$(mktemp -d)/published-output"
fi
```

These commands use the pinned runner’s lock for analysis and rendering.
The standalone [project lock](../uv.lock) supplies a PyYAML wheel for
CPython 3.15. On Linux x86-64, its locked ContourPy, kiwisolver, Matplotlib
and NumPy versions still require source builds on 3.15.

## Check sources and generate analysis

From the pinned template root, run the strict review first:

```sh
uv run --no-sync python "$project/scripts/run_prose_pipeline.py" --strict
```

Use the same locked environment to test the project and prepare its figures and manuscript variables:

```sh
uv run --no-sync pytest "$project/tests" \
  --cov="$project/src" --cov-fail-under=90
uv run --no-sync python "$project/scripts/y_generate_prose_figures.py"
uv run --no-sync python "$project/scripts/z_generate_manuscript_variables.py"
```

The strict review reads [`config.yaml`](manuscript/config.yaml) and the [bibliography](manuscript/references.bib), then writes the review report and JSON checks under project-local `output/`. The next two scripts generate three diagnostic PNGs and hydrate the abstract variables in `output/manuscript/`. Edit `prose` and `bibliography` in `config.yaml` to tune the checks, and rerun all three scripts after changing the manuscript.

## Render and validate

Install Node.js with npm, Pandoc, a version-compatible `pandoc-crossref` on `PATH`, and XeLaTeX with the [pinned runner's TeX packages](https://github.com/docxology/template/blob/87704feae0a4490ef7dad9c931d268e8c30273c2/docs/guides/startup-and-setup.md#install-missing-tools). From the same runner root, install the locked JavaScript tools and the browser for Mermaid:

```sh
npm ci
export PATH="$PWD/node_modules/.bin:$PATH"
npx --no-install puppeteer browsers install chrome-headless-shell
```

To use system Chromium, run `PUPPETEER_SKIP_DOWNLOAD=1 npm ci` instead of the two install commands, keep the `PATH` update, and export `PUPPETEER_EXECUTABLE_PATH` with the Chromium executable path. The pinned Mermaid runner rejects JavaScript overrides. Run in a shell without `NODE_PATH` or `NODE_OPTIONS` set.

```sh
uv run python scripts/pipeline/stage_03_render.py --project working/template_prose_project
uv run python scripts/pipeline/stage_04_validate.py --project working/template_prose_project
```

Open `$project/output/pdf/template_prose_project_combined.pdf` and `$project/output/web/index.html`. Check the hydrated abstract, numbered sections, and bibliography in both readers. In the PDF, verify the running page numbers and both Mermaid figures in Pipeline Internals. Stage 03 should report `Rendered 2 inline Mermaid diagram(s) for PDF output`. If the PDF shows Mermaid source, follow [Mermaid troubleshooting](troubleshooting.md#mermaid-diagrams-appear-as-source-in-the-pdf). The three prose diagnostic plots are standalone files in `output/figures/`. Inspect `output/slides/` for the enabled per-section slide PDFs and `output/reports/validation_report.json` and `output/reports/rendered_provenance.json` for validation and build provenance. See the [output inventory](output_conventions.md) for each file's producer.

From the project checkout, run `git diff --check` and check Markdown navigation offline with Lychee:

```sh
lychee --offline README.md STANDALONE.md AGENTS.md 'docs/**/*.md'
```
