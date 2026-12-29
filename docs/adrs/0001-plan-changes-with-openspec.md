# 0001. Plan and record every change with OpenSpec

- Status: Accepted
- Date: 2026-12-29
- Authors: @dafrick
- Scope: `**`
- Change: add-repo-foundation
- Supersedes: none
- Overrides: none
- Enforced by: `spec-check`, review

## Summary

In the context of a project built largely by agents working from written plans, facing behaviour that is easy to
lose between chat, issues and code, we decided to describe every behaviour change of agent-works as an OpenSpec
change and keep the current behaviour in OpenSpec specs, and not to plan in issues or chat nor to write specs after
the code, to achieve one agreed description that people and agents review before work starts, accepting the work
of writing specs for each change.

## Context

Most of the work on agent-works is planned and done by agents. An agent works best from a short, precise
description of what to build and how to tell it is done. People need to agree on that description before work
starts, and later need to know what the software is meant to do, not only what it does.

agent-works is also a tool that teams run, and each team changes its own process while it runs (principles 1
and 4). That process is not the same thing as how this repo is developed.

## Options considered

1. **Issues and pull request descriptions**: familiar, but scattered, not versioned with the code, and they say
   what changed, not how the whole behaves now.
2. **Free-form design documents**: flexible, but no common shape and no check that they agree.
3. **OpenSpec**: a fixed shape for each change (proposal, design, spec changes, tasks) and for specs
   (requirements with scenarios), a validator, and an archive step that folds a finished change into the specs;
   one more tool to learn.

## Decision

- Every change to agent-works that alters behaviour, an interface or the repo's rules MUST start as a change in
  `openspec/changes/` with a proposal, a design, spec changes and tasks.
- OpenSpec MUST be the only planning methodology in the repo: no other spec or agent method alongside it.
- `openspec/specs/` describes how agent-works behaves now and is the source of truth for behaviour.
- A change MUST be reviewed before work starts. When it ships, it MUST be archived, so its spec changes are folded
  into `openspec/specs/`.
- OpenSpec validation MUST pass as part of the full check.
- Small fixes that change no behaviour (typos, refactoring, dependency bumps) MAY skip the change folder.
- Decisions that outlive one change MUST become ADRs (ADR 0000); a `design.md` SHOULD link to them instead of
  repeating them.
- This record governs how agent-works itself is developed. It does not govern process changes inside an
  instance of agent-works: those are recorded in that instance's own process log, which is out of scope here.

## Consequences

- Each change has an agreed, checkable description before code is written, and agents can work from it.
- The specs say what agent-works is meant to do; tests follow their scenarios.
- Writing a proposal, design and specs adds work up front: worth it for features, too much for tiny fixes, which
  is why those are exempt.
- Changes planned in parallel can touch the same spec; whoever archives second resolves it.
- A team running agent-works is free to change its own process without an OpenSpec change in this repo.

## Links

- OpenSpec: https://github.com/Fission-AI/OpenSpec
- [ADR 0000](0000-record-architecture-decisions.md), [principles](../../principles.md), `openspec/config.yaml`.
