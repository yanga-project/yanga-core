# Design Decisions

Key architectural decisions that shaped yanga-core.

## Two-Package Split

yanga-core was extracted from the monolithic `yanga` package to separate build-system-agnostic SPL framework code from CMake-specific implementation. The result is a clean two-package architecture:

| Package | Contents |
|---------|----------|
| **yanga-core** | Domain model, pipeline orchestration, built-in steps, CLI commands |
| **yanga** | CMake generators, CMake build steps, CMake-specific commands |

This separation allows other build backends (Ninja, Make, Bazel, etc.) to build on yanga-core without inheriting CMake dependencies.

## Default Steps Ship with yanga-core

Built-in pipeline steps (`KConfigGen`, `WestInstall`, `PoksInstall`, `GenerateReportConfig`) are part of yanga-core rather than a separate package. The rationale:

- **Feature models** (`KConfigGen`) are a foundational SPL concept — users expect feature model support out of the box
- **Dependency acquisition** (`WestInstall`, `PoksInstall`) is a build prerequisite, not an optional plugin
- **Report configuration** (`GenerateReportConfig`) operates purely on domain types with no build-system dependency
- These steps are stable and tightly bound to `ExecutionContext`, which lives in yanga-core

A separate `yanga-steps` package was considered and rejected — it would add distribution complexity without meaningful benefit.

## Feature Models as First-Class

Feature models are handled through `KConfigGen` rather than as a generic `ConfigFile` with type `"kconfig"`. While the `ConfigFile` mechanism works well for tool configuration (west manifests, toolchain files), feature models deserve special treatment because:

- They determine the **variant space** — the set of valid product configurations
- They produce **build-wide artifacts** (`autoconf.h`) consumed by every component
- They generate **feature documentation** as part of the SPL's engineering output
- The `kspl` library provides rich domain types beyond simple file-path resolution

## Artifact as Generic Inter-Step Contract

The `Artifact` dataclass replaced build-system-specific mechanisms (like `IncludeDirectoriesProvider`) for communicating step outputs. Benefits:

- **Labels** (`include`, `public`, `source`) provide semantic meaning without coupling to a specific build system
- **Consumer scoping** (`consumers` field) supports both global artifacts and component-specific ones
- **Uniform querying** via `filter_artifacts()`, `with_label()`, `for_consumer()`

## SPLPaths Convention

The directory layout convention (`<build_dir>/variants/<variant>/<platform>/<build_type>/`) is owned by yanga-core's `SPLPaths`, not by build backends. This ensures that any code needing component build paths (e.g., `GenerateReportConfig`) can resolve them without importing build-system-specific code.

## ConfigFile Mechanism

The `configs` mechanism with well-known `id` strings decouples components from step implementations:

- A component declares `id: "autosar"` — it doesn't know which step handles it
- A step declares it handles `id: "autosar"` — it doesn't know which components use it
- Discovery happens at runtime via `collect_configs_by_id()`

This is the same pattern used for `west`, `poks`, and `toolchain` configurations.

## Configuration Provenance

Every config element parsed from a `yanga.yaml` carries a `location` (file, line, column). This serves two user-facing needs:

- **Correct cache invalidation.** Scoped dependency fragments (`scoop`, `poks`, `west`) can be declared in any `yanga.yaml` — root, variant, platform, or variant-platform. A step's `get_inputs()` reads each collected fragment's `location.file`, so editing a dependency in *any* of those files re-runs the step instead of serving a stale toolchain.
- **Pinpointed errors.** A malformed value reports `file:line:column` (e.g. `platform.yaml:3:5: Field "level" ...`), so the user finds their typo without searching the tree.

How it is filled, end to end:

1. A position-preserving YAML loader stamps each mapping with its position as a Python **attribute** on the dict, never a key. Using an attribute keeps free-form passthrough payloads (a `content:` blob forwarded verbatim to another parser) byte-clean.
2. `ConfigElement` is the base for every locatable element. In `__pre_deserialize__` it lifts that attribute into a `location` key so mashumaro fills the field itself — doing all the nested/list/alias matching natively, no hand-written tree walk to drift out of sync.
3. The `location` field is `kw_only` (so subclasses keep mandatory positional fields), `compare=False` (so equal elements from different files still dedup when fragments merge), and stripped on export (so serialized config never carries provenance).

Error localization uses a small per-parse **stack** of locations (a `ContextVar` for thread-safety under the parallel slurp), used only for messages — it never touches the `location` data. Each element pushes on entry and pops on successful construction, so the stack top is always the element currently being built. A single "deepest element seen" slot is *not* enough: when a parent's scalar field fails after a nested child already parsed, the slot still points at the innocent child, whereas the stack has popped the child and correctly names the parent.

`location` is reserved, and the name could collide in two independent ways — both are guarded, not just documented:

- **A user writes `location:` as a yaml key.** The field's wire key is aliased to `_yanga_location`, so the loader injects provenance under that internal key and a user's `location:` becomes an ignored unknown key rather than being routed into the provenance field. (The Python field is still named `location`, so `obj.location` is unchanged.)
- **A developer declares a `location:` field on a `ConfigElement` subclass.** An `__init_subclass__` check raises `TypeError` at definition time, so the shadowing surfaces immediately for whoever edits the config schema — a comment on the base field would never be seen there.

## Lazy Component Resolution

A component's paths (its root, its sources, its include directories) are resolved at
**consumption time** during build-system generation, not at config-load (slurp) time.
The component set a generator sees is the **declared** components plus any
**registered** by an earlier step at run time.

### Why not resolve at slurp

The slurper runs once, before the pipeline, while the `ExecutionContext` is built. If
it resolves and validates the whole component graph there, two real cases become
impossible:

- **External components.** A component whose root lives inside a fetched dependency
  has no resolvable path until the install step runs, because that path is only
  published (as an `ExternalProject` on the data registry) by `WestInstall` during the
  install phase, which is after the slurp. Resolving it earlier is a chicken-and-egg:
  the install step needs the context the slurp produces. The eager slurp is also why
  such components have to hardcode `.yanga/ext/...`, which bakes in both the workspace
  layout and the install layout and breaks the moment either changes.
- **Generated components.** A code generator may emit a component (a generated RTE,
  per-feature components) that did not exist when the slurper read the files.

Include resolution makes this worse, not better. Because include directories are
derived from `component.path` and inherited transitively through `required_components`,
a single late-bound component poisons the eager walk for itself and for every
component that depends on it. So lazy resolution is the prerequisite; external and
generated components ride on it. (The previous split, sources resolved lazily but
include directories resolved eagerly at slurp, was the inconsistency that pointed
here.)

### The shape

- **Two types.** The declared `Component` produced by the slurper holds only the
  declaration: a root spec (in-tree path, or `external: <project>` plus a path
  relative to the resolved project), sources/test/docs as strings,
  private/public include directories unresolved, and `required_components` as written.
  It is immutable with respect to resolution. A separate `ResolvedComponent`, produced
  by the resolver, carries the absolute root, the located source files, and the
  resolved include-directory list. Resolution is a pure function of the declared set
  plus the execution context, so it can be re-run (per variant/platform, or after a
  late registration) without mutating any half-resolved object.
- **A dedicated `ComponentResolver`,** not an extension of `ComponentAnalyzer`. The
  transitive include walk needs the *full* component set and the resolver needs the
  data registry (for external roots and registered components), neither of which the
  per-subset, `SPLPaths`-only `ComponentAnalyzer` has. Keeping resolution in one place
  leaves `ComponentAnalyzer` a thin analysis helper over already-resolved components.
- **Component set = declared + registered.** A step may publish a `Component` to the
  data registry, the same way `WestInstall` publishes an `ExternalProject`; the
  resolver reads the union. Generated components are declared-shaped records
  contributed late.

### The resolver

To resolve one component you need all of them: a component's resolved include path is
its own private includes plus the transitively inherited public includes of everything
in its `required_components` closure. So `ComponentResolver` is a stateful object built
once per build with the **full** set (declared plus registered), indexed by name and
alias, not a free function over a single component.

`resolve(name)` resolves the component's root (in-tree under the project, or
`ExternalProject.path` from the registry for an external one), locates its sources
against that root, and computes its include directories via the transitive
`required_components` walk. It fails fast on an unknown component, a missing external
project, or a dependency cycle.

Two memo layers, both keyed by name, keep it from re-doing work: a resolved-component
cache so each component is resolved once no matter how many generators ask, and a
public-include cache so a diamond in the dependency graph walks each node once. The
memoization is sound because resolution is a pure function of the set and the context,
and the set is frozen for the resolver's lifetime. The resolver is created per build
(one variant, platform, context), and the lifecycle contract closes component
registration before the build phase, so the set never changes between `resolve` calls;
a new context yields a fresh resolver and a fresh cache. This in-memory memo is distinct
from the incremental-build cache, which is `get_inputs()` folding in the resolved
external roots and registered-component identity.

This is the existing `IncludeDirectoriesResolver` generalized: it already owns the full
set, walks `required_components` transitively, detects cycles, and caches per node. The
change is to run it at consumption instead of slurp, extend root resolution to the
registry (external) case, add source location, and emit an immutable `ResolvedComponent`
rather than mutating `Component.include_dirs`.

### Consequences

- **Validation moves with resolution.** The slurp keeps only cheap local checks
  (duplicate name/alias). Required-component existence, cycle detection, missing
  external project, and missing source files move to the resolve pass, so they tolerate
  members produced earlier in the same run.
- **Cache correctness.** A resolved external root carries the dependency's revision and
  a registered component is a run-time input, so the generation step's `get_inputs()`
  must fold both in, or an incremental build serves a stale tree.
- **Lifecycle contract.** External roots require the install phase to have run before
  any resolve call; generated components must be registered no later than the
  generation phase, which the build phase then treats as final. The existing
  install → gen → build ordering already satisfies this.
- **Backward compatibility.** In-tree components with a relative path resolve exactly
  as before, only later. The one observable change is that graph errors surface during
  generation instead of at load.

This is staged: (A) move path and include resolution off the slurp into the resolver,
behaviour-preserving except error timing; (B) add the `external:` root spec; (C) allow
components to be registered at run time. This decision records the end state; each
stage lands behind its own plan.

## Platform-Scoped Pipeline

A platform may declare its own `pipeline`, which replaces the project pipeline for that
platform. Nothing else in the configuration scopes a pipeline.

### Why

The project pipeline runs for every platform. That holds as long as every platform is built
the same way: install tools, generate the KConfig header, configure and build through
CMake. A Zephyr platform breaks it. Zephyr solves KConfig itself, so `KConfigGen` must not
run, and the build stage is a west workspace plus `west build` rather than CMake. Without a
scoped pipeline those steps land in the one project pipeline and every step grows a guard
on the platform name: variability moves out of the declarative configuration into Python
conditionals, and the project pipeline stops reading as a statement of how any platform
builds.

### Why the platform, not the variant

A variant states *what* is built: components, feature selection, configs. A platform states
*how*: toolchain, build types, targets, and already a scoped `generators` list. A pipeline is
"how". The Zephyr case confirms it: the pipeline changes for every variant that targets
Zephyr and for no variant in particular. A variant-scoped pipeline would force a
`DiscoZephyr` variant that clones Disco's component list only to carry a different pipeline.

The cases that look like they want a variant pipeline resolve elsewhere. Per-product delivery
steps (signing, packaging) are one shared step parameterised through the variant's
`configs`. A variant needing an extra generation stage is really a component needing it, and
steps already see the selected component set. A composite product built from several
variants is the SPL scope, which the project pipeline run without a variant already is. An
inherited product with a legacy build differs in build driver and toolchain, which is a
platform. The one case that does not resolve, a variant that must never run a step, is not
known to occur; if it does, the same field on `VariantConfig` with a fixed whole-field
precedence is the shape, not a merge.

### Why replace, not layer

Layering needs an anchor vocabulary the moment a platform wants a step in the middle
("after KConfigGen"), plus precedence rules and an answer for a renamed or absent anchor.
That is a merge algorithm, out of proportion to the need. Replacement was only expensive
because it duplicated the shared steps, and `include:` removes that: a platform pipeline is a
full, flat list whose bulk is included from shared fragments, and position in the list is the
anchor.

The alternative of one project pipeline with a per-step platform filter was rejected: it
turns the project pipeline into the union of every backend's steps, it puts the Zephyr steps
in the root file instead of next to the Zephyr board configuration, and the filter key would
have to live on pypeline's step entry, which stays domain-neutral.

### The shape

- `PlatformConfig.pipeline: PipelineConfig | None`, the same type as the project field.
- The slurper expands a platform pipeline the way it expands the project one, eagerly at
  load: `include:` paths are resolved through `SPLPaths.locate_artifact` with the declaring
  `yanga.yaml` as the first anchor, then pypeline's `assemble_pipeline` splices the fragments.
- The run command asks the slurper for the pipeline of the selected platform: the platform's
  own if set, else the project's. No platform selected means the project pipeline.
- `--print` lists the project pipeline and each platform's own pipeline. It does not compute
  an effective pipeline per platform; the output mirrors the configuration.

### Consequences

- A step meant for every platform, such as `GenerateReportConfig`, lives in a shared fragment
  that each platform pipeline includes, not in "the" pipeline. This is the discipline
  `include:` was introduced for.
- A broken `include:` in one platform's pipeline fails every run, the same way a duplicate
  component in an unrelated `yanga.yaml` already does. Errors surface at load rather than on
  the first run of that platform.
- A top-level `pipeline:` inside `platforms/<name>/yanga.yaml` is a second *project*
  pipeline, not a platform one, and is now an error naming every file that declares one.
  It used to be resolved by a first-wins rule, which the parallel slurp made a coin toss.
  Only the `pipeline` field under a `platforms:` entry is platform-scoped.
- Nothing changes for platforms that declare no pipeline, and nothing changes in the GUI,
  which only calls the run command.

## Feature Models and Selections

**Decision:** a variant's `features_selection_file: <path>` is replaced, without alias, by
typed blocks: `feature_model:` (file, description, pipeline) on the project and on a
platform, and `feature_selection:` (file, description) on a variant, on a platform, and on a
variant's per-platform entry. `UserRequest` gains `platform_name` and an `extra` dict; the
execution context carries the product model, and each step reads the selection files it serves.

### Why

A product built on a platform with its own configuration system, Zephyr being the case at
hand, has two feature models: the product's KConfig and the platform's Kconfig root. They
describe different things and are edited with different tools, so they stay separate. A
model is opened alone; there is no merged model.

Each model has its own selection files. The product model has one per variant. The platform
model has the platform's own file, which acts as the defaults, and optionally one per variant
that differs from those defaults. A selection file belongs to exactly one model and never
assigns symbols of the other.

Which files are read is decided by the step that serves the model, not by a command or the
slurper: `KConfigGen` serves the product and reads the variant's product selection; an
editor for the platform model reads the platform's defaults and the variant's file for that
platform on top, and saves to the latter. The context carries the configuration as declared,
the product model at the top and the platform's inside `platform`, so every step can find
what it needs without a pre-computed answer that fits only one of them.

### Why a block, not a path

Opening a model may need work first: publishing a variable, configuring Zephyr for a board.
That work differs per model and per project, so the model declares its own `pipeline:`,
setup steps first and the step that opens the editor at the end, and yanga will run it
without knowing the tool. A `description` lets the command name the models it offers. A
bare path cannot carry either.

### Why `UserRequest` grows instead of a second request type

A features request is one more thing the user asks for, like a build target. A parallel
request class would leave one of two slots empty on every context and make each step ask
which command it runs under. The SPL coordinates the user can select, variant, platform,
component, target and build type, are fields; flags that belong to one tool go in `extra`,
and the step that owns them parses the ones it knows into its own dataclass, the same way
step configuration is parsed today.

### Consequences

- Old configurations fail at load with a message naming the variant and the new key. Unknown
  keys are otherwise ignored, so without that check the selection would be dropped silently.
- `KConfigGen` resolves the variant's selection file itself and is otherwise unchanged; the
  editor step and the command that runs a model's pipeline are separate changes.
- The `yanga info` output follows the configuration, so its variants and platforms show the
  new blocks and no longer show `features_selection_file`.

## The Editor Saves Only Into Declared Selection Files

**Decision:** the feature model editor saves into the selection file declared for the request: the
variant's `feature_selection`, or the variant's `platforms.<platform>.feature_selection`. If that
declaration is missing, the step fails and names it. There is no default path and no file found on
disk.

### Why

Code generation reads only declared selection files; `KConfigGen` resolves the variant's
`feature_selection` and nothing else. A selection saved anywhere else would be edited and then
silently ignored by the build.

### Consequences

- One request, one file. `KConfigEdit` runs kconfiglib's own editor on the model with that file in
  `KCONFIG_CONFIG`, so the editor loads and saves it the way it does when a user runs it by hand.
- A platform's own `feature_selection:` is a build input, not something the editor writes, and
  `--platform` without a variant is an error. A platform model may need its framework's tooling to
  open at all: Zephyr's Kconfig tree uses its own kconfiglib fork and an environment computed
  during a CMake configure of an application, so the editor is a build target of a variant's build.
  Such a platform declares that tool in its `feature_model:` pipeline instead of `KConfigEdit`, and
  whatever writes the selection file back is part of that pipeline too.
- Editing uses kconfiglib's editors directly; kspl is only the cross-variant viewer.

## Container and Integration Components

**Decision:** grouping components and testing them together are two concepts. A component that lists
`subcomponents` is a container: selecting it selects it and all its subcomponents, recursively. A
component that lists `integrates` is an integration component: it compiles the sources of the
components it integrates again, without selecting them. The `ComponentResolver` handles both, so
every consumer receives the expanded selection and the integration component's full source and
include lists.

### Why

The two goals pull the selection in opposite directions. A container exists so a variant can select
several components with one name instead of repeating all their names: it changes what is built. An integration test exists to compile
several components together next to a test without listing their files: it must not change what is
built, add no selected component and leave every unit-test coverage untouched.

One concept for both was tried first: a container with tests that compiles its subcomponents again.
It fails on the case it was meant for. A variant selects its components, and a test platform adds an
integration test over the same components, so they are selected twice. The container also selects
components the variant does not, which changes the variant's unit tests and coverage.

### Containers

- Each subcomponent builds exactly as if it were selected directly. The container has no `sources`,
  `include_directories` or `testing` of its own; a build backend gives it only targets that build
  its subcomponents.
- A component selected twice, directly and through a container or through two containers, is an
  error naming both ways. Silently merging the two selections would hide which one counts.
- Requiring a container gives the public include directories of all its subcomponents.

### Integration components

- Its resolved `sources` are its own plus the productive sources of every integrated component; a
  container stands for all its subcomponents.
- Its include directories add each integrated component's resolved include directories, private
  ones and source folders included, because compiling their sources needs them. All its files
  compile with that union.
- A build backend builds it as a component with sources and tests. Its objects are its own, so its
  coverage stays separate from the integrated components' unit tests.
- A backend that links several selected components into one executable, such as a variant test,
  leaves integration components out: their objects are second copies of the integrated components
  and would define their symbols twice. The resolved `Component` keeps the names in `integrates`
  for that.
- A consumer that must not see the integrated files twice, such as static analysis, reads
  `own_sources`: the sources the component declares itself.

### Entries by alias

A `subcomponents` or `integrates` entry is a name or an alias, resolved like `required_components`.
The selected component with that alias wins (the platform's choice); a container listing it by alias
does not select it again. Otherwise the one declared component carrying the alias is used. An alias
shared by several declared components, none of them selected, is an error that lists the candidates.

### Consequences

- Selection errors (duplicates, container cycles, ambiguous aliases, a container with its own
  sources) surface when the resolver is created, not at load; an integration cycle surfaces when
  the components are resolved.
- A resolved container exposes `is_container` and its resolved `subcomponents`.

## Tagged Report Entries

**Decision:** every entry registered for a report (`ReportRelevantFiles`) carries a set of tags,
free strings set by the generator that registers it. The report data offers the entries by tag;
the project's report template decides the structure by filtering on tags. yanga-core defines no
list of chapters, scopes or groups.

### Why

A variant report holds entries at several levels: one component, one container, one integration,
all components merged, all integrations merged, the variant test, and everything merged. Each new
way to group them (platform components, external components) would add a value to a closed list in
yanga-core and a change in every consumer of that list. The report layout also differs between
projects: one reads by level, another by kind of result.

Tags keep yanga-core closed for change and open for extension. A generator adds a tag; a template
uses it. Neither needs a new yanga-core release.

A closed list of scopes was considered first. It grew from four to six values in one discussion,
and each value combined two facts (for example "all components" is "component" and "merged").
Tags state the facts one by one, and a template combines them.

### The shape

- `ReportRelevantFiles` gets `tags: list[str]`, empty by default. The `file_type` stays: it tells
  the renderer how to include a file (a page or HTML copied as is), which is not a question of
  structure.
- The report data selects entries by tag: `ReportData.entries(*tags)` returns the entries that
  carry all given tags and `ReportData.untagged_entries()` the entries without tags, in
  registration order within each component and within the variant entries, components in report
  order, then the variant entries. The template-facing `SphinxReportConfig.files(*tags)` and
  `SphinxReportConfig.untagged()` return the toctree lines of those entries.
- Generators set tags from a documented vocabulary. Level: `component`, `container`,
  `integration`, `variant`, `overall`, plus `merged` for a merge over several components or
  integrations. `integration` covers integration components (with `integrates`) and the results
  merged over all integrations. `container` covers only a container's own entries (its
  documentation). A container (with `subcomponents`) gets no merged results, so no merged entry
  carries `container`. The component report data names both lists. Kind: `docs`, `sources`,
  `test`, `coverage`, `static-analysis`, `configuration`. Name: the component's name on its own
  entries. The vocabulary is a convention in the docs, not an enum.

### Consequences

- The structure of a report lives only in the project's template; two projects can lay out the
  same entries differently.
- The tags a generator sets are part of its contract: renaming one breaks the templates that use
  it, the same as renaming a field.
- A tag that no entry carries gives an empty selection without an error. A template should skip
  empty groups, and a check can warn about a tag in the template that no entry carries.
- A tag that needs data the resolver does not keep (whether the platform selected a component)
  can only be set once yanga-core keeps that data.

## Report Kinds

**Decision:** the content alone decides which report it goes into: the smallest thing it is true
for. How the content is made (written, generated, rendered from a template) does not matter.
Content true for one variant over all its builds goes into a new report, the variant aggregated
report, with its own scope `VARIANT_AGGREGATED`.

### Why

Before, yanga-core knew three scopes: component, variant (one build) and SPL. A statement such as
"this variant is fully traced" is true only over all builds of the variant. A platform without
tests reports every specification as untested, although another platform tests it. No scope fits
this content, and no step read more than one build of a variant.

### The shape

- Five outputs, by what the content is true for:
  - component report: one component in one build;
  - variant report: one build (one variant, one platform, one build type);
  - variant aggregated report: one variant over all its builds;
  - SPL report: the whole product line, including content that collects data from several variants;
  - SPL overview: the entry page of one SPL run, with links to all other reports. It only groups
    the manifests (by variant and build) and computes nothing across them.
- `ReportScope` has a fourth value, `VARIANT_AGGREGATED`, and `ReportData.has_variant_aggregated_scope`.
  The title of such a report is the variant name.
- The report lives in `variants/<variant>/aggregated/`, with the report itself in `reports` below
  it. A platform cannot be named `aggregated`, because the folder sits beside the platform folders.
- The step `BuildVariantAggregatedReports` builds one report for each variant that has a collected
  build manifest. It has no list of variants.
- The builds of a variant are keyed by platform, or by `<platform>/<build type>` when the manifest
  has a build type. A build without a platform is named by its build type, or `default` when it
  has neither. The `needs.json` of a build is the file beside the page of the first `REPORT`
  entry of its manifest. A build without that file is left out.
- The step merges the trace items with `sphinx-needs-trace` and writes the merged file as an entry
  of the report data with the tag `trace-items`. The project's `conf.py` finds it with
  `report_data.entries("trace-items")`. yanga-core does not read the `needs.json` format.
- The step writes a publish manifest with scope `VARIANT_AGGREGATED` to
  `variants/<variant>/aggregated/publish_manifest.json` and registers it. The overview puts the
  `REPORT` entries of the newest such manifest of a variant into `variants[].reports`.

### Rejected alternatives

- A page in the SPL report. It mixes build results of one variant into content true for the whole
  product line.
- A plain HTML page from a Jinja template, like the overview. It needs tables and styling by hand,
  and it looks different from the Sphinx reports.
- A section on the SPL overview. The overview is a navigation page. A graph and long tables do not
  fit there.
- A list of variants in the step configuration. It would repeat the list the collected manifests
  already give.
- The merge code in yanga-core. yanga-core has no other use for the file formats of sphinx-needs.

### Consequences

- The publish run does one more Sphinx build per variant.
- The report is a kind, not a traceability page. Other content about one variant over all its
  builds becomes more pages in it.
- A platform cannot be named `aggregated`, and neither can the build type of a build without a
  platform. The step fails and names the build.
- Two builds of one variant cannot have the same name. The step fails and names the variant and
  the build name.
- A `needs.json` that cannot be read ends the step with a message that names the file.
- Without the extra `yanga-core[trace]`, or when no build wrote a `needs.json`, the report is built
  without trace items and the step logs why.
- The report folder is emptied before each run, so no page of an earlier run is published.
