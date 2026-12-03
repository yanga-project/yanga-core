---
status: Open
priority: Medium
blocked_by: [KSPL-001]
---

# [YCORE-011] KConfigGen writes the feature selection for Rust

## Summary

As a backend that builds Rust components (yanga's CMake generator), I want `KConfigGen` to write the variant's feature selection for Rust next to `autoconf.h`, so that a Rust component reads the same selection as a C component.

## Description

`KConfigGen` (`src/yanga_core/steps/kconfig_gen.py`) writes the variant's selection as `autoconf.h`, `autoconf.json` and `autoconf.md` into `<variant build folder>/kconfig/`, with kspl's writers, and registers the folder as an include artifact. Rust code cannot use `autoconf.h`. kspl gets two writers for Rust in KSPL-001: a Rust source file with constants (`autoconf.rs`) and a file with the compiler flags (`--cfg` for each selected symbol, `--check-cfg` for every symbol).

## What exists

- [src/yanga_core/steps/kconfig_gen.py](../../src/yanga_core/steps/kconfig_gen.py): the step, its outputs and the `Artifact` it registers.
- [src/yanga_core/domain/artifact.py](../../src/yanga_core/domain/artifact.py): how a step hands files to later steps.
- kspl's `src/kspl/generate.py` and KSPL-001.

## Scope decisions

- **`KConfigGen` writes the two Rust files only when the project asks for it,** with a setting on the step in the pipeline config, off by default; they go next to `autoconf.h`. Reason: projects without Rust must not get Rust files (decided by the human on 2026-12-03). Rejected: writing them on every run.
- **The backend finds the two files through an artifact, as it finds the include folder today.** Reason: an artifact is yanga-core's contract between steps; no backend reads a fixed path.

## Out of scope

- Passing the flags to Cargo or `rustc`: the backend does that (YANGA-024).

## Acceptance criteria

- [ ] With the setting on, the variant's `kconfig/` folder holds `autoconf.rs` and the flag file next to `autoconf.h`; with it off (the default), it holds neither: a test of the step.
- [ ] A later step finds both files through the registered artifact without knowing the folder: a test.
- [ ] A variant without a KConfig file still skips the step, as today: the existing test passes.

## Questions

- What are the artifact labels for the two Rust files (today the folder is labelled `include` and `public`)?
