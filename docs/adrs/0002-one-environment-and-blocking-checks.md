# 0002. One environment through just, with blocking checks

- Status: Accepted
- Date: 2026-12-29
- Authors: @dafrick
- Scope: `**`
- Change: add-repo-foundation
- Supersedes: none
- Overrides: none
- Enforced by: `actions-check`, review

## Summary

In the context of a repo where agents write much of the code and docs, facing failures that happen only in CI or
on one machine and written rules that are forgotten, we decided on one Nix devShell for local work and CI, `just`
as the single entry point for every task, and blocking checks for every mechanical rule with review for judgment
calls, and not tools installed by hand, CI steps of their own or warnings, to achieve checks that run the same
everywhere and fail fast, accepting Nix as a requirement and checks to maintain.

## Context

When each machine and CI install tools their own way, a CI failure cannot be reproduced locally, and agents
cannot run what CI runs. A Nix devShell puts pinned tools on the path without installing anything system-wide.

Rules live in specs, ADRs and the repo docs. A rule that is only written down holds as long as everyone
remembers it. Agents follow the rules they are given, but miss some and can be wrong with confidence.

Rules come in two kinds. **Mechanical rules** can be checked by a program: formatting, lint, types, the ADR
format, no secrets in the code. **Judgment calls** depend on context: whether text is plain, whether a design fits
the ADRs. A script that tries to judge the second kind is wrong often enough that people learn to ignore it.

## Options considered

1. **Each contributor installs tools, CI installs its own**: nothing to maintain, and the drift stays.
2. **A container image as the environment**: isolated, but heavier, and the machines already run Nix.
3. **A Nix devShell for everything, CI included**: one definition of the tools; Nix becomes a requirement.

For enforcing rules:

4. **Written rules and review only**: no tooling, but slow, and misses grow with the number of changes.
5. **Scripts for every rule, judgment calls included**: fast, but false alarms teach people to ignore checks.
6. **Blocking checks for mechanical rules, review for judgment calls**: fast and repeatable where it can be,
   judgment where it must be.

## Decision

- A Nix flake with a lock file MUST define the one environment for building, checking and testing. Tools MUST
  NOT be required on the host beyond Nix.
- Every repo task MUST be a `just` recipe, and `just help` lists them. Recipes run from the repo root.
- CI MUST only run `just` recipes in the devShell; workflows MUST NOT install tools or hold test logic of their
  own.
- `just check` MUST run every check. It runs before each push in a git hook and on every pull request in CI. Fast
  checks SHOULD also run before each commit.
- A mechanical rule MUST be enforced by a deterministic check that blocks the change, using the strongest tool
  that can express it: the type checker, then a linter or formatter, then a script or test.
- Checks MUST fail or pass; they MUST NOT only warn. A failing check MUST name the file and the problem.
- A judgment call MUST NOT be enforced by a script. It is checked in review, against the Accepted ADRs that cover
  the changed files.
- An exception to a mechanical rule SHOULD be an inline suppression next to the code it covers, with a reason.
- Hooks are a convenience; CI is the gate.

## Consequences

- A failing CI job is reproduced with the same command on any machine with Nix, and agents can run it too.
- Most mistakes are caught in seconds, before review, and agents can fix them on their own.
- Reviewers spend their time on judgment calls, not formatting.
- Contributors need Nix with flakes; that is a barrier for some outside contributors.
- The full check grows; the pre-commit hook must stay fast enough that nobody turns it off.
- Each custom check is code to maintain; preferring existing tools keeps their number small.

## Links

- Nix flakes: https://nix.dev/concepts/flakes
- just: https://just.systems
- [ADR 0000](0000-record-architecture-decisions.md), [ADR 0001](0001-plan-changes-with-openspec.md), the
  `dev-environment` and `repo-checks` specs in `openspec/changes/add-repo-foundation/`.
