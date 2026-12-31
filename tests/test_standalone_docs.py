"""Offline contracts for standalone documentation and source citations."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[1]


def _broken_links(root: Path, page: Path) -> list[str]:
    text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.DOTALL)
    broken = []
    for target in re.findall(r"\]\(([^)\s]+)", text):
        parsed = urlsplit(target)
        if parsed.netloc or parsed.scheme or not parsed.path:
            continue
        path = (page.parent / unquote(parsed.path)).resolve()
        if not path.is_relative_to(root) or not path.exists():
            broken.append(f"{page.relative_to(root)} -> {target}")
    return broken


def test_standalone_documentation_links() -> None:
    pages = list(ROOT.glob("*.md"))
    for folder in (".agents", "docs", "scripts", "src", "tests"):
        pages.extend((ROOT / folder).rglob("*.md"))
    broken = [issue for page in pages for issue in _broken_links(ROOT, page)]
    assert not broken, "\n".join(broken)


def test_a_sibling_checkout_cannot_make_an_escaping_link_valid(tmp_path: Path) -> None:
    root = tmp_path / "standalone"
    root.mkdir()
    (tmp_path / "sibling.md").write_text("outside", encoding="utf-8")
    page = root / "README.md"
    page.write_text("[outside](../sibling.md#section) [missing](missing.md) [local](README.md#intro)")
    assert _broken_links(root, page) == ["README.md -> ../sibling.md#section", "README.md -> missing.md"]


def test_metadata_matches_source_and_keeps_archived_publication_distinct() -> None:
    config = yaml.safe_load((ROOT / "docs/manuscript/config.yaml").read_text(encoding="utf-8"))
    publication = config["publication"]
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    citation = yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))
    codemeta = json.loads((ROOT / "codemeta.json").read_text(encoding="utf-8"))
    zenodo = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))
    assert config["paper"]["version"] == publication["intended_version"] == version
    assert citation["version"] == codemeta["version"] == zenodo["version"] == version
    assert citation["doi"] == codemeta["identifier"] == publication["doi"]
    assert any(row["identifier"] == publication["doi"] and row["relation"] == "isVersionOf"
               for row in zenodo["related_identifiers"])
    if publication["release_status"] == "unreleased":
        assert publication["last_published_version"] != version
        assert "date-released" not in citation
        assert "dateModified" not in codemeta
        assert "publication_date" not in zenodo
        assert publication["version_doi"] != publication["doi"]
        assert publication["version_record"].endswith("/" + publication["version_doi"].rsplit(".", 1)[1])
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        assert f"Intended release: v{version} — unreleased." in readme
        assert f"Last published release: v{publication['last_published_version']}." in readme


def test_manuscript_links_survive_hydration_and_web_composition() -> None:
    source = ROOT / "docs/manuscript"
    hydrated = ROOT / "output/manuscript"
    combined = ROOT / "output/web/_combined_manuscript.md"
    preamble = hydrated / "preamble.md"
    assert preamble.is_file() and combined.is_file()
    targets = {
        "preamble.md": ("../../docs/manuscript/AGENTS.md",),
        "99_references.md": ("../manuscript/config.yaml", "../manuscript/references.bib"),
    }
    for name, links in targets.items():
        for page in (source / name, hydrated / name):
            content = page.read_text(encoding="utf-8")
            assert all(f"]({link})" in content for link in links), page
    content = combined.read_text(encoding="utf-8")
    assert all(f"]({link})" in content for link in targets["99_references.md"])
    pages = [*hydrated.glob("*.md"), combined]
    broken = [issue for page in pages for issue in _broken_links(ROOT, page)]
    assert not broken, "\n".join(broken)
