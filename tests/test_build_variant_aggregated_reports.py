"""Test the variant aggregated report: the builds of a variant, their `needs.json` and the step that builds the report."""

import json
import re
import sys
from pathlib import Path
from typing import Any

import pytest
from py_app_dev.core.exceptions import UserNotificationException
from py_app_dev.core.logging import logger
from pypeline.domain.execution_context import ExecutionContext

from yanga_core.domain.publish_manifest import PUBLISH_MANIFEST_FILE_NAME, ManifestEntry, PublishKind, PublishManifest
from yanga_core.domain.reports import REPORT_CONFIG_FILE_NAME, ReportData, ReportScope
from yanga_core.steps.build_variant_aggregated_reports import BuildVariantAggregatedReports, find_needs_files, get_build_name
from yanga_core.steps.register_spl_paths import RegisterSplPaths


def write_file(file: Path, content: str = "") -> Path:
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(content)
    return file


def build_manifest(variant: str, platform: str | None, build_type: str | None = None, reports: tuple[str, ...] = ()) -> PublishManifest:
    return PublishManifest(
        scope=ReportScope.VARIANT,
        build_time="2026-11-04T10:00:00+00:00",
        variant=variant,
        platform=platform,
        build_type=build_type,
        entries=[ManifestEntry(PublishKind.REPORT, "Variant report", link) for link in reports],
    )


@pytest.mark.parametrize(
    ("platform", "build_type", "expected"),
    [("p1", None, "p1"), ("p1", "Debug", "p1/Debug"), (None, "Debug", "Debug"), (None, None, "default")],
    ids=["platform only", "platform and build type", "build type only", "neither"],
)
def test_get_build_name(platform: str | None, build_type: str | None, expected: str) -> None:
    assert get_build_name(build_manifest("V1", platform, build_type)) == expected


def test_two_build_types_of_one_platform_are_two_builds(tmp_path: Path) -> None:
    debug = build_manifest("V1", "p1", "Debug", ("variants/V1/p1/Debug/reports/index.html",))
    release = build_manifest("V1", "p1", "Release", ("variants/V1/p1/Release/reports/index.html",))
    debug_file = write_file(tmp_path / "variants/V1/p1/Debug/reports/needs.json")
    release_file = write_file(tmp_path / "variants/V1/p1/Release/reports/needs.json")

    files = find_needs_files([debug, release], tmp_path)

    assert files == {"p1/Debug": debug_file, "p1/Release": release_file}


def test_builds_without_needs_json_are_left_out(tmp_path: Path) -> None:
    with_file = build_manifest("V1", "p1", reports=("variants/V1/p1/reports/index.html",))
    without_file = build_manifest("V1", "p2", reports=("variants/V1/p2/reports/index.html",))
    without_report = build_manifest("V1", "p3")
    expected = write_file(tmp_path / "variants/V1/p1/reports/needs.json")
    write_file(tmp_path / "variants/V1/p2/reports/index.html")
    # A file beside no report page does not count.
    write_file(tmp_path / "variants/V1/p3/needs.json")

    files = find_needs_files([with_file, without_file, without_report], tmp_path)

    assert files == {"p1": expected}


def test_needs_json_is_taken_beside_the_first_report_entry(tmp_path: Path) -> None:
    manifest = build_manifest("V1", "p1", reports=("variants/V1/p1/reports/index.html", "variants/V1/p1/other/index.html"))
    expected = write_file(tmp_path / "variants/V1/p1/reports/needs.json")
    write_file(tmp_path / "variants/V1/p1/other/needs.json")

    files = find_needs_files([manifest], tmp_path)

    assert files == {"p1": expected}


def needs_json(item_id: str, tests: list[str]) -> dict[str, Any]:
    """A `needs.json` as a build writes it, cut to what the merge reads."""
    item = {"id": item_id, "type": "spec", "title": "A specification", "content": "", "docname": "", "tests": tests}
    schema = {"properties": {"tests": {"field_type": "links"}, "tests_back": {"field_type": "backlinks"}}}
    return {"current_version": "1.0", "versions": {"1.0": {"needs": {item_id: item}, "needs_schema": schema}}}


def create_context(tmp_path: Path) -> ExecutionContext:
    context = ExecutionContext(project_root_dir=tmp_path)
    assert RegisterSplPaths(context).run() == 0
    return context


def add_build(context: ExecutionContext, variant: str, platform: str, tests: list[str] | None = None, build_type: str | None = None) -> None:
    """Register the manifest of a build; the build wrote a `needs.json` with one trace item when `tests` is given."""
    report_dir = Path("variants") / variant / platform / (build_type or "") / "reports"
    context.data_registry.insert(build_manifest(variant, platform, build_type, (f"{report_dir.as_posix()}/index.html",)), "test")
    if tests is not None:
        write_file(context.project_root_dir / ".yanga/build" / report_dir / "needs.json", json.dumps(needs_json("S_TRACE-1", tests)))


def use_fake_sphinx(context: ExecutionContext, monkeypatch: pytest.MonkeyPatch) -> None:
    """Replace the Sphinx run by one that writes only the front page."""

    class FakeSphinx:
        def __init__(self, command: list[str]) -> None:
            root_doc = next((arg.removeprefix("root_doc=") for arg in command if arg.startswith("root_doc=")), "index")
            self.page = Path(command[-1]) / f"{root_doc}.html"

        def execute(self) -> None:
            write_file(self.page, "<html></html>")

    monkeypatch.setattr(context, "create_process_executor", lambda command, cwd=None: FakeSphinx(command))


def aggregated_dir(project_root_dir: Path, variant: str) -> Path:
    return project_root_dir / ".yanga/build/variants" / variant / "aggregated"


def test_step_merges_the_builds_and_builds_the_report_with_sphinx(tmp_path: Path) -> None:
    write_file(
        tmp_path / "docs/conf.py",
        """
import os

from yanga_core.docs.sphinx import SphinxConfig

report_data = SphinxConfig().report_data
project = report_data.title if report_data else "Unknown"
extensions = ["sphinx_needs", "sphinx_needs_trace"]
needs_types = [{"directive": "spec", "title": "Specification", "prefix": "S_", "color": "#FEDCD2", "style": "node"}]
needs_links = {"tests": {"incoming": "is tested by", "outgoing": "tests"}}
if report_data and report_data.entries("trace-items"):
    merged_file = report_data.entries("trace-items")[0].files_to_be_included[0]
    needs_import_keys = {"merged": "/" + os.path.relpath(merged_file, os.path.dirname(__file__))}
""",
    )
    write_file(tmp_path / "docs/agg/index.rst", "Aggregated\n==========\n\n.. needimport:: merged\n")
    context = create_context(tmp_path)
    add_build(context, "V1", "p1", ["T_A"])
    add_build(context, "V1", "p2", ["T_B"])
    step = BuildVariantAggregatedReports(context, config={"source_dir": "docs", "root_doc": "agg/index"})

    exit_code = step.run()

    variant_dir = aggregated_dir(tmp_path, "V1")
    merged = json.loads((variant_dir / "needs.json").read_text())
    needs = merged["versions"][merged["current_version"]]["needs"]
    assert exit_code == 0
    assert list(needs) == ["S_TRACE-1"]
    assert needs["S_TRACE-1"]["platforms"] == ["p1", "p2"]
    assert needs["S_TRACE-1"]["tests"] == ["T_A", "T_B"]
    report_config = ReportData.from_json_file(variant_dir / "reports" / REPORT_CONFIG_FILE_NAME)
    assert (report_config.scope, report_config.variant_name, report_config.title) == (ReportScope.VARIANT_AGGREGATED, "V1", "V1")
    assert [entry.files_to_be_included for entry in report_config.entries("trace-items")] == [[variant_dir / "needs.json"]]
    assert "S_TRACE-1" in (variant_dir / "reports/agg/index.html").read_text()


@pytest.mark.parametrize("root_doc", ["index", "doc/aggregated/index"])
def test_step_writes_and_registers_the_manifest_of_the_report(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, root_doc: str) -> None:
    context = create_context(tmp_path)
    use_fake_sphinx(context, monkeypatch)
    add_build(context, "V1", "p1")
    step = BuildVariantAggregatedReports(context, config=None if root_doc == "index" else {"root_doc": root_doc})

    assert step.run() == 0

    manifest = PublishManifest.from_json_file(aggregated_dir(tmp_path, "V1") / PUBLISH_MANIFEST_FILE_NAME)
    assert (manifest.scope, manifest.variant) == (ReportScope.VARIANT_AGGREGATED, "V1")
    assert [(entry.kind, entry.link) for entry in manifest.entries] == [(PublishKind.REPORT, f"variants/V1/aggregated/reports/{root_doc}.html")]
    registered = [m for m in context.data_registry.find_data(PublishManifest) if m.scope == ReportScope.VARIANT_AGGREGATED]
    assert registered == [manifest]


def test_step_builds_a_report_for_each_variant_with_a_build_and_for_no_other(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    context = create_context(tmp_path)
    use_fake_sphinx(context, monkeypatch)
    add_build(context, "V1", "p1")
    add_build(context, "V2", "p1")
    context.data_registry.insert(PublishManifest(scope=ReportScope.SPL, build_time="t"), "test")
    context.data_registry.insert(PublishManifest(scope=ReportScope.VARIANT_AGGREGATED, build_time="earlier run", variant="V3"), "test")

    assert BuildVariantAggregatedReports(context).run() == 0

    report_configs = (tmp_path / ".yanga/build").glob(f"variants/*/aggregated/reports/{REPORT_CONFIG_FILE_NAME}")
    assert sorted(file.parts[-4] for file in report_configs) == ["V1", "V2"]


@pytest.mark.parametrize(
    ("platform", "build_type"),
    [("aggregated", None), ("aggregated", "Debug"), (None, "aggregated")],
    ids=["platform only", "platform and build type", "build type only"],
)
def test_step_fails_when_a_build_is_called_aggregated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, platform: str | None, build_type: str | None) -> None:
    context = create_context(tmp_path)
    use_fake_sphinx(context, monkeypatch)
    context.data_registry.insert(build_manifest("V1", platform, build_type), "test")

    with pytest.raises(UserNotificationException, match="V1/aggregated"):
        BuildVariantAggregatedReports(context).run()


def test_step_fails_when_two_builds_of_a_variant_have_the_same_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    context = create_context(tmp_path)
    use_fake_sphinx(context, monkeypatch)
    context.data_registry.insert(build_manifest("V1", "Debug"), "test")
    context.data_registry.insert(build_manifest("V1", None, "Debug"), "test")

    with pytest.raises(UserNotificationException, match=r"V1.*Debug"):
        BuildVariantAggregatedReports(context).run()


def test_step_fails_when_a_needs_file_cannot_be_read(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    context = create_context(tmp_path)
    use_fake_sphinx(context, monkeypatch)
    add_build(context, "V1", "p1", ["T_A"])
    needs_file = write_file(tmp_path / ".yanga/build/variants/V1/p1/reports/needs.json", "{")

    with pytest.raises(UserNotificationException, match=re.escape(str(needs_file))):
        BuildVariantAggregatedReports(context).run()


@pytest.mark.parametrize(
    ("trace_package_installed", "reason"),
    [(True, r"needs\.json"), (False, r"yanga-core\[trace\]")],
    ids=["no build has a needs.json", "package not installed"],
)
def test_step_builds_the_report_without_trace_items_and_logs_why(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, trace_package_installed: bool, reason: str) -> None:
    if not trace_package_installed:
        monkeypatch.setitem(sys.modules, "sphinx_needs_trace", None)
    context = create_context(tmp_path)
    use_fake_sphinx(context, monkeypatch)
    add_build(context, "V1", "p1", ["T_A"] if not trace_package_installed else None)
    messages: list[str] = []
    sink = logger.add(messages.append, level="INFO")

    try:
        assert BuildVariantAggregatedReports(context).run() == 0
    finally:
        logger.remove(sink)

    variant_dir = aggregated_dir(tmp_path, "V1")
    assert ReportData.from_json_file(variant_dir / "reports" / REPORT_CONFIG_FILE_NAME).entries("trace-items") == []
    assert not (variant_dir / "needs.json").exists()
    assert any(re.search(reason, message) for message in messages)


def test_step_removes_the_pages_of_an_earlier_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    context = create_context(tmp_path)
    use_fake_sphinx(context, monkeypatch)
    add_build(context, "V1", "p1")
    stale_page = write_file(aggregated_dir(tmp_path, "V1") / "reports/old.html")

    assert BuildVariantAggregatedReports(context).run() == 0

    assert not stale_page.exists()
    assert (aggregated_dir(tmp_path, "V1") / "reports/index.html").is_file()
