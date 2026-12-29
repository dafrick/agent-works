# Spec Delta

## Purpose

Gives everyone, people, agents and CI, one pinned environment for working on the repo and one entry point for
every repo task, so nothing needs to be installed on the host and tasks run the same everywhere.

## ADDED Requirements

### Requirement: One pinned environment
The repo SHALL provide a Nix devShell that contains every tool its tasks need, at versions pinned by the repo's
lock files. No repo task SHALL depend on a tool installed on the host outside that environment, other than Nix.

#### Scenario: Fresh machine
- **WHEN** a contributor with only Nix installed clones the repo and runs `nix develop -c just setup` and then
  `nix develop -c just check`
- **THEN** both commands succeed without installing anything else

#### Scenario: Same tools in CI
- **WHEN** CI runs a check
- **THEN** it runs it inside the same devShell, at the same tool versions as a local run

### Requirement: Single entry point for tasks
Every repo task SHALL be a `just` recipe run from the repo root, and running `just` with no arguments SHALL list
every recipe with its description.

#### Scenario: Discover tasks
- **WHEN** a contributor runs `just` or `just help`
- **THEN** every recipe is listed with a one-line description

### Requirement: One-time setup
The repo SHALL provide a setup recipe that installs the project's locked dependencies and the git hooks into the
clone, and running it again SHALL be safe.

#### Scenario: Setup twice
- **WHEN** a contributor runs `just setup` twice in a row
- **THEN** both runs succeed and the second changes nothing
