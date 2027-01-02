# Roadmap

Slices are cut so that the team can take over as early as possible (principle 2). Each slice is one or more
OpenSpec changes. "Done when" is what has to be true before the next slice starts.

```
  0    repo foundation               --+
  0.5  project docs                    |  built in a session with the owner
  0.6  API contract + traceability     |
  1    the EM works (1a-1e)          --+
  ---------------------------------------  from here the agent-works team builds it
  2    the OM joins
  3    phase + project docs in the UI
  4    metrics + dashboard
  5    watcher framework + GitHub watcher
  6    inbox polish, retention
  7    second role from a starter (bug triage)
  8    starter catalog + guided init
  9    starter add / new / upstream updates
  10   packaging and first public release
  11   move this instance to continuous mode
```

**Every sub-slice ends with a try-out by the owner** (D102). Its pull request says how to try it (commands, what to
look at), and the next sub-slice starts only after the owner has tried it and said so.

A second harness adapter (Codex) is not on the roadmap. Principle 3 still holds: everything harness-specific sits
behind the adapter interface (architecture section 6), so a second adapter can be added when someone needs one.

## 0. Repo foundation

Change `add-repo-foundation`: Nix devShell, `just`, checks, hooks, CI, ADRs 0000-0002, repo docs, ruleset on `main`.

Done when: PR merged, `check` required on `main`, change archived.

## 0.5. Project docs

This folder. Done when: the owner has reviewed it and a fresh session can start slice 1 from `status.md` alone.

## 0.6. API contract and traceability tooling

Set up before any route exists (D103, D106):

- the schemas as the single source, the OpenAPI document generated from them and committed, a semver check in
  `just check` and CI that compares it with `main` (a breaking change needs a major bump, any change at least a
  minor one, D69), and `docs/api-changelog.md`;
- `just trace-check` (D106), and a uniform destination tag on every decision in decisions.md
  (`→ spec:<capability> (<slice>)`, `→ ADR`, `→ principle`, `→ process`);
- the reviewer agent's brief for comparing a change with its decisions and specs.

Done when: both checks run in CI; the semver check fails on a seeded breaking change without a version bump, and
`trace-check` fails on a seeded decision without a destination.

## 1. The EM works

The smallest agent-works that one named agent, the Engineering Manager, can run this project on (D101). Each
vertical is built whole; verticals the EM alone does not need wait for slice 2. Five changes, in this order:

- **1a. Service, store and CLI basics**: instance discovery (cwd, worktrees, `AW_INSTANCE`, `AW_AGENT`), the service
  process, SQLite store and migrations, `aw home|whoami|help`, output modes, errors and hints, the inbox (list,
  read, done), threads with `send` and `reply`, the audit table (D98), the live-update stream, the project pointers
  in `aw home` (D105). Product ADRs: Python
  + SQLite, one service per instance, one CLI, HTTP over a unix socket.
  Try it: start the service by hand, send a message as `@em` from one shell, read and answer it as the owner from
  another, and watch the stream.
- **1b. Decisions and status**: `aw post decision`, `aw decision list|show|answer|withdraw`, `aw status`.
  Try it: as `@em`, ask the owner a decision; answer it; set and read status.
- **1c. Runner and Claude Code adapter**: the wake loop, session policy (one long session, role in the system
  prompt, compaction at natural breaks D94-D96, connectors off D97), the files memory provider, optional budget,
  systemd user units, `aw team start|stop|restart|wake`. ADRs: runner per named agent, harness adapters.
  Try it: start `@em` as a service, send it a message, see it wake, answer and go idle.
- **1d. Starter UI**: served by the service; inbox, threads with reply, decisions, the EM's status; live updates;
  `aw open` and the owner's browser sign-in (D59); the project header with links (D105).
  Try it: sign in once, then talk to `@em` and answer its decisions only in the browser.
- **1e. Process repo and first instance**: `.agent-works/` layout, team prompt, the EM role starter, process log
  format; a basic, flags-only `aw init` and `aw core checkout|use` (D70, D71, D74), used to set up this repo's own
  instance (`aw init --core-worktree-of . --brief docs/project/README.md --status docs/project/status.md`). ADR:
  core vs starters, nested process repo.
  Try it: init this repo, and from then on work with `@em` only through the UI.

Done when: the EM runs on this repo as a systemd service, the owner talks to it only through the UI, and the EM has
planned slice 2 as an OpenSpec change.

## 2. The OM joins

The Operations Manager role and a team prompt for two agents, and the verticals that wait for it: to-dos, updates,
scheduled messages (D39, D40), `aw-sub` with the Claude Code hook and sub-agent status from the stream (D80, D99),
and the near-miss table (D79). Until this slice, sub-agents are told by their prompt not to use `aw` (D15).

## 3. Phase and project docs

`aw phase`, phase in the UI, and the project-docs layout of this folder as a starter, linked from the UI.

## 4. Metrics and dashboard

Metrics as time series (D100), metric definitions as starters, `aw metrics`, a dashboard view. The extension
contract is settled before this slice, since metrics are the first extensions. The OM curates the first metrics
(for example,
decisions waiting on the owner, time to answer, PRs merged, CI failures).

## 5. Watchers

The watcher framework and process, and a GitHub watcher (new issues, failed CI on PRs, review comments) routing
events to named agents.

## 6. Inbox polish, retention

Important items, filters, the retention policy and pruning.

## 7. Second role from a starter

A Bug Triage role starter, added to this instance by the OM. Proves that a role can be added while the team runs.

## 8. Starter catalog and guided init

The basic `aw init` exists since 1e. This slice adds the starter catalog (more roles, project-docs layouts,
watchers, UI variants) as `aw init` options, and the guided home view of an uninitialised directory that walks
through the flags.

## 9. Starter add, new, updates

`aw starter add`, `aw new <role|watcher|metric>`, and offering upstream starter changes as diffs against
`starters.lock`.

## 10. Packaging and first public release

PyPI package `agent-works` with the `aw` command, install docs for others, a versioning and release process.

## 11. Continuous mode

The OM moves this instance from project to continuous mode: watchers on, roles adjusted, phase `continuous`.
