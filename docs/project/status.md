# Status

Updated: 2026-12-29. Keep this file short: where things stand and what to do next. Details belong in PRs, issues,
specs and the other files here (principle 7).

## Phase

**Kickoff.** Slice 0 is in review, slice 0.5 (this folder) is written. Slice 1 is next.

## In flight

- Slice 0, repo foundation: PR [#1](https://github.com/dafrick/agent-works/pull/1) (change `add-repo-foundation`).
  After it merges, archive the change in its own PR.
- Slice 0.5, project docs: this folder, in its own PR, stacked on #1.

## Next

1. Merge #1, then this folder's PR; archive `add-repo-foundation`.
2. Start slice 1 ([roadmap.md](roadmap.md)): explore and propose change **1a (service, store and CLI)** first,
   from [architecture.md](architecture.md), [concepts.md](concepts.md), [decisions.md](decisions.md) and the open
   questions marked "for slice 1" in [open.md](open.md). Write the product ADRs listed for 1a in the same change.
3. Plan 1b and 1c once 1a's interfaces are fixed; they can be built in parallel.

## How a new session picks this up

Read `AGENTS.md`, then this file, then the documents it points to. Don't rely on any conversation that came before:
everything that was decided is in this folder, the ADRs and the specs.
