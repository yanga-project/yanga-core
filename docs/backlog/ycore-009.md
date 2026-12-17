---
status: Done (2026-12-17)
priority: Medium
related: [YANGA-020]
---

# [YCORE-009] Header files in a component's sources are kept apart from the compiled sources

## Summary

As the author of a component, I want to list its header files under `sources` next to its C files, so that a build system can document the headers while it compiles, mocks and analyses only the C files.

## Description

A component lists its files under `sources`. The resolved component passes them on in `sources` and `own_sources`, and every consumer treats each entry as a file to compile: the build, the mock generator, the static analysis and the pytest library.

A build system that wants a page per header for the reports has no place to get the headers from. If a header is listed under `sources` today, every consumer handles it as a C file.

## What exists

- [components.py](../../src/yanga_core/domain/components.py): the resolved `Component` with `sources` and `own_sources`.
- [component_resolver.py](../../src/yanga_core/domain/component_resolver.py): locates the configured sources and adds those of the integrated components (around line 136).

## Scope decisions

- **The commit is not marked as a breaking change**: no `!` after the type and no `BREAKING CHANGE` footer. Reason: python-semantic-release would make a major release from it. The changes listed under What users see as breaking are released in a minor version and named in the commit subject.
- **Headers are listed under `sources`, no new key.** A file ending in `.h`, `.hh`, `.hpp` or `.hxx` is a header. Reason: the same as spl-core's `spl_add_source`, which takes a header since spl-core 10.2.0, so a project moving between the two lists files the same way. Rejected: a separate `headers` key in the configuration.
- **The resolved component has a new field `header_sources`** with the located headers of the component, and `own_header_sources` without those of the integrated components, as for the C files. `sources` and `own_sources` keep only the files to compile. Reason: every current consumer reads `sources` and stays correct without a change. Rejected: one list that each consumer filters, which needs a filter in every consumer.
- **A component with only headers counts as a component without sources**, as today for a component with none: consumers that check `sources` see an empty list.

## What users see

- **A component may list header files under `sources`.** New, nothing breaks: a configuration that lists no header resolves as before. UAT: no, a test covers it; yanga's YANGA-020 is the first user. Why nothing existing does it: no field of the resolved component holds headers. Approved by the human (2026-12-17)
- **New fields `header_sources` and `own_header_sources` on the resolved component.** New public API, nothing breaks. UAT: no. Why: consumers need the headers without the compiled files. Approved by the human (2026-12-17)

## Plan

1. `components.py`: the two fields, with a comment each. `component_resolver.py`: split the located sources by suffix into the compiled sources and the headers, for the own and the integrated files. Check: parametrized test in `tests/test_component_resolver.py` with a `.c`, a `.h` and a `.hpp`, and an integration component that integrates a component with a header.
2. `docs/`: the header suffixes in the description of `sources`. Check: the docs build.
3. Gate: `pypeline run`.

## Acceptance criteria

- [x] A component with `a.c` and `a.h` under `sources` resolves to `sources` with `a.c` only and `header_sources` with `a.h` only. Check: test.
- [x] A component with only `a.h` resolves to empty `sources`. Check: test.
- [x] An integration component has the headers of the components it integrates in `header_sources`, and only its own in `own_header_sources`. Check: test.
- [x] The documentation of `sources` names the header suffixes. Check: the docs build.
