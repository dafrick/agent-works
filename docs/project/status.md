# Status

Updated: 2027-01-01. Keep this file short: where things stand and what to do next. Details belong in PRs, issues,
specs and the other files here (principle 7).

## Phase

**Kickoff.** Slice 0 and slice 0.5 (this folder) are written and in review. Slice 0.6 (API contract tooling) is
next, then slice 1.

## In flight

- Slice 0, repo foundation: PR [#1](https://github.com/dafrick/agent-works/pull/1) (change `add-repo-foundation`),
  open. After it merges, archive the change in its own PR.
- Slice 0.5, project docs: this folder, PR [#2](https://github.com/dafrick/agent-works/pull/2), open, stacked on #1.
- Decisions ([decisions.md](decisions.md)): D1-D106 are decided.

## Next

1. **An independent review of the plan** (the owner runs it, in a fresh session, with
   [reviews/plan-review-brief.md](reviews/plan-review-brief.md)): this folder, `principles.md`, the
   ADRs and `openspec/`, read cold. It looks for contradictions between documents, decisions that are stated but
   not placed in a slice, gaps that slice 1 would hit, and anything unclear to someone who wasn't in the
   conversation. Findings are fixed here, or recorded as decisions or open questions, before #2 merges.
2. Merge #1, then #2; archive `add-repo-foundation`.
3. Slice 0.6, API contract and traceability tooling ([roadmap.md](roadmap.md), D103, D106): the schemas as the
   single source, the generated OpenAPI document, the semver check, `just trace-check`, destination tags on every
   decision, and the reviewer agent's brief.
4. A fresh session implements slice 1, "the EM works" (D101), starting with change **1a (service, store and CLI
   basics)**: explore and propose it from [architecture.md](architecture.md), [concepts.md](concepts.md),
   [cli.md](cli.md), [api.md](api.md), [decisions.md](decisions.md) and the open questions marked "for slice 1" in
   [open.md](open.md). Write the product ADRs listed for 1a in the same change.
5. Then 1b, 1c, 1d and 1e in that order. Each sub-slice's PR says how to try it, and the next starts only after the
   owner has tried it and said so (D102).

## How a new session picks this up

Read `AGENTS.md`, then this file, then the documents it points to. Don't rely on any conversation that came before:
everything that was decided is in this folder, the ADRs and the specs.
