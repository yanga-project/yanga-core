# Domain Model

yanga-core's domain model represents the key entities of a Software Product Line.

## Components

A `Component` is the basic building block of a product. It represents a self-contained unit with sources, include directories, tests, and documentation.

### ComponentConfig (YAML)

Defined in `yanga.yaml`:

| Field | Type | Description |
|-------|------|-------------|
| `name` | `str` | Component name (required) |
| `description` | `str` | Human-readable description |
| `sources` | `list[str]` | Source file paths (relative to component location); a file ending in `.h`, `.hh`, `.hpp` or `.hxx` is a header, kept apart in `header_sources` |
| `include_directories` | `list[IncludeDirectory]` | Include paths with `PUBLIC`/`PRIVATE` scope |
| `required_components` | `list[str]` | Dependencies on other components |
| `integrates` | `list[str]` | Components whose sources this component compiles again (by name, alias or container); they are not selected |
| `testing` | `list[TestingBlockConfig]` | Tests, one block per framework (`framework`, `sources`, `mockup_sources`, `config`) |
| `docs` | `DocsConfiguration` | Documentation sources |
| `alias` | `str` | Alternative name for referencing this component |
| `path` | `str` | Override component root directory (relative to project root) |
| `subcomponents` | `list[str]` | Components grouped under this container (by name or alias) |

### Component (Runtime)

The runtime `Component` object resolves all paths and provides:

- `name`, `path` — resolved component identity and location
- `sources` — resolved source file paths
- `own_sources`: the resolved sources the component declares itself, without the integrated ones
- `header_sources`: the resolved header files listed under `sources`; they are not in `sources`, so a component with only headers has empty `sources`
- `own_header_sources`: the resolved header files the component declares itself, without the integrated ones
- `include_dirs` — resolved `IncludeDirectory` list
- `testing`: `list[TestingBlock]`, the testing blocks with resolved paths
- `test_sources`: the resolved sources of all testing blocks
- `is_testable(framework=None)`: whether any block, or the one of `framework`, has sources
- `docs` — `DocsConfiguration` with resolved doc sources
- `external`: the name of the external project the component comes from, or `None`
- `is_subcomponent` — whether this component is nested under another
- `is_container` — whether this component groups subcomponents
- `integrates`: the names of the components an integration component compiles again, a container replaced by its subcomponents; empty otherwise

### Include Directories

```yaml
include_directories:
  - path: "include"
    scope: PUBLIC     # exposed to dependent components
  - path: "src"
    scope: PRIVATE    # only for this component's compilation
```

Transitive resolution: when component A requires component B, A inherits B's `PUBLIC` include directories. `IncludeDirectoriesResolver` handles this transitively and detects circular dependencies.

## Variants

A `VariantConfig` defines a product configuration:

| Field | Type | Description |
|-------|------|-------------|
| `name` | `str` | Variant name (required) |
| `description` | `str` | Human-readable description |
| `components` | `list[str]` | Component names included in this variant |
| `feature_selection` | `FeatureSelectionConfig` | Selection for the product feature model |
| `configs` | `list[ConfigFile]` | Variant-level config entries |
| `platforms` | `dict[str, VariantPlatformsConfig]` | Platform-specific overrides |
| `testing` | `list[TestingBlockConfig]` | Tests of the whole variant, one block per framework; paths next to the variant's file, then in the project root |

A `VariantPlatformsConfig` entry adds `components`, `configs` and a `feature_selection` for that platform's feature model.

### Platform Overrides

Per-platform overrides add components and configs when building for a specific platform:

```yaml
variants:
  - name: MyProduct
    components: [main]
    platforms:
      arm_target:
        components: [hal_arm]
        configs:
          - id: west
            content: {...}
```

## Platforms

A `PlatformConfig` defines a target environment:

| Field | Type | Description |
|-------|------|-------------|
| `name` | `str` | Platform name (required) |
| `description` | `str` | Human-readable description |
| `generators` | `list[GenericPipelineConfig]` | Build system generators for this platform |
| `pipeline` | `PipelineConfig` | Pipeline run for this platform instead of the project one |
| `feature_model` | `FeatureModelConfig` | The platform's own feature model, used instead of the project one |
| `feature_selection` | `FeatureSelectionConfig` | The platform's defaults for its feature model |
| `build_types` | `list[str]` | Allowed build types (e.g., `Debug`, `Release`) |
| `build_targets` | `list[str]` | Available build targets |
| `configs` | `list[ConfigFile]` | Platform-level config entries |
| `components` | `list[str]` | Platform-specific components |

## Feature Models

A `FeatureModelConfig` names a KConfig root; a `FeatureSelectionConfig` names one file of symbol values for one model:

| Field | Type | Description |
|-------|------|-------------|
| `file` | `str` | KConfig root (model) or selection file; looked up next to the declaring file, then in the project root |
| `description` | `str` | Shown when the user picks a model to edit |
| `pipeline` | `PipelineConfig` | Model only: steps that prepare the model for editing; `include:` resolved at load; not run by any command yet |

The project declares the product model as a top-level `feature_model:`; a platform may declare its own. The execution context carries the product model as `feature_model` and the platform's as part of `platform`; each step reads the model and selection files it serves. See [Configuration](configuration.md#feature-models-and-selections).

## SPLPaths

`SPLPaths` resolves all file system paths for a build context:

| Property | Value |
|----------|-------|
| `project_root_dir` | Project root |
| `build_dir` | `<project_root>/.yanga/build` or `<project_root>/build` |
| `variant_build_dir` | `<build_dir>/variants/<variant>/<platform>/<build_type>` |
| `spl_build_dir` | `<build_dir>/spl` |
| `spl_report_dir` | `<spl_build_dir>/reports` |
| `external_dependencies_dir` | `<project_root>/.yanga/ext` or `<build_dir>/ext` |

Methods:
- `locate_artifact(name, search_paths)` — find a file by name across variant, project, and platform directories
- `get_component_build_dir(component_name)` — returns `<variant_build_dir>/<component_name>`
- `get_variant_aggregated_dir(variant_name)`: returns `<build_dir>/variants/<variant_name>/aggregated`
- `get_variant_aggregated_report_dir(variant_name)`: returns the `reports` folder below it

## Artifact

An `Artifact` represents a build output published to `data_registry` for inter-step communication:

```python
@dataclass
class Artifact:
    path: Path                           # file or directory
    provider: str                        # step that produced this
    consumers: list[str] | None = None   # None = global; list = restricted
    labels: list[str] | None = None      # semantic labels
```

Well-known labels:

| Label | Meaning |
|-------|---------|
| `include` | Path is an include directory |
| `public` | Re-export to dependent components |
| `private` | Visible only to declared consumers |
| `source` | Contains generated source files |

Filtering utilities:

- `with_label(label)` — predicate matching artifacts with a specific label
- `for_consumer(name)` — predicate matching artifacts available to a consumer
- `filter_artifacts(*predicates)` — compose predicates to filter artifact lists
- `collect_directories()` — extract unique directory paths from artifacts

## ExecutionContext

The central runtime object passed to all pipeline steps:

| Property | Type | Description |
|----------|------|-------------|
| `project_root_dir` | `Path` | Project root directory |
| `user_request` | `UserRequest` | What the user asked to build |
| `variant_name` | `str` | Selected variant |
| `platform` | `PlatformConfig` | Selected platform |
| `variant` | `VariantConfig` | Selected variant config |
| `components` | `list[Component]` | Resolved components for this variant+platform |
| `spl_paths` | `SPLPaths` | Path resolver |
| `variant_feature_selection_file` | `Path` or `None` | The variant's product selection file, resolved; `None` when not declared |
| `variant_platform_feature_selection_file` | `Path` or `None` | The variant's selection file for the selected platform's feature model; `None` when not declared |
| `data_registry` | inherited | Inter-step data bus |

### UserRequest

```python
@dataclass(frozen=True)
class UserRequest:
    scope: UserRequestScope      # VARIANT or COMPONENT
    variant_name: str
    component_name: str | None
    target: UserRequestTarget | str
    build_type: str | None
```

`UserRequestTarget` values: `NONE`, `ALL`, `BUILD`, `COMPILE`, `CLEAN`, `TEST`, `COVERAGE`, `MOCKUP`, `LINT`, `DOCS`, `REPORT`, `RESULTS`.

## GeneratedFile

Utilities for writing generated files:

- `GeneratedFileIf` (abstract) — defines `path`, `to_string()`, `to_file()`
- `GeneratedFile` — concrete implementation wrapping a string content

## Reports

Report data types for documentation pipelines:

- `ReportRelevantFiles` — files contributed by steps/generators for report inclusion
- `FeaturesReportRelevantFile` — KConfig features JSON file reference
- `ComponentReportData` — aggregated report data for a single component. `path` is the component path relative to the project root, with `/` as separator. `subcomponents` names the subcomponents of a container and is empty for any other component. `integrates` names the components an integration component integrates and is empty for any other component.
- `VariantReportData` — aggregated report data for a variant
- `ReportData` — complete report configuration written as `report_config.json`

`ReportData.scope` is a `ReportScope`: `COMPONENT`, `VARIANT` (one build), `VARIANT_AGGREGATED` (one variant over all its builds) or `SPL`. Each has a property such as `has_variant_aggregated_scope`, and the templates branch on them.

`ReportRelevantFileType` categories: `DOCS`, `SOURCES`, `TEST_RESULT`, `LINT_RESULT`, `COVERAGE_RESULT`, `OTHER`, `HTML`.

Each `ReportRelevantFiles` entry has `tags`, a list of free strings, empty by default. The tags place the entry in the report; the `file_type` only says how to include it. `ReportData` selects entries by tag:

- `entries(*tags)` returns the entries that carry all given tags, and an empty list when none does.
- `untagged_entries()` returns the entries without tags.

Both keep this order: the components in `components` order, each with its entries in registration order, then the variant entries.

The generators set the tags. They follow this vocabulary, a convention and not an enum:

- Level: `component`, `container`, `integration`, `variant`, `overall`, plus `merged` for a merge over several components or integrations. `integration` covers integration components (`integrates`) and the results merged over all integrations. `container` covers only a container's own entries (its documentation). A container (`subcomponents`) gets no merged results, so no merged entry carries `container`.
- Kind: `docs`, `sources`, `test`, `coverage`, `static-analysis`, `configuration`.
- Name: the component name, on the component's own entries.

yanga-core tags the entries it registers itself: `KConfigGen` registers the feature documentation with `variant` and `configuration`.

## Publish manifest

`PublishManifest` records what one run publishes. Next to the `commit` it carries `repository_url`, set by `get_repository_url(project_root_dir)` in `yanga_core.steps.write_publish_manifest`. The function reads the `origin` remote and returns its HTTPS form (`git@host:org/repo.git` becomes `https://host/org/repo`), without credentials. It returns `None` without git, without `origin`, or for a remote with no HTTPS form. The SPL overview passes the SPL manifest's `repository_url` to its template as `overview.repository_url`.

The manifest of a variant aggregated report has the scope `VARIANT_AGGREGATED`. `BuildVariantAggregatedReports` writes it to `variants/<variant>/aggregated/publish_manifest.json` and registers it.
