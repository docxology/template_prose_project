# References {#sec:references}

Bibliography lives in [`docs/manuscript/references.bib`](../manuscript/references.bib) and is read by Pandoc during PDF render. The build pipeline invokes Pandoc with `--natbib`, so every `[@key]` citation in the manuscript is rewritten to the appropriate `\cite{}`/`\citep{}`/`\citet{}` LaTeX command and resolved against the bib file.

This project does not auto-generate the bibliography — it **validates** that every `[@key]` cited in the prose has a matching entry, via the project's own `template_prose_project.pipeline.prose_facade.parse_bib_keys` helper (a lightweight BibTeX-key regex that skips `@comment` blocks). The check policy is configured under `bibliography:` in [`config.yaml`](../manuscript/config.yaml).

To validate that `references.bib` is syntactically clean:

```bash
.venv/bin/python -m infrastructure.reference.citation.cli validate \
    docs/manuscript/references.bib --strict
```
