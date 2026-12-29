# Proposal

## Why

agent-works will be built mostly by agents, its own team included (principle 2), and it is public. Before slice 1
starts, the repo needs the ground rules that make that safe: one reproducible environment, checks that block bad
changes locally and in CI, a place for decisions that outlive a single change, and docs that tell people and
agents how to work here.

## What Changes

- A Nix flake devShell with every tool the repo needs, so nothing has to be installed on the host.
- `just` as the single entry point for every repo task, with `just help` listing them.
- `just check`: formatting, lint, type check, tests, OpenSpec validation and the ADR check. Git hooks run the fast
  checks before each commit and the full check before each push.
- CI that runs the same `just check` in the same devShell on every pull request and on `main`.
- Architecture decision records in `docs/adrs/`, with a template and a tool to create, list and check them.
- The first ADRs, for repository decisions only:
  - 0000: record architecture decisions as ADRs;
  - 0001: plan and record every change with OpenSpec;
  - 0002: one Nix environment for local work and CI, driven through `just`, with blocking checks.
- `README.md`, `AGENTS.md` (with `CLAUDE.md` pointing to it), `CONTRIBUTING.md` and `SECURITY.md`.

Out of scope: any agent-works behaviour (slice 1), ADRs for product decisions (they come with slice 1), releases
and packaging.

## Capabilities

### New Capabilities

- `dev-environment`: one pinned environment for local work and CI, and `just` as the single entry point for tasks.
- `repo-checks`: what `just check` covers, and where it runs (hooks, CI) and blocks.
- `adr-records`: the format, life cycle and tooling of architecture decision records.

### Modified Capabilities

None.

## Impact

- New files only: `flake.nix`, `flake.lock`, `justfile`, `lefthook.yml`, `pyproject.toml`,
  `.github/workflows/ci.yml`, `docs/adrs/`, the ADR tool and its tests, and the repo docs.
- Contributors need Nix (with flakes) and nothing else.
- Requiring the CI check on `main` needs a repository ruleset, which needs an admin grant from the owner.
