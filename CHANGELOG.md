# Changelog

All notable changes to `template_prose_project` are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- The source citation files now agree on the intended version without
  assigning the archived release date to an unpublished version.
- Repair standalone guide links and make bibliography, configuration and
  preamble links resolve from the authored and generated manuscripts.
- Check published files, local web assets, inventory and statistics against
  the validation and provenance records, including raw browser settings in
  source archives.
- Point the vendored Docker Compose build at the repository root with a
  committed `.python-version` so the Dockerfile dependency COPY inputs resolve.

## [0.5.0] - 2026-12-26

### Added

- Docxology public-repository standard surfaces: `docs/`, `docs/manuscript/`,
  `docs/api/`, `docs/guides/`, verification notes, citation metadata, tests/CI
  baseline, and version alignment.
