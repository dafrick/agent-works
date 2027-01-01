# Roadmap

Slices are cut so that the team can take over as early as possible (principle 2). Each slice is one or more
OpenSpec changes. "Done when" is what has to be true before the next slice starts.

```
  0    repo foundation               --+
  0.5  project docs                    |  built in a session with the owner
  1    dogfood minimum (1a-1d)       --+
  ---------------------------------------  from here the agent-works team (EM + OM) builds it
  2    phase + project docs in the UI
  3    metrics + dashboard
  4    watcher framework + GitHub watcher
  5    sub-agent status, inbox polish, retention
  6    second role from a starter (bug triage)
  7    starter catalog + guided init
  8    starter add / new / upstream updates
  9    packaging and first public release
  10   move this instance to continuous mode
```

A second harness adapter (Codex) is not on the roadmap. Principle 3 still holds: everything harness-specific sits
behind the adapter interface (architecture section 6), so a second adapter can be added when someone needs one.

## 0. Repo foundation

Change `add-repo-foundation`: Nix devShell, `just`, checks, hooks, CI, ADRs 0000-0002, repo docs, ruleset on `main`.

Done when: PR merged, `check` required on `main`, change archived.

## 0.5. Project docs

This folder. Done when: the owner has reviewed it and a fresh session can start slice 1 from `status.md` alone.

## 1. Dogfood minimum

The smallest agent-works that EM + OM can run this project on. Four changes, in this order; 1b and 1c can run in
parallel once 1a's interfaces are fixed.

- **1a. Service, store and CLI**: instance discovery (cwd, worktrees, `AW_INSTANCE`, `AW_AGENT`), the service
  process, SQLite store, items and threads with all five kinds and consumption, decisions with options and free
  text, `aw inbox|thread|send|reply|post|decision|decide|todo|status|event|schedule|team list`. Product ADRs:
  Python + SQLite, one service per instance, one CLI, HTTP over a unix socket.
- **1b. Runner and Claude Code adapter**: the wake loop, session policy (one long session, role in the system
  prompt, compaction instructions, memory through the memory provider, optional budget), systemd user units,
  `aw team start|stop|restart|wake`. ADRs: runner per named agent, harness adapters.
- **1c. Starter UI**: served by the service; inbox, threads with reply, decisions, to-dos, team status; live updates;
  `aw open` and the owner's browser login (D59).
- **1d. Process repo and first team**: `.agent-works/` layout, team prompt, EM and OM role starters, process log
  format; a basic, flags-only `aw init` and `aw core checkout|use` (D70, D71, D74), used to set up this repo's
  own instance (`aw init --core-worktree-of .`). ADR: core vs starters, nested process repo.

Done when: EM and OM run on this repo as systemd services, the owner talks to them only through the UI, and the EM
has planned slice 2 as an OpenSpec change.

## 2. Phase and project docs

`aw phase`, phase in the UI, and the project-docs layout of this folder as a starter, linked from the UI.

## 3. Metrics and dashboard

Metric definitions as starters, `aw metrics`, a dashboard view. The OM curates the first metrics (for example,
decisions waiting on the owner, time to answer, PRs merged, CI failures).

## 4. Watchers

The watcher framework and process, and a GitHub watcher (new issues, failed CI on PRs, review comments) routing
events to named agents.

## 5. Sub-agents, inbox polish, retention

Parent-reported sub-agent status in the UI, important items, filters, the retention policy and pruning.

## 6. Second role from a starter

A Bug Triage role starter, added to this instance by the OM. Proves that a role can be added while the team runs.

## 7. Starter catalog and guided init

The basic `aw init` exists since 1d. This slice adds the starter catalog (more roles, project-docs layouts,
watchers, UI variants) as `aw init` options, and the guided home view of an uninitialised directory that walks
through the flags.

## 8. Starter add, new, updates

`aw starter add`, `aw new <role|watcher|metric>`, and offering upstream starter changes as diffs against
`starters.lock`.

## 9. Packaging and first public release

PyPI package `agent-works` with the `aw` command, install docs for others, a versioning and release process.

## 10. Continuous mode

The OM moves this instance from project to continuous mode: watchers on, roles adjusted, phase `continuous`.
