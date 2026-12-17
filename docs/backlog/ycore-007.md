---
status: Done (2026-12-16)
priority: Low
related: [YANGA-019]
---

# [YCORE-007] Report tag vocabulary names the levels integration and container

## Summary

As someone who writes a report generator or a report page, I want the documented tag vocabulary to name the level `integration` next to `container`, so that I set and read the tags the generators really use.

## Description

yanga-core documents the tags that generators put on report entries. It is a convention in the docs, not an enum. The docs name the levels `component`, `container`, `variant` and `overall`, and say that `container` covers both containers (components with `subcomponents`) and integration components (components with `integrates`).

The CMake generators now use two tags. `integration` is on the entries of an integration component and on the results merged over all integrations. `container` is only on a container's own entries, its documentation, and on no merged entry: a container gets no merged results. The docs still describe the old convention, so a reader who follows them writes a report page that finds no integration results.

## What exists

- [docs/reference/domain-model.md](../reference/domain-model.md): the vocabulary, in the list after "The generators set the tags" (the bullet "Level").
- [docs/explanation/design-decisions.md](../explanation/design-decisions.md): the decision on report entry tags. Its section "Why" lists the levels "one container" and "all containers merged", and its section "The shape" repeats the vocabulary with the sentence on what `container` covers.
- [docs/explanation/design-decisions.md](../explanation/design-decisions.md), section "Container and Integration Components": says what the two kinds are. It says nothing about report levels and needs no change.

## Scope decisions

- **Both level tags are documented: `integration` and `container`** (2026-12-16, decided by the human). `integration` covers the entries of an integration component and the results merged over all integrations. `container` covers only a container's own entries. Rejected: `integration` alone, because a container may declare documentation and that entry needs a level.
- **Documentation only.** The vocabulary is a convention; yanga-core has no code that names a level tag, so no code and no test changes.
- **The commit is a `docs` commit** and releases nothing.
- **Out of scope:** the backlog items that record the old convention (they are history), and any enum or check of the tags.

## What users see

- **The documented tag vocabulary names the level `integration`, and `container` covers only containers.** Breaking: no, yanga-core's behaviour does not change. UAT: no. Why nothing existing does it: the docs state the convention the generators used before. Approved by the human (2026-12-16)

## Acceptance criteria

- [x] The vocabulary in `docs/reference/domain-model.md` lists the levels `component`, `container`, `integration`, `variant` and `overall`, says that `integration` covers integration components and that `container` covers a container's own entries, and says that `merged` is for a merge over several components or integrations. Check: reading the bullet "Level".
- [x] The decision on report entry tags in `docs/explanation/design-decisions.md` states the same vocabulary, and its section "Why" names no level "all containers merged". Check: a search of the file for "all containers" finds nothing, and the two files state the same levels.
- [x] No page in `docs/explanation/` or `docs/reference/` says that `container` covers integration components. Check: a search for "integration components (" next to `container` in both folders.
- [x] `pypeline run` passes. Check: its exit code.

## Plan

1. `docs/reference/domain-model.md`: the bullet "Level". Check: the first criterion.
2. `docs/explanation/design-decisions.md`: the sections "Why" and "The shape" of the decision on report entry tags. Check: the second and third criterion.
3. `git add -A`, then `pypeline run`. Check: its exit code.
