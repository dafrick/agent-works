# Tasks

## 1. Environment and project (stream A)

- [x] 1.1 Add `flake.nix` with the devShell from design 1 and commit `flake.lock`; verify `nix develop -c python --version` prints 3.13 and every listed tool runs
- [x] 1.2 Add `pyproject.toml` (uv, pytest dev dependency, ruff and basedpyright config), `uv.lock`, an empty `src/agent_works/__init__.py` and a placeholder test; verify `uv run pytest` passes
- [x] 1.3 Add `package.json` and `package-lock.json` pinning `@fission-ai/openspec@2.3.0`; verify `npm ci && node_modules/.bin/openspec --version` prints 2.3.0
- [x] 1.4 Add the `justfile` with every recipe in design 3; verify `just` lists them and `just setup` run twice succeeds both times
- [x] 1.5 Add `lefthook.yml` per design 4 and `.gitignore` (`.venv/`, `node_modules/`, `__pycache__/`, `/.agent-works/`); verify a commit with a lint error is refused

## 2. ADR records and tool (stream B)

- [x] 2.1 Add `docs/adrs/template.md` per design 7
- [x] 2.2 Write `scripts/adr.py` (`new`, `list`, `check`) with tests in `scripts/tests/` covering every scenario of the `adr-records` spec; verify the tests pass
- [x] 2.3 Write ADR 0000 (record decisions as ADRs), 0001 (plan every change with OpenSpec) and 0002 (one Nix environment through `just`, blocking checks), status Accepted, author `@dafrick`; verify `scripts/adr.py check` passes and `scripts/adr.py list --verbose` shows all three

## 3. CI and docs (stream C)

- [x] 3.1 Add `.github/workflows/ci.yml` per design 5 with actions pinned by SHA; verify `actionlint` passes
- [x] 3.2 Write `README.md`, `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md` and `SECURITY.md` per design 8; verify every command they mention exists in the `justfile`

## 4. Integration

- [x] 4.1 Run `nix develop -c just check` on the integrated branch and fix what fails; verify it exits 0
- [x] 4.2 Open the pull request and verify the `check` job passes in CI
- [x] 4.3 Require the `check` job on `main` with a ruleset (admin grant from the owner); verify a pull request cannot merge while `check` fails

## Workflow follow-up

- Archive the change in its own pull request once the others are merged.
