---
status: Done (2026-12-17)
priority: High
related: [YANGA-021]
---

# [YCORE-010] KConfigGen registers its outputs also when it is skipped as up to date

## Summary

As a user of a product line, I want every `yanga run` to see the variant's features, also when the feature selection did not change since the last run, so that the reports and the steps after `KConfigGen` get the same data on every run.

## Description

pypeline runs a step only when its inputs changed. After every step, run or skipped, it calls the step's `update_execution_context()`.

`KConfigGen` registers two things in the data registry inside `run()`: the features JSON (`FeaturesReportRelevantFile`) and the feature page for the variant report (`ReportRelevantFiles`). On the second run with the same feature selection the step is skipped, so neither is registered. Only the include folder is registered in `update_execution_context()`.

The steps after `KConfigGen` then see no features on every run but the first one after a change. yanga's variant pytest tests need the JSON to write the variant's features module, and the reports read the features and the feature page from the same registry.

## What exists

- [kconfig_gen.py](../../src/yanga_core/steps/kconfig_gen.py): the two inserts in `run()`, and `update_execution_context()`, which registers only the include folder.
- pypeline's executor runs `run()` only for a step with changed inputs, and calls `update_execution_context()` for every step afterwards.

## Scope decisions

- **Both registrations move from `run()` into `update_execution_context()`.** Reason: it is the hook pypeline calls on every run; other yanga-core steps register their outputs there. Rejected: forcing `KConfigGen` to run every time, which rewrites the header and rebuilds every source that includes it.
- **They are registered only when the step has a KConfig model**, as today: without one, `run()` writes no files, and nothing is registered.
- **The commit is not marked as a breaking change**: no `!` after the type and no `BREAKING CHANGE` footer. Reason: python-semantic-release would make a major release from it.

## What users see

- **The features and the feature page are registered on every run, not only on the first one after a change.** A bug fix, nothing breaks: a run after a change registers the same as before. UAT: no, a test covers it; yanga's YANGA-021 is the first user that needs it. Why nothing existing does it: the registration is in `run()`. Approved by the human (2026-12-17)

## Plan

1. `kconfig_gen.py`: move the two inserts into `update_execution_context()`, behind the same check for a KConfig model. Check: tests in `tests/test_kconfig_gen.py` that call `update_execution_context()` without `run()` on a step whose outputs exist and find both entries in the registry, and that a project without a KConfig model registers neither.
2. Gate: `pypeline run`.

## Acceptance criteria

- [x] After `update_execution_context()` alone, as on a skipped run, the registry holds the features JSON and the feature page. Check: test.
- [x] After `run()` followed by `update_execution_context()`, each is registered once. Check: test.
- [x] A project without a KConfig model registers neither. Check: test.
