# Versioning and releases

`template_prose_project` uses Semantic Versioning (or CalVer `YYYY.MM.DD[.N]`). The version
must agree in `pyproject.toml`, the package `__version__` when present,
`CITATION.cff`, `codemeta.json`, `.zenodo.json`, and the newest version heading
in `CHANGELOG.md`. These files identify the source tree. While publication
is pending, omit `date-released` and retain the stable concept DOI.
Use `publication.last_published_version` and its version DOI in
[`docs/manuscript/config.yaml`](../manuscript/config.yaml) for the archived edition.

The source version is `0.5.0` and remains unreleased. The latest published
version is `0.4.2`. The Zenodo sidecar is proposed deposit metadata.
Only the release owner can authorize a deposit or tag. At that point, verify
the actual publication date and version DOI against the deposit before
updating the publication record.

Before release, regenerate derived docs, run tests and add release notes
under `docs/releases/`. Never move or delete tags or minted DOIs.
