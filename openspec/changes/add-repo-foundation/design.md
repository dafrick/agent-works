# Design

## Context

The repo holds only the OpenSpec scaffold, `principles.md`, a README and the license. agent-works will be written
in Python (principle 4). The owner's herdr-voice repo has a proven version of this foundation (ADRs with a checker,
`just`, lefthook, one Nix environment for local work and CI); this design follows it, scaled down to one Python
project with no modules.

## Goals / Non-Goals

**Goals:**
- Nothing to install on the host except Nix.
- The same command, `just check`, is the gate locally, in hooks and in CI.
- Agents can find the decisions that apply to a file without reading every record.

**Non-Goals:**
- Releases, packaging and versioning.
- Security scanning beyond a secrets scan (CodeQL, Scorecard and similar come later if needed).
- Docs checks (link checking, style); review covers docs for now.

## Decisions

### 1. Tools come from a Nix flake devShell

`flake.nix` pins nixpkgs and provides: Python 3.13, uv, ruff, basedpyright, just, lefthook, gitleaks, actionlint and
Node.js 22. Rejected: tools installed on the host (drifts between machines and CI), a container (heavier, and the
box already runs Nix).

OpenSpec is the exception: nixpkgs has 1.x and the repo uses 2.x. It is pinned in `package.json` and
`package-lock.json` (`@fission-ai/openspec@2.3.0`, the version that generated the skills) and installed with
`npm ci` into `node_modules/`. Recipes call `node_modules/.bin/openspec`.

### 2. Python project layout

`pyproject.toml` at the root, managed with uv: `uv.lock` committed, dev dependencies `pytest`; ruff and
basedpyright come from the devShell and are configured in `pyproject.toml`. Source lives in `src/` (empty package
`agent_works` for now, so the tools have something to check) and repo tooling in `scripts/`. Tests: `tests/` for
the package, `scripts/tests/` for the repo tooling.

basedpyright over mypy: faster, stricter defaults, one binary. ruff does both lint and format.

### 3. `just` recipes (the contract other files rely on)

| Recipe | Does |
|---|---|
| `help` (default) | lists recipes with groups and descriptions |
| `setup` | `uv sync`, `npm ci`, `lefthook install` |
| `fmt` / `fmt-check` | `ruff format` / `ruff format --check` |
| `lint` | `ruff check` |
| `type-check` | `basedpyright` |
| `test` | `uv run pytest` (both test folders) |
| `spec-check` | `openspec validate --all --strict` |
| `adr-new title` / `adr-list [path] [--verbose]` / `adr-check` | the ADR tool |
| `secrets-check` | `gitleaks git` over the history |
| `actions-check` | `actionlint` |
| `check` | all checks above, failing on the first error |

Every recipe runs from the repo root. Recipes assume the devShell; CI and hooks enter it with
`nix develop -c just <recipe>`.

### 4. Hooks with lefthook

`pre-commit`: `fmt-check`, `lint`, `adr-check`, `spec-check`, `secrets-check` (staged), in parallel.
`pre-push`: `just check`. Installed by `just setup`. Hooks are a convenience; CI is the gate.

### 5. CI: one job, the same command

`.github/workflows/ci.yml` on `pull_request` and pushes to `main`: checkout (full history, for the secrets scan),
install Nix, cache the Nix store, `nix develop -c just setup`, `nix develop -c just check`. Actions are pinned by
commit SHA, `permissions: contents: read`, `persist-credentials: false`. The job is named `check`, so a ruleset can
require it.

### 6. The ADR tool is a small Python script

`scripts/adr.py` with subcommands `new`, `list`, `check`, standard library only. It parses the fact lines and
summary of every `docs/adrs/NNNN-*.md`. `check` enforces what ADR 0000 sets out (see the `adr-records` spec).
Scope globs are matched with `**` semantics against repo-relative paths. Rejected: an off-the-shelf ADR tool
(adr-tools, log4brains): none checks our fact lines, scopes or precedence.

### 7. ADR format follows herdr-voice

Fact lines (Status, Date, Authors, Scope, Change, Supersedes, Overrides, Enforced by), a one-sentence Y-statement
summary, then Context, Options considered, Decision, Consequences, Links. RFC 2119 rule words. Authors are people.
No hand-kept index. Keeping the same format as the owner's other repo means one practice to learn.

### 8. Docs

- `README.md`: what agent-works is, status, link to principles, how to get started as a contributor.
- `AGENTS.md`: short pointers for agents (run `just help`, `just check` before pushing, `just adr-list <path>`
  before changing a file, OpenSpec for changes, no AI attribution lines). `CLAUDE.md` is `@AGENTS.md`.
- `CONTRIBUTING.md`: how a change is made (propose, decide, review, apply, archive), the environment, commands,
  CI, ADRs.
- `SECURITY.md`: how to report a vulnerability (GitHub private vulnerability reporting).

## Risks / Trade-offs

- [The ADR check is more code to maintain] → standard library only, tests next to it, kept small.
- [`npm ci` pulls OpenSpec from the network] → pinned in a lock file; CI caches nothing else from npm for now.
- [Nix is a barrier for outside contributors] → documented in CONTRIBUTING; the tools are ordinary and can be
  installed by hand, but only the devShell is supported.
- [The ruleset needs an admin grant] → the owner approves an `agentos-grant` request, or sets the ruleset by hand.

## Migration Plan

New files only. After merge, each clone runs `nix develop -c just setup` once.
