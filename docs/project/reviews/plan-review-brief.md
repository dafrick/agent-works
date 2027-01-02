# Brief: independent review of the plan

For a reviewer who was not in the conversation that produced this plan. Read cold; trust only what is written.

## Read

`AGENTS.md`, `README.md`, `principles.md`, everything in `docs/project/` (start with `status.md`, then `vision.md`,
`concepts.md`, `architecture.md`, `cli.md`, `api.md`, `roadmap.md`, `decisions.md`, `open.md`; `research/` is
background), `docs/adrs/`, and `openspec/`.

## Look for

1. **Contradictions** between documents, or between a decision and the text that describes it (names, fields,
   commands, routes, permissions, slice numbers). Later decisions amend earlier ones; check that the amended text
   was actually changed everywhere.
2. **Decisions that are not placed**: a decision with no slice or destination, or a slice whose description leaves
   out something its decisions require.
3. **Gaps slice 1 would hit**: anything 1a-1e need that is undecided, underspecified or only implied (data model,
   identity, errors, migrations, the runner loop, the UI's sign-in, `aw init`).
4. **Risks and weak choices**: things likely to fail in practice, over-engineering for a first version, or
   security assumptions that do not hold (agents and the owner run as the same Unix user).
5. **Unclear writing**: anything a fresh implementer would have to guess.

## Report

One list, most important first. For each finding: where (file and section, or decision id), what is wrong, why it
matters, and a suggested fix. Mark each as `contradiction`, `unplaced`, `gap`, `risk` or `unclear`. Do not edit the
files; the owner decides what to change.
