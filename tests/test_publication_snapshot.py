"""Check published bytes independently of the render run's validation report."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
# These are the platform's control reports, including this manifest itself.
# The composition and test reports are ordinary registered artifacts.
CONTROL_REPORTS = {
    f"output/reports/{name}"
    for name in (
        "artifact_manifest.json",
        "evidence_registry.json",
        "output_statistics.json",
        "output_statistics.txt",
        "rendered_provenance.json",
        "validation_report.json",
        "validation_report.md",
    )
}


def _published_files(root: Path, *, require_controls: bool = False) -> set[str]:
    if (root / ".git").exists():
        listing = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z", "--", "output/"])
        names = {name.decode("utf-8") for name in listing.split(b"\0") if name}
    else:
        # A source archive has no Git index. Check every shipped output there.
        names = {p.relative_to(root).as_posix() for p in (root / "output").rglob("*") if p.is_file()}
    if require_controls:
        assert CONTROL_REPORTS <= names, "missing control report in the delivery"
        for name in CONTROL_REPORTS:
            path = root / name
            assert path.is_file() and path.resolve() == path and path.stat().st_size, name
    return names - CONTROL_REPORTS


def _check_inventory(root: Path, payload: dict, expected: set[str]) -> Counter[str]:
    assert payload["inventory_mode"] == "stable-shippable-output-v1"
    assert payload["issues"] == []
    entries = payload["entries"]
    assert expected and isinstance(entries, list)
    names = [entry["path"] for entry in entries]
    assert len(set(names)) == len(names), "duplicate artifact paths"
    assert set(names) == expected, "published file set disagrees with the manifest"
    counts: Counter[str] = Counter()
    for entry in entries:
        path = root / entry["path"]
        assert path.is_file() and path.resolve() == path, f"missing or linked artifact {path}"
        assert entry["contract_match"] is True, path
        body = path.read_bytes()
        if path.name.endswith(".puppeteer.json"):
            # The SDK fingerprints a portable browser locator. Verify the raw
            # tracked bytes too, so normalization cannot hide a local edit.
            if (root / ".git").exists():
                indexed = subprocess.check_output(["git", "-C", str(root), "cat-file", "blob", ":" + entry["path"]])
                assert indexed == body, f"unpublished browser settings in {path}"
            settings = json.loads(body)
            assert isinstance(settings["executablePath"], str)
            settings["executablePath"] = "<runner-chrome>"
            body = (json.dumps(settings, sort_keys=True) + "\n").encode("utf-8")
        assert type(entry["size_bytes"]) is int and len(body) == entry["size_bytes"], f"wrong size for {path}"
        assert hashlib.sha256(body).hexdigest() == entry["sha256"], f"wrong digest for {path}"
        relative = path.relative_to(root / "output")
        counts[relative.parts[0] if len(relative.parts) > 1 else "root"] += 1
    return counts


def test_published_output_snapshot() -> None:
    reports = ROOT / "output/reports"
    manifest = json.loads((reports / "artifact_manifest.json").read_text(encoding="utf-8"))
    expected = _published_files(ROOT, require_controls=True)
    counts = _check_inventory(ROOT, manifest, expected)
    statistics = json.loads((reports / "output_statistics.json").read_text(encoding="utf-8"))
    assert statistics["inventory_mode"] == manifest["inventory_mode"]
    assert statistics["total_files"] == len(expected)
    assert not statistics["missing_expected_files"]
    sizes: Counter[str] = Counter()
    for name in expected:
        relative = Path(name).relative_to("output")
        category = relative.parts[0] if len(relative.parts) > 1 else "root"
        sizes[category] += (ROOT / name).stat().st_size
    for key, size in sizes.items():
        assert statistics["directories"][key]["total_size_bytes"] == size, key
    assert statistics["total_size_mb"] == sum(sizes.values()) / (1024 * 1024)
    recorded = {name: item["file_count"] for name, item in statistics["directories"].items() if item["file_count"]}
    assert recorded == counts
    human = (reports / "output_statistics.txt").read_text(encoding="utf-8").splitlines()
    assert f"Total Files: {len(expected)}" in human
    assert f"Total Size: {statistics['total_size_mb']:.2f} MB" in human
    for category, total in counts.items():
        assert f"  • {category}: {total} files ({sizes[category] / (1024 * 1024):.2f} MB)" in human


def test_snapshot_rejects_drift_even_when_contract_match_is_true(tmp_path: Path) -> None:
    path = tmp_path / "output/sample.md"
    path.parent.mkdir()
    path.write_bytes(b"before")
    entry = {
        "path": "output/sample.md", "contract_match": True,
        "sha256": hashlib.sha256(b"before").hexdigest(), "size_bytes": 6,
    }
    payload = {"inventory_mode": "stable-shippable-output-v1", "entries": [entry], "issues": []}
    expected = {"output/sample.md"}
    with pytest.raises(AssertionError, match="missing control report"):
        _published_files(tmp_path, require_controls=True)
    assert _check_inventory(tmp_path, payload, expected) == {"root": 1}
    with pytest.raises(AssertionError, match="file set"):
        _check_inventory(tmp_path, payload, expected | {"output/missing.md"})
    with pytest.raises(AssertionError, match="duplicate"):
        _check_inventory(tmp_path, {**payload, "entries": [entry, entry]}, expected)
    path.write_bytes(b"edited")
    with pytest.raises(AssertionError, match="wrong digest"):
        _check_inventory(tmp_path, payload, expected)
    path.write_bytes(b"longer text")
    with pytest.raises(AssertionError, match="wrong size"):
        _check_inventory(tmp_path, payload, expected)
    path.unlink()
    with pytest.raises(AssertionError, match="missing or linked"):
        _check_inventory(tmp_path, payload, expected)


def _record(root: Path, relative: str) -> dict:
    path = root / relative
    assert path.resolve() == path and path.is_file(), relative
    body = path.read_bytes()
    return {"path": relative, "size_bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def _check_evidence(root: Path, inputs: dict, receipt: dict) -> None:
    files = receipt["evidence_files"]
    required = {
        "artifact_manifest": "output/reports/artifact_manifest.json",
        "combined_manuscript": "output/web/_combined_manuscript.md",
        "composition_manifest": "output/reports/manuscript_composition.json",
        "validation_report": "output/reports/validation_report.json",
    }
    assert set(files) == set(required)
    for key, relative in required.items():
        actual = _record(root, relative)
        if key != "validation_report":
            assert inputs.get(key) == actual, f"validation does not bind {relative}"
        assert files[key] == actual, f"provenance does not bind {relative}"


def _check_raw_inventory(root: Path, expected: set[str], inputs: dict, statistics: dict) -> None:
    """The SDK's aggregate output fingerprint binds the raw bytes of all shipped files."""
    digest = hashlib.sha256()
    categories: dict[str, dict[str, int]] = {}
    for relative in sorted(expected):
        record = _record(root, relative)
        digest.update(f"{relative}\0{record['sha256']}\n".encode())
        path = Path(relative).relative_to("output")
        key = path.parts[0] if len(path.parts) > 1 else "root"
        category = categories.setdefault(key, {"files": 0, "size_bytes": 0})
        category["files"] += 1
        category["size_bytes"] += record["size_bytes"]
    assert inputs["fingerprints"]["output"] == {
        "file_count": len(expected), "sha256": digest.hexdigest(),
    }, "raw output fingerprint differs"
    assert statistics["inventory_mode"] == "stable-shippable-output-v1"
    assert statistics["stable_inventory"] == {
        "mode": statistics["inventory_mode"],
        "total_files": len(expected),
        "total_size_bytes": sum(row["size_bytes"] for row in categories.values()),
        "categories": categories,
    }, "validation counts differ"
    for key in ("pdf", "figures", "data"):
        if key in categories:
            assert statistics[key]["files"] == categories[key]["files"], key


def test_validation_and_provenance_bind_the_shipped_render() -> None:
    from infrastructure.rendering.manuscript_composition import build_manuscript_composition
    from infrastructure.rendering.manuscript_discovery import discover_manuscript_files
    from infrastructure.validation.rendered_snapshot import validate_green_report_payload

    project = "templates/template_prose_project"
    reports = ROOT / "output/reports"
    validation = json.loads((reports / "validation_report.json").read_bytes())
    receipt = json.loads((reports / "rendered_provenance.json").read_bytes())
    assert validation["checks"]["Artifact manifest"] is True
    inputs = dict(validate_green_report_payload(validation, project))
    assert inputs["schema_version"] == "template-validated-rendered-inputs-v1"
    assert receipt["schema_version"] == "template-rendered-provenance-v2"
    assert receipt["evidence_mode"] == "validated-co-snapshot-fingerprint-bridge"
    assert receipt["project"] == project
    _check_evidence(ROOT, inputs, receipt)
    assert receipt["fingerprints"] == inputs["fingerprints"]
    _check_raw_inventory(ROOT, _published_files(ROOT), inputs, validation["output_statistics"])
    markdown = (reports / "validation_report.md").read_text(encoding="utf-8").splitlines()
    assert f"**Generated:** {validation['timestamp']}" in markdown
    assert Counter(row for row in markdown if row.startswith("- ")) == Counter(
        f"- \u2705 PASS: {name}" for name in validation["checks"]
    )

    combined = ROOT / "output/web/_combined_manuscript.md"
    composition = json.loads((reports / "manuscript_composition.json").read_bytes())
    sources = discover_manuscript_files(ROOT / "docs/manuscript")
    assert sources
    rendered = discover_manuscript_files(ROOT / "output/manuscript")
    by_name = {source.name: source for source in sources}
    assert set(by_name) <= {page.name for page in rendered}
    consumed = []
    for page in rendered:
        source = by_name.get(page.name)
        if source is None:
            assert page.name in {"00_00_transmission_begin.md", "99_zz_transmission_end.md"}
        consumed.append({
            "source_path": source.relative_to(ROOT).as_posix() if source else None,
            "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest() if source else None,
            "rendered_path": page.relative_to(ROOT).as_posix(),
            "rendered_sha256": hashlib.sha256(page.read_bytes()).hexdigest(),
        })
    assert composition == build_manuscript_composition(
        ROOT, project, rendered, combined, algorithm=composition["algorithm"]
    ).to_dict()
    assert receipt["consumed_manuscript"] == inputs["consumed_manuscript"] == consumed


def test_new_manifest_invalidates_old_control_reports(tmp_path: Path) -> None:
    reports = tmp_path / "output/reports"
    reports.mkdir(parents=True)
    web = tmp_path / "output/web"
    web.mkdir()
    manifest = reports / "artifact_manifest.json"
    manifest.write_bytes(b'{"entries": []}\n')
    (reports / "manuscript_composition.json").write_bytes(b"{}\n")
    (web / "_combined_manuscript.md").write_bytes(b"combined\n")
    inputs = {
        "artifact_manifest": _record(tmp_path, "output/reports/artifact_manifest.json"),
        "composition_manifest": _record(tmp_path, "output/reports/manuscript_composition.json"),
        "combined_manuscript": _record(tmp_path, "output/web/_combined_manuscript.md"),
    }
    validation = reports / "validation_report.json"
    validation.write_text(json.dumps({"validated_inputs": inputs}), encoding="utf-8")
    receipt = {"evidence_files": {
        **inputs, "validation_report": _record(tmp_path, "output/reports/validation_report.json"),
    }}
    _check_evidence(tmp_path, inputs, receipt)
    manifest.write_bytes(manifest.read_bytes() + b"\n")
    with pytest.raises(AssertionError, match="validation does not bind .*artifact_manifest"):
        _check_evidence(tmp_path, inputs, receipt)
    inputs["artifact_manifest"] = _record(tmp_path, "output/reports/artifact_manifest.json")
    with pytest.raises(AssertionError, match="provenance does not bind .*artifact_manifest"):
        _check_evidence(tmp_path, inputs, receipt)
    receipt["evidence_files"]["artifact_manifest"] = inputs["artifact_manifest"]
    validation.write_text(json.dumps({"validated_inputs": inputs}), encoding="utf-8")
    with pytest.raises(AssertionError, match="provenance does not bind .*validation_report"):
        _check_evidence(tmp_path, inputs, receipt)


class _WebDependencies(HTMLParser):
    """Discover local navigation, images, media and renderer-owned scripts offline."""

    def __init__(self, markup: str) -> None:
        super().__init__()
        self.urls: list[str] = []
        self.fonts: list[str] = []
        self.in_style = False
        self.feed(markup)
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        fields = {key: value or "" for key, value in attrs}
        assert tag != "base", "base URL overrides local dependencies"
        for attribute in ("href", "src", "poster", "xlink:href"):
            if attribute in fields:
                self.urls.append(fields[attribute])
        if tag == "object" and "data" in fields:
            self.urls.append(fields["data"])
        if "srcset" in fields:
            self.urls.extend(part.split()[0] for part in re.split(r",\s+", fields["srcset"]) if part.strip())
        if "style" in fields:
            self._styles(fields["style"])
        if tag == "script" and "data-template-source-font-loader" in fields:
            self.fonts.append(fields["src"])
        if tag == "style":
            self.in_style = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "style":
            self.in_style = False

    def handle_data(self, data: str) -> None:
        if self.in_style:
            self._styles(data)

    def _styles(self, css: str) -> None:
        self.urls.extend(re.findall(r"""url\(\s*['"]?([^'")\s]+)""", css, re.IGNORECASE))


def _check_web_targets(root: Path, page: Path, shipped: set[str]) -> _WebDependencies:
    dependencies = _WebDependencies(page.read_text(encoding="utf-8"))
    for raw in dependencies.urls:
        url = urlsplit(raw.strip())
        if url.netloc or url.scheme or not url.path:
            continue
        target = (page.parent / unquote(url.path)).resolve()
        assert target.is_relative_to(root) and target.is_file(), f"missing local resource in {page.name}: {raw}"
        assert target.relative_to(root).as_posix() in shipped, f"unpublished local resource in {page.name}: {raw}"
    return dependencies


def test_web_pages_ship_their_local_dependencies() -> None:
    from infrastructure.rendering._web_font_assets import source_web_font_javascript

    web = ROOT / "output/web"
    shipped = _published_files(ROOT)
    chapters = {f"manuscript__{page.stem}.html" for page in (ROOT / "docs/manuscript").glob("[0-9][0-9]_*.md")}
    pages = [ROOT / name for name in sorted(shipped) if name.startswith("output/web/") and name.endswith(".html")]
    assert chapters and {web / name for name in chapters | {"index.html"}} <= set(pages)
    for page in pages:
        dependencies = _check_web_targets(ROOT, page, shipped)
        assert dependencies.fonts == ["assets/source-web-fonts.js"], page
        if page.name in {"index.html", "manuscript__99_references.html"}:
            for name in ("references.bib", "config.yaml"):
                assert f"../manuscript/{name}" in dependencies.urls, page
    # This comparison also checks inclusion of the SDK's font and decoder licenses.
    assert (web / "assets/source-web-fonts.js").read_bytes() == source_web_font_javascript().encode("utf-8")


def test_missing_or_unpublished_local_resource_is_rejected(tmp_path: Path) -> None:
    web = tmp_path / "output/web"
    web.mkdir(parents=True)
    page = web / "index.html"
    asset = web / "assets/source-web-fonts.js"
    page.write_text('<script data-template-source-font-loader src="assets/source-web-fonts.js"></script>')
    shipped = {asset.relative_to(tmp_path).as_posix()}
    with pytest.raises(AssertionError, match="missing local resource"):
        _check_web_targets(tmp_path, page, shipped)
    asset.parent.mkdir()
    asset.write_text("// offline resource fixture\n")
    with pytest.raises(AssertionError, match="unpublished local resource"):
        _check_web_targets(tmp_path, page, set())
    assert _check_web_targets(tmp_path, page, shipped).fonts == ["assets/source-web-fonts.js"]
    page.write_text('<a href="../missing.md?download=1#citation">Missing</a>')
    with pytest.raises(AssertionError, match="missing local resource"):
        _check_web_targets(tmp_path, page, shipped)


def test_archive_checks_portable_and_raw_browser_settings(tmp_path: Path) -> None:
    """A changed loader path preserves the portable hash but changes the raw output fingerprint."""
    name = "output/figures/inline_mermaid.puppeteer.json"
    sidecar = tmp_path / name
    sidecar.parent.mkdir(parents=True)
    settings = {"executablePath": "/first/chrome", "args": ["--headless"]}
    original = json.dumps(settings).encode()
    sidecar.write_bytes(original)
    normalized = (json.dumps({**settings, "executablePath": "<runner-chrome>"}, sort_keys=True) + "\n").encode()
    payload = {
        "inventory_mode": "stable-shippable-output-v1",
        "issues": [],
        "entries": [{
            "path": name, "contract_match": True, "size_bytes": len(normalized),
            "sha256": hashlib.sha256(normalized).hexdigest(),
        }],
    }
    raw = hashlib.sha256(original).hexdigest()
    digest = hashlib.sha256(f"{name}\0{raw}\n".encode()).hexdigest()
    inputs = {"fingerprints": {"output": {"file_count": 1, "sha256": digest}}}
    statistics = {
        "inventory_mode": payload["inventory_mode"],
        "stable_inventory": {
            "mode": payload["inventory_mode"], "total_files": 1, "total_size_bytes": len(original),
            "categories": {"figures": {"files": 1, "size_bytes": len(original)}},
        },
        "figures": {"files": 1},
    }
    assert _published_files(tmp_path) == {name}
    assert _check_inventory(tmp_path, payload, {name}) == {"figures": 1}
    _check_raw_inventory(tmp_path, {name}, inputs, statistics)
    sidecar.write_bytes(original.replace(b"/first/", b"/other/"))
    assert _check_inventory(tmp_path, payload, {name}) == {"figures": 1}
    with pytest.raises(AssertionError, match="raw output fingerprint"):
        _check_raw_inventory(tmp_path, {name}, inputs, statistics)
    sidecar.write_bytes(original.replace(b"--headless", b"--modified"))
    with pytest.raises(AssertionError, match="wrong digest"):
        _check_inventory(tmp_path, payload, {name})
