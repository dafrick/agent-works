# Spec Delta

## Purpose

Defines the repo's full check: what it covers, and that the same check gates commits, pushes and pull requests,
so mechanical rules are enforced by tools and not by memory.

## ADDED Requirements

### Requirement: Full check
`just check` SHALL run every repo check: formatting, lint, type check, tests, OpenSpec validation in strict mode,
the ADR check, the secrets scan and the workflow lint. It SHALL exit non-zero when any of them fails.

#### Scenario: Clean tree
- **WHEN** `just check` runs on a tree where every check passes
- **THEN** it exits 0

#### Scenario: One check fails
- **WHEN** a file is not formatted, or a test fails, or an ADR is malformed
- **THEN** `just check` exits non-zero and its output names the failing check

### Requirement: Checks run before commit and push
After setup, the clone's git hooks SHALL run the fast checks (formatting, lint, OpenSpec validation, ADR check,
secrets scan) before each commit and the full check before each push.

#### Scenario: Commit with a lint error
- **WHEN** a contributor commits a Python file with a lint error
- **THEN** the commit is refused and the lint error is shown

#### Scenario: Push with a failing test
- **WHEN** a contributor pushes a branch whose tests fail
- **THEN** the push is refused

### Requirement: CI runs the full check
CI SHALL run the full check, inside the devShell, on every pull request and every push to `main`, as one job named
`check` that a ruleset can require.

#### Scenario: Pull request
- **WHEN** a pull request is opened or updated
- **THEN** the `check` job runs `just check` and reports pass or fail on the pull request

### Requirement: Hardened workflows
CI workflows SHALL pin every third-party action to a full commit SHA, grant only read access to repository
contents unless a job needs more, and not keep checkout credentials.

#### Scenario: Unpinned action
- **WHEN** a workflow uses an action by tag or branch instead of a commit SHA
- **THEN** review rejects it, and the workflow lint flags what it can
