---
status: Done (2026-11-29)
priority: Medium
related: [YCORE-005]
---

# [YCORE-006] Variant aggregated report kind

## Summary

As the owner of a product line, I want a report about one variant over all its builds, built by a yanga-core step and shown on that variant in the SPL overview, so that my project needs no pipeline code of its own to judge a variant across its platforms.

## Description

yanga-core knows three report scopes: component, variant (one build: one variant, one platform, one build type) and SPL. A statement such as "this variant is fully traced" is true only over all builds of the variant: a platform without tests reports every specification as untested, although another platform tests it. No scope fits such content, and no step reads more than one build of a variant.

A project that wants this report today writes its own pipeline step, switches its `conf.py` with environment variables, and finds the report in the overview template by a folder name in the link. This item gives the report kind a home: the scope, its output folder, the step that builds it, its publish manifest, and its place in the overview data.

Terms: a **build** is one variant on one platform with one build type. A **trace item** is one element of the trace chain (a requirement, a specification, an implementation, a test, a test result); sphinx-needs calls it a "need".

## What exists

- `ReportScope` has `COMPONENT`, `VARIANT` and `SPL` (`src/yanga_core/domain/reports.py`). `ReportData` is the one payload for every scope; a project's `conf.py` reads it through `SphinxConfig().report_data`.
- Report entries carry free tags, and `ReportData.entries(*tags)` selects them (YCORE-005).
- `SphinxBuildReport` builds only the SPL report: its output folder and its report config path are fixed to the SPL report folder (`src/yanga_core/steps/sphinx_build_report.py`).
- `WritePublishManifest` writes a `VARIANT` manifest in a variant build and an `SPL` manifest in the SPL pipeline. `CollectPublishManifests` registers every manifest under the variants build folder and the SPL one. `create_overview` groups the `VARIANT` manifests by variant into builds (`src/yanga_core/steps/render_spl_overview.py`); a variant has no reports of its own, only its builds have.
- `SPLPaths` puts a build at `variants/<variant>/<platform>[/<build type>]` under the build folder and its report in `reports` below it.
- The package `sphinx-needs-trace` merges the trace items of several builds (`merge_trace_items`, `needs_file`) and renders findings, totals and a trace graph from them. It needs Python 3.11 or newer, as yanga-core does.

## Scope decisions

- **A fourth scope, `VARIANT_AGGREGATED`** (2026-11-28). The content alone decides the report kind: the smallest thing it is true for. Content true for one variant over all its builds goes into the variant aggregated report. Rejected: a page in the SPL report (it mixes build results of one variant into content true for the whole product line); a section on the SPL overview (a navigation page).
- **The report is a kind, not a traceability page.** Traceability is its first content. The step always builds the report; the merged trace items are one input, present only when the builds wrote a `needs.json`.
- **Output folder**: `variants/<variant>/aggregated/` under the build folder, with the report in `reports` below it, from `SPLPaths`. A platform cannot be named `aggregated`; the step fails with a clear message when a build of that name exists. The reserved name is checked against the first part of the build name, not only the platform, and acceptance criterion 6 is read that way (2026-11-29, decided by the main session of the epic run of SB-012a). Reason: the folder sits beside the variant's builds, where a site publisher that takes `variants/**/reports/**` already finds it.
- **One step, `BuildVariantAggregatedReports`**, in the SPL pipeline after `CollectPublishManifests` and before `RenderSplOverview`. For each variant that has at least one collected `VARIANT` manifest it merges the trace items, writes the report config, runs Sphinx, and writes and registers the report's publish manifest. It has no list of variants: the collected manifests are the list. Rejected: a variant list in the step's configuration (the same list a second time).
- **Builds are keyed by platform and build type.** The name of a build in the merged data is the platform, or `<platform>/<build type>` when the manifest has a build type. Reason: two build types of one platform are two builds. A build whose manifest has no platform is named by its build type when it has one, and `default` when it has neither (2026-11-29, decided by the main session of the epic run of SB-012a). Reason: `SPLPaths` already names a build folder by the parts that are set, and the name `None` in the merged data would reach the reader of the report. Two builds of one variant with the same build name: the step fails with a message that names the variant and the build name (2026-11-29, decided by the main session of the epic run of SB-012a).
- **Where a build's trace items come from**: the file `needs.json` beside the page of the first `REPORT` entry of the build's manifest. A build without that file is left out of the merge. Reason: sphinx-needs writes the file into the output folder of the variant report when the project sets `needs_build_json`. A `needs.json` that cannot be read ends the step with a `UserNotificationException` that names the file, not with the `ValueError` of the package (2026-11-29, decided by the main session of the epic run of SB-012a, from the architecture review of the epic).
- **yanga-core does not read the `needs.json` format.** The step calls one function of `sphinx-needs-trace` that takes the files by build name and returns the merged file content (SNT-002). The package is an optional extra, `yanga-core[trace]`. Without the extra, or when no build has a `needs.json`, the step builds the report without merged trace items and logs that. Rejected: the merge code in yanga-core (yanga-core has no other use for the file formats of sphinx-needs).
- **How the project's `conf.py` learns what to build**: through the report config, as for every other scope. The step writes a `ReportData` with scope `VARIANT_AGGREGATED` and the variant name. The merged file is an entry of `variant_data` with the tag `trace-items` (YCORE-005), so `conf.py` finds it with `report_data.entries("trace-items")`. No environment variable beside the existing one for the report config file. The `conf.py` example in the how-to (2026-11-29, decided by the main session of the epic run of SB-012a, from the architecture review of the epic): it has the page switch, so only the aggregated pages are built in this scope and every other report leaves them out; it takes the path of the merged file from `SphinxReportConfig.files("trace-items")`, which holds when the source folder is the project root; it does not declare the fields `platforms` and `conflicting_fields`, because the extension `sphinx_needs_trace` declares them.
- **The front page** comes from the step's configuration: `root_doc`, default `index`, passed to Sphinx with `-D root_doc=<value>`. The published page is `<root_doc>.html` in the report folder. Reason: a project keeps the pages of this report in a folder of their own, and the step must know the page it links.
- **The Sphinx run is shared** with `SphinxBuildReport`: one function runs Sphinx for a report config, a source folder and an output folder, and fixes the links. Both steps call it. The report folder is emptied before the run, so pages of an older build are not published.
- **A manifest per aggregated report**: `PublishManifest` with scope `VARIANT_AGGREGATED`, the variant, the build time, the commit and the repository URL, with one `REPORT` entry, written to `variants/<variant>/aggregated/publish_manifest.json`. The step also registers it, because `CollectPublishManifests` has already run. A manifest of an earlier run is collected too; the overview takes the newest per variant, as it already does for a variant's description.
- **The overview puts the report on its variant**: `OverviewVariant` gets `reports`, the `REPORT` entries of the variant's newest `VARIANT_AGGREGATED` manifest; empty when there is none. An aggregated manifest of a variant without builds is not shown. The SPL list `documentation` no longer holds these reports.
- **The package is not released yet.** This item is built and tested with `sphinx-needs-trace` installed as editable from its clone. The extra in `pyproject.toml`, the lock file and the full `pypeline run` from the lock file are done after the package's first release, as the last step. Done on 2026-11-29 with `sphinx-needs-trace` 0.1.0: the extra is `sphinx-needs-trace>=0.1,<1`, and the package is also in the `dev` group so the step test runs in the gate.

## What users see

- **New report scope `VARIANT_AGGREGATED`** in `ReportScope`, with `ReportData.has_variant_aggregated_scope`. Breaking: no, a value is added; a template that branches on the three existing scopes is not affected. UAT: no, covered by tests. Why nothing existing does it: `VARIANT` means one build, `SPL` means the whole product line. Approved by the human (2026-11-29)
- **New pipeline step `BuildVariantAggregatedReports`** (`yanga_core.steps.build_variant_aggregated_reports`), with the configuration keys `source_dir` and `root_doc`. Breaking: no. UAT: no, covered by the UAT of the SPLedY item that uses it. Why nothing existing does it: `SphinxBuildReport` builds one report in the SPL report folder. Approved by the human (2026-11-29)
- **New optional extra `yanga-core[trace]`**, which installs `sphinx-needs-trace`. Breaking: no. UAT: no. Why nothing existing does it: yanga-core has no dependency that merges trace items. Approved by the human (2026-11-29)
- **New field `reports` on each variant in the overview data** (`overview.variants[].reports`). Breaking: no, a field is added; existing templates render as before. UAT: no. Why nothing existing does it: a variant in the overview data has only builds. Approved by the human (2026-11-29)
- **New paths in `SPLPaths`** for the aggregated folder and its report folder of a variant. Breaking: no. UAT: no. Why nothing existing does it: the paths of a variant are per build. Approved by the human (2026-11-29)
- **New domain terms** in `docs/explanation/concepts.md`: trace item, component report, variant report, variant aggregated report, SPL report, SPL overview. Breaking: no. UAT: no, they are words. Why nothing existing does it: the report kinds are not defined anywhere. Approved by the human (2026-11-29)
- **Docs**: the design decision "Report kinds" in `docs/explanation/design-decisions.md`, and a section on the variant aggregated report in `docs/how-to/spl-report.md`. Breaking: no. UAT: no. Approved by the human (2026-11-29)

## Out of scope

Rendering findings, totals or a graph (the package does that); the pages of the report (the project writes them); a place for the report in yanga's kickstart template; reading builds from anywhere but the build folder; numbers of the aggregated report on the overview; changing how a variant build writes its manifest.

## Acceptance criteria

- [x] `ReportScope` has `VARIANT_AGGREGATED`, and a `ReportData` with that scope has the variant name as its title. Check: a unit test.
- [x] For a build folder with two builds of one variant that each have a `needs.json`, the step writes the merged file, a report config with scope `VARIANT_AGGREGATED`, the variant name and one entry tagged `trace-items` that points to the merged file, and runs Sphinx on the configured source folder with the configured `root_doc`. Check: a test that runs the step on a small Sphinx project.
- [x] Two build types of one platform are two builds, named `<platform>/<build type>`, in the merged data. Check: a unit test on the build names.
- [x] A build without `needs.json` is left out; when no build has one, or the extra is not installed, the step still builds the report, with no `trace-items` entry, and logs why. Check: unit tests for both cases.
- [x] The step writes `variants/<variant>/aggregated/publish_manifest.json` with scope `VARIANT_AGGREGATED`, the variant and one `REPORT` entry that links `<root_doc>.html` relative to the build folder, and registers the manifest. Check: a unit test.
- [x] The step builds a report for every variant that has a collected `VARIANT` manifest and for no other, and fails with a message that names the build when a platform is called `aggregated`. Check: unit tests.
- [x] The report folder holds no page of an earlier run. Check: a unit test that puts a stale file there first.
- [x] `create_overview` puts the report entries of the newest `VARIANT_AGGREGATED` manifest of a variant into that variant's `reports`; a variant without one has an empty list; such entries are not in `documentation`. Check: unit tests on `create_overview`.
- [x] `SphinxBuildReport` behaves as before. Check: its existing tests pass unchanged.
- [x] The docs have the design decision "Report kinds", the six domain terms, and the how-to section with a pipeline example and a `conf.py` example that reads the scope and the `trace-items` entry. Check: the docs build of the gate, and a read of the three pages in the review.
- [x] `sphinx-needs-trace` is the extra `trace` in `pyproject.toml` and in the lock file, and `pypeline run` passes from the lock file. Check: both files and the gate's exit code. Done after the first release of the package.

## Plan

1. `domain/reports.py`: the scope and `has_variant_aggregated_scope`; the title. Check: unit tests.
2. `domain/spl_paths.py`: the aggregated folder and its report folder for a variant. Check: unit tests.
3. `steps/sphinx_build_report.py`: move the Sphinx run and the link fix into one function; the step calls it. Check: the existing tests of the step.
4. `steps/build_variant_aggregated_reports.py`: find the builds of each variant in the collected manifests, name them, find each `needs.json`. Check: unit tests.
5. The same step: the merge through the package's function, the report config with the tagged entry, the Sphinx run, the manifest. Check: the step test on a small Sphinx project, with the package installed as editable.
6. `steps/render_spl_overview.py`: `reports` on the variant. Check: unit tests.
7. Docs: design decision, domain terms, how-to. Check: the docs build.
8. After the release of `sphinx-needs-trace`: the extra, the lock file, the full gate.

For the builder to settle in code: the names of the two new `SPLPaths` members; where the small Sphinx project of the step test lives; how the step test gets `sphinx-needs` (it comes with the package).

## Handoff

- **Intent**: yanga-core builds the variant aggregated report itself: the scope `VARIANT_AGGREGATED`, the step `BuildVariantAggregatedReports`, its publish manifest, and `reports` on each variant in the overview data. A project needs no pipeline code of its own for it.
- **Verified, and how**: all eleven acceptance criteria. The full gate `pypeline run` exits 0 from the lock file, with `sphinx-needs-trace` 0.1.0 from PyPI: 294 tests passed, none skipped, pre-commit and the docs build in the same run. `jarvis floor-guard` on the branch exits 0. The tests are in `tests/test_build_variant_aggregated_reports.py` (step, build names, `needs.json` lookup), `tests/test_spl_report_steps.py` (overview), `tests/test_generate_report_config.py` (scope) and `tests/test_spl_paths.py` (folders). Nine review rounds by fresh reviewers.
- **State**: Done. One local commit on `feat/ycore-006-variant-aggregated-report`, not pushed.
- **Next step**: the human reviews and pushes the branch.
- **Known problems**:
  - A merged `variants/<variant>/aggregated/needs.json` of an earlier run stays on disk when a later run merges nothing. Nothing reads it then.
  - No test runs the `conf.py` of the how-to as it is written (project root, page switch, `files("trace-items")`); the step test uses `source_dir: docs`. The documented form was run by hand.
- **What a project changes to use the step**: see `docs/how-to/spl-report.md`, section "Variant aggregated report".
