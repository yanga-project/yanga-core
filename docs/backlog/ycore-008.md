---
status: Done (2026-12-17)
priority: Low
related: [SPLED-019]
---

# [YCORE-008] Name the generated feature page Variant Feature Selection

## Summary

As a reader of a variant report, I want the page that lists the features of the variant to be called "Variant Feature Selection", so that the report uses the same word as the configuration, where a variant has a `feature_selection`.

## Description

`KConfigGen` writes a report page with the resolved KConfig symbols of the variant. Its title is "Variant Feature Configuration". The title is a fixed text in the step; a project cannot change it.

Everywhere else the word is "selection": a variant declares a `feature_selection:` block, and the file it names holds the features the variant selects. "Configuration" on this one page is a second name for the same thing.

A project that checks the title of the page, for example in a test over the built report, must change the text when it takes this version.

## What exists

- [kconfig_gen.py](../../src/yanga_core/steps/kconfig_gen.py): the title, in the function that builds the page (line 52).

## Scope decisions

- **The commit is not marked as a breaking change**: no `!` after the type and no `BREAKING CHANGE` footer. Reason: python-semantic-release would make a major release from it. The changes listed under What users see as breaking are released in a minor version and named in the commit subject.
- **Only the title changes.** The file name of the page, its sections and its table stay as they are. Reason: links to the page keep working.

## What users see

- **The generated feature page is titled "Variant Feature Selection".** Breaking for a project that checks the old title; the only known one is spledy, which changes its report test in SPLED-019. UAT: no, a test covers it. Why nothing existing does it: the title is fixed in the step. Approved by the human (2026-12-17)

## Plan

1. `kconfig_gen.py`: the title. `tests/test_kconfig_gen.py`: a test that the written page starts with the new title. Check: the test.
2. A search for "Variant Feature Configuration" over `src/` and `docs/`. Check: no hit.
3. Gate: `pypeline run`.

## Acceptance criteria

- [x] The page `KConfigGen` writes has the title "Variant Feature Selection". Check: a test of the step that reads the title of the written page.
- [x] No text in `src/` or `docs/` calls this page "Variant Feature Configuration". Check: a search over both folders.
