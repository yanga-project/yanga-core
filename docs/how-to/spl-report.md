# Generate an SPL Report

The SPL overview is one entry page for the whole product line: per variant and platform, what was built, from which commit, with links to its report and its artifacts, plus a link to the SPL documentation report. The variants are built in separate runs. Each run writes a publish manifest, and the overview is rendered from those manifests afterwards.

## Prerequisites

- Every variant build ends with `WritePublishManifest`, after the step that runs the build:

  ```yaml
  pipeline:
    build:
      - step: GenerateBuildSystemFiles
        module: yanga.cmake.steps
      - step: GenerateReportConfig
        module: yanga_core.steps.generate_report_config
      - step: ExecuteBuild
        module: yanga.cmake.steps
      - step: WritePublishManifest
        module: yanga_core.steps.write_publish_manifest
  ```

- The variants are built, for example `yanga run --variant Disco --platform gtest --target report` for each variant. A variant that was not built is not listed.
- The project root has the usual `conf.py` and `index.md`. `index.md` branches on `report_data.has_spl_scope` for the SPL documentation report.
- The project root has the overview template, `spl_overview.html.jinja` by default. See [`RenderSplOverview`](../reference/steps.md) for the data it gets.

## Pipeline configuration

Put the SPL steps in their own pypeline file, for example `spl_pypeline.yaml`:

```yaml
pipeline:
  - step: RegisterSplPaths
    description: Read the build directory settings from yanga.ini or pyproject.toml
    module: yanga_core.steps.register_spl_paths
  - step: GenerateSplReportConfig
    description: Write the report config that makes index.md render its SPL branch
    module: yanga_core.steps.generate_spl_report_config
    config:
      project_name: MySPL
  - step: SphinxBuildReport
    description: Build conf.py and index.md into .yanga/build/spl/reports
    module: yanga_core.steps.sphinx_build_report
  - step: WritePublishManifest
    description: Record the SPL documentation in .yanga/build/spl/publish_manifest.json
    module: yanga_core.steps.write_publish_manifest
  - step: CollectPublishManifests
    description: Read the manifests the variant builds left under .yanga/build/variants
    module: yanga_core.steps.collect_publish_manifests
  - step: RenderSplOverview
    description: Fill spl_overview.html.jinja and write .yanga/build/index.html
    module: yanga_core.steps.render_spl_overview
    config:
      project_name: MySPL
```

Run it with:

```bash
pypeline run --config-file spl_pypeline.yaml
```

Open `.yanga/build/index.html`. The build dir is the site root:

```
.yanga/build/
  index.html                                               <- SPL overview
  spl/reports/                                             <- SPL documentation report
  variants/<variant>/<platform>[/<build_type>]/reports/    <- variant reports
  variants/<variant>/aggregated/reports/                   <- variant aggregated report
```

## Variant aggregated report

Some statements are true only over all builds of one variant. For example, a platform without tests reports every specification as untested, although another platform tests it. The variant aggregated report is a Sphinx report about one variant over all its builds. `RenderSplOverview` lists it with the variant.

- Install the extra that merges the trace items: `pip install yanga-core[trace]`.
- Each variant build must write a `needs.json` into its report folder. Set `needs_build_json = True` in `conf.py`. A build without that file is left out of the merge.
- Add the step `BuildVariantAggregatedReports` to the SPL pipeline, between `CollectPublishManifests` and `RenderSplOverview`:

```yaml
pipeline:
  - step: RegisterSplPaths
    description: Read the build directory settings from yanga.ini or pyproject.toml
    module: yanga_core.steps.register_spl_paths
  - step: GenerateSplReportConfig
    description: Write the report config that makes index.md render its SPL branch
    module: yanga_core.steps.generate_spl_report_config
    config:
      project_name: MySPL
  - step: SphinxBuildReport
    description: Build conf.py and index.md into .yanga/build/spl/reports
    module: yanga_core.steps.sphinx_build_report
  - step: WritePublishManifest
    description: Record the SPL documentation in .yanga/build/spl/publish_manifest.json
    module: yanga_core.steps.write_publish_manifest
  - step: CollectPublishManifests
    description: Read the manifests the variant builds left under .yanga/build/variants
    module: yanga_core.steps.collect_publish_manifests
  - step: BuildVariantAggregatedReports
    description: Build one aggregated report per variant into .yanga/build/variants/<variant>/aggregated/reports
    module: yanga_core.steps.build_variant_aggregated_reports
    config:
      root_doc: aggregated/index
  - step: RenderSplOverview
    description: Fill spl_overview.html.jinja and write .yanga/build/index.html
    module: yanga_core.steps.render_spl_overview
    config:
      project_name: MySPL
```

The step runs Sphinx on the same `conf.py` as the other reports. It writes a report config with scope `VARIANT_AGGREGATED`, so `conf.py` branches on `report_data.has_variant_aggregated_scope`. The merged file is the one entry tagged `trace-items`. This `conf.py` imports it with `needimport`:

```python
from yanga_core.docs.sphinx import SphinxConfig

report_data = SphinxConfig().report_data
project = report_data.title if report_data else "Unknown"
extensions = ["sphinx_needs", "sphinx_needs_trace"]
needs_build_json = True
needs_types = [{"directive": "spec", "title": "Specification", "prefix": "S_", "color": "#FEDCD2", "style": "node"}]
needs_links = {"tests": {"incoming": "is tested by", "outgoing": "tests"}}

if report_data and report_data.has_variant_aggregated_scope:
    include_patterns = ["aggregated/**"]
    if report_data.entries("trace-items"):
        needs_import_keys = {"merged": report_data.files("trace-items")[0]}
else:
    exclude_patterns = ["aggregated/**"]
```

- **Page switch**: the aggregated report builds only the pages under `aggregated/`, and every other report leaves them out. Without the switch, the aggregated report would import trace items whose IDs the other pages also define.
- **Path of the merged file**: `files("trace-items")` returns paths that start with `/` and are relative to the project root. `needimport` reads such a path from the Sphinx source folder, so this works when `conf.py` is in the project root (`source_dir: .`, the default). For another source folder, build the path relative to the folder of `conf.py`, with `import os`: `"/" + os.path.relpath(report_data.entries("trace-items")[0].files_to_be_included[0], os.path.dirname(__file__))`.
- **Fields of the merged trace items**: the extension `sphinx_needs_trace` declares the fields `platforms` and `conflicting_fields` that the merge writes. Do not declare them in `needs_fields`: sphinx-needs warns about the duplicate, and your declaration replaces the one of the extension.

The front page of the report is the page `root_doc` names, here `aggregated/index.rst`. It imports the trace items:

```rst
Aggregated
==========

.. needimport:: merged
```

The report is built even when there are no trace items. Then the `trace-items` entry is missing, and the step logs why: the extra is not installed, or no build wrote a `needs.json`. `conf.py` then sets no key `merged`, so `needimport` logs that it could not load the file and the page shows a warning box.

In `spl_overview.html.jinja`, each variant has `reports`, a list of entries with `name` and `link`:

```jinja
{% for variant in overview.variants %}
  {% for report in variant.reports %}
    <a href="{{ report.link }}">{{ report.name }}</a>
  {% endfor %}
{% endfor %}
```

A platform cannot be named `aggregated`, because the report folder has that name. The same holds for the build type of a build without a platform. Two builds of one variant cannot have the same name. In both cases the step fails and names the build.

## How the pieces fit

1. A step that makes a file to publish registers a `PublishedFile`. `WritePublishManifest` writes the outputs that exist into `publish_manifest.json`, with links relative to the site root. Nothing is copied, so the overview links to the reports where the builds left them.
2. `RegisterSplPaths` reads the project settings once and registers the resolved `SPLPaths`; the other steps take no path configuration.
3. `GenerateSplReportConfig` and `SphinxBuildReport` render the SPL documentation report to `spl/reports/`. `WritePublishManifest` then writes the SPL manifest.
4. `CollectPublishManifests` finds all manifests on disk. A download step that runs before it (for example pypeline-semantic-release's `DownloadReleaseAssets`) restores outputs and manifests into the same layout, so the following step cannot tell a downloaded output from a local one.
5. `RenderSplOverview` renders the project's template to `index.html`.

See [Built-in Pipeline Steps](../reference/steps.md) for the configuration options of each step.
