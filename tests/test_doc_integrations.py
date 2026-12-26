"""
Executes the two integration guides against the integration packages.

Each guide runs as test_doc_samples.py runs a page, its ```python fences top to
bottom in one shared namespace, and every shown *Output* line must appear in
what the sample prints. openai_standins.py supplies the OpenAI classes, so the
guides run without a key and without a request to OpenAI.

A third test compares EXPECTED_INTEGRATION_METADATA of test_doc_versions.py with
the metadata of the installed integration packages.

A test skips where a package it needs is absent. With REQUIRE_INTEGRATIONS set
in the environment, it fails instead.
"""

import importlib.metadata
import os

import pytest
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet

import openai_standins
from test_doc_samples import DOCS, extract_blocks, run_page
from test_doc_versions import EXPECTED_INTEGRATION_METADATA, canonical

# Each guide, the packages it needs, and the stand-ins it runs with.
GUIDES = {
    "vector_database/integrations/langchain.md": (
        ["langchain-zeusdb", "langchain-openai"],
        openai_standins.install_for_langchain,
    ),
    "vector_database/integrations/llamaindex.md": (
        [
            "llama-index-vector-stores-zeusdb",
            "llama-index-embeddings-openai",
            "llama-index-llms-openai",
        ],
        openai_standins.install_for_llamaindex,
    ),
}


def require(distributions: list):
    """Skip the test, or fail it under REQUIRE_INTEGRATIONS, where a package is absent."""
    absent = []
    for distribution in distributions:
        try:
            importlib.metadata.version(distribution)
        except importlib.metadata.PackageNotFoundError:
            absent.append(distribution)
    if not absent:
        return
    message = f"not installed: {', '.join(absent)}"
    if os.environ.get("REQUIRE_INTEGRATIONS"):
        pytest.fail(message, pytrace=False)
    pytest.skip(message)


@pytest.mark.parametrize("guide", sorted(GUIDES))
def test_guide_samples_run_and_match_documented_output(guide, tmp_path, monkeypatch):
    """Run a guide's samples in order; every block must run and match the page."""
    distributions, install_standins = GUIDES[guide]
    require(distributions)

    # Saved indexes and any other files land in the temp directory.
    monkeypatch.chdir(tmp_path)
    install_standins(monkeypatch)

    blocks = extract_blocks((DOCS / guide).read_text(encoding="utf-8"))
    assert blocks, f"{guide} has no executable python fences"

    failures = run_page(guide, blocks)
    if failures:
        report = "\n".join(f"{guide}:{lineno}: {message}" for lineno, message in failures)
        pytest.fail(
            f"{guide}: {len(failures)} of {len(blocks)} blocks failed\n{report}",
            pytrace=False,
        )


@pytest.mark.parametrize("package", sorted(EXPECTED_INTEGRATION_METADATA))
def test_the_expected_integration_metadata_matches_the_installed_package(package):
    """The table of test_doc_versions.py against what the installed package declares."""
    require([package])

    declared = {
        "python": SpecifierSet(importlib.metadata.metadata(package)["Requires-Python"])
    }
    for entry in importlib.metadata.requires(package) or []:
        requirement = Requirement(entry)
        if requirement.marker is None:
            declared[canonical(requirement.name)] = requirement.specifier

    version = importlib.metadata.version(package)
    for name, spec in EXPECTED_INTEGRATION_METADATA[package].items():
        assert declared.get(canonical(name)) == SpecifierSet(spec), (
            f"{package} {version} declares {name}{declared.get(canonical(name))}, while "
            f"EXPECTED_INTEGRATION_METADATA and the site say {name}{spec}. "
            f"Update the table and the site together."
        )
