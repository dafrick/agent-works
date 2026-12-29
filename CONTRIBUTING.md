# Contributing

This guide is for anyone who changes this repo, person or agent. It holds only what the code, `just help` and the
[ADRs](docs/adrs/) don't say. What agent-works is: [README.md](README.md).

## How a change is made

1. **Propose.** Every change to behaviour, an interface or the repo's rules starts as an OpenSpec change in
   `openspec/changes/<name>/`: `proposal.md`, `design.md`, spec changes and `tasks.md` (ADR 0001). Fixes that
   change no behaviour need none.
2. **Decide.** A decision that reaches beyond the change gets an ADR (ADR 0000); decisions inside the change go in
   its `design.md`.
3. **Review.** The change is reviewed before work starts. Every review, of a change or a pull request, checks it
   against the Accepted ADRs that apply to the changed files (`just adr-list <path>`), and every finding cites the
   rule it relies on.
4. **Apply.** The pull requests that implement the change tick its tasks (`- [x]`) as they do them; a change may
   take several. `just check` must pass. The last task is left for the archive pull request.
5. **Archive.** A pull request of its own ticks the last task and runs `openspec archive <change> --yes`, which
   moves the change to `openspec/changes/archive/` and folds its spec changes into `openspec/specs/`. Do not mix
   it with other work.

OpenSpec is the only planning tool; do not add others.

## Development environment

Everything runs in one Nix environment, the same one CI uses (ADR 0002); `flake.nix` says what it holds. You need
only Nix with flakes enabled.

1. Clone the repo.
2. Run `nix develop -c just setup` once per clone. It installs the Python and OpenSpec dependencies and the git
   hooks.
3. Work inside `nix develop`, or run `direnv allow` once if you use direnv with `use flake`.

Installing the tools by hand may work, but only the devShell is supported.

## Commands

Every task is a `just` recipe. Run `just help` to list them; run `just` from the repo root.

| Recipe | Does |
|---|---|
| `just help` | lists every recipe (also the default) |
| `just setup` | installs dependencies and the git hooks |
| `just fmt` / `just fmt-check` | formats the Python code / checks its formatting |
| `just lint` | lints the Python code |
| `just type-check` | type-checks the Python code |
| `just test` | runs the tests |
| `just spec-check` | validates OpenSpec changes and specs (strict) |
| `just adr-new "<title>"` | starts a new ADR |
| `just adr-list [path] [--verbose]` | lists ADRs, or those that apply to a path |
| `just adr-check` | checks every ADR |
| `just secrets-check` | scans the git history for secrets |
| `just actions-check` | lints the GitHub workflows |
| `just check` | runs every check above, stopping at the first failure |

Before each commit the hooks run the fast checks; before each push they run `just check`. Never skip them
(`--no-verify`, `LEFTHOOK=0`).

**Test locally, not in CI.** See `just check` pass before every push, including to draft pull requests. When CI
fails on something that passed locally, treat it as a bug (an environment difference or a flaky test), not
something to rerun until green.

## CI

`.github/workflows/ci.yml` runs one job, `check`, on every pull request and every push to `main`: it enters the
devShell and runs `just setup` and `just check`. Put new commands in a recipe, never in a workflow. Pin every action
to a full commit SHA with its version in a comment; to find the commit of a release tag, run
`gh api repos/<owner>/<repo>/git/ref/tags/<tag>` (for an annotated tag, follow it to the commit). Give a job only
the permissions it needs.

To reproduce a failure, run the failing recipe at the same commit, for example `nix develop -c just test`. If it
passes, check that your tree is clean and rebase on `origin/main`, since CI tests the merge with `main`.

## Architecture decision records

What gets a record, its format and its statuses are in ADR 0000 in [`docs/adrs/`](docs/adrs/). `just adr-new
"<title>"` starts one; `just adr-list <path>` shows which records apply to a file; `just adr-check` checks them all.

## Conventions

- **Writing:** plain words, short sentences, no jargon and no filler. This holds for docs, specs, ADRs, UI text
  and error messages. Docs hold only what the code and `just help` don't already say.
- **Commit messages:** plain, describing what changed and why. No AI attribution lines.
- **Signed commits:** not required for outside contributors.
- **Security:** no secrets in the repo, logs or test data. Report vulnerabilities privately, as
  [SECURITY.md](SECURITY.md) explains.
