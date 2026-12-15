# Progress

## Status
- T00 (project foundation) is merged once this file is on `main`. Next task: T01 (project scaffold).

## Done
- Repository created. README, CLAUDE.md and .gitignore added.
- Class diagram and run sequence diagram in `docs/diagrams/`.
- Architecture, assumptions, specification, task list and code style drafted and reviewed.

## Decisions from review
- Demand data format is unknown. Several formats are supported with auto-detect and a preview (see ASSUMPTIONS B5).
- Results: summary on screen, Excel download with the detail (see ASSUMPTIONS F1).
- Fig. 21(a) layout is an approximation because the paper gives no detail (see ASSUMPTIONS F2).
- Python style follows your `screen.cpp` habits, translated to Python (see CODE_STYLE.md).
- The cohort-level `CommunitySizingOptimiser` (T24) is included, after the core engine (see ASSUMPTIONS F3).

## Working method
- One branch per task, always created from an up-to-date `main`.
- One pull request per task, merged with a rebase merge so history stays in a straight line.
- Tests and lint must pass before merging. The next task starts only after the merge.

## Assumptions
See `ASSUMPTIONS.md` for the full list with reasons.

## Open questions
- Format of the community's demand data, once it is collected.

## Blocked
- Nothing.
