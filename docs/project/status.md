# Status

Updated: 2027-01-01. Keep this file short: where things stand and what to do next. Details belong in PRs, issues,
specs and the other files here (principle 7).

## Phase

**Kickoff.** Slice 0 and slice 0.5 (this folder) are written and in review. Slice 1 is next.

## In flight

- Slice 0, repo foundation: PR [#1](https://github.com/dafrick/agent-works/pull/1) (change `add-repo-foundation`),
  open. After it merges, archive the change in its own PR.
- Slice 0.5, project docs: this folder, PR [#2](https://github.com/dafrick/agent-works/pull/2), open, stacked on #1.
- Decisions ([decisions.md](decisions.md)): D1-D56 and D70-D84 are decided; D57-D69 (the service API) are proposed,
  pending the owner's review of [api.md](api.md).

## Next

1. The owner reviews [api.md](api.md) and settles D57-D69.
2. Merge #1, then #2; archive `add-repo-foundation`.
3. A fresh session implements slice 1 ([roadmap.md](roadmap.md)), starting with change **1a (service, store and
   CLI)**: explore and propose it from [architecture.md](architecture.md), [concepts.md](concepts.md),
   [cli.md](cli.md), [api.md](api.md), [decisions.md](decisions.md) and the open questions marked "for slice 1" in
   [open.md](open.md). Write the product ADRs listed for 1a in the same change.
4. Plan 1b and 1c once 1a's interfaces are fixed; they can be built in parallel. 1d follows.

## How a new session picks this up

Read `AGENTS.md`, then this file, then the documents it points to. Don't rely on any conversation that came before:
everything that was decided is in this folder, the ADRs and the specs.
