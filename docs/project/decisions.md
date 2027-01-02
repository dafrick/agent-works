# Decisions from exploration

Decided between the owner and Claude while exploring, on 2026-12-29. Each entry is short; the reason is the one
given at the time. When an entry becomes an ADR or a spec, replace its text with a link.

Legend: **ADR** = to become an ADR in the slice named; **spec** = to become requirements in that slice;
**principle** = already in [principles.md](../../principles.md).

## Name and repo

- **D1. Name: agent-works**, repo `dafrick/agent-works`, public, Apache-2.0. "Desk" and "HQ" were rejected; other
  names were taken. The name is crowded on the web (CrowdStrike AgentWorks, Synergetics AgentWorks™, a pending US
  trademark application), acceptable for an open-source repo.
- **D2. CLI name: `aw`**, package `agent-works` on PyPI. `aw` is free on this machine, nixpkgs and Homebrew; a small
  PyPI package `aw` exists.

## Scope and shape

- **D3. agent-works is a backbone of services**, not only a message board and not a monolithic runtime: service,
  CLI, runner and watchers are core; team, roles, UI and metrics are starters. (principle 1; ADR in 1e)
- **D4. Every instance is customized**; core vs starters; starters are offered, never auto-applied.
  (principle 1)
- **D5. Dogfooding** from slice 2: the EM builds from slice 2, and the OM joins in slice 2 (D101); EM and OM are
  the only mandatory named agents. (principle 2)
- **D6. Harness-agnostic** through one CLI; harness specifics in adapters. MCP may come later. (principle 3)
- **D7. The whole process can be changed by the OM**, in plain Python. (principle 4)
- **D8. Self-hosted next to the agents**, one owner per instance, several instances per machine. (principle 8)
- **D9. Use existing tools before writing integrations**; basic tools of our own are allowed. (principle 6)

## Modes

- **D10. Modes are starting points, not types**: chosen at setup, deciding the starters; core never branches on
  mode. An instance starts in project mode and the OM moves it to continuous mode. (spec in 8)
- **D11. Starters can be added after init** (roles, watchers, metrics, docs layouts), which also makes `aw init`
  modular. (spec in 9)
- **D12. Phase is independent of mode** and exists in both. (spec in 3)
- **D13. Custom named roles are first-class**: any name. Roles and watchers can change while the team runs.

## Agents

- **D14. The owner talks to named agents only.** Sub-agents are anonymous and managed by their parent, which reports
  their status. They don't message the owner or other named agents and can't be messaged. (principle 5;
  amended by D81: granted sub-agents may write on their parent's behalf)
- **D15. In v1 the sub-agent rule is enforced by the prompt**; per-harness enforcement later. (amended by D80:
  enforced by a hook in Claude Code)
- **D16. Every named agent may use any kind of sub-agent** (builder, analyst, reviewer, tester), preferring the
  harness's built-in ones.
- **D17. System prompt = team prompt + role prompt**, per agent, never in `CLAUDE.md`. Principle 7 is in the team
  prompt. (spec in 1c/1e)

## Items

- **D18. One item model with kinds**: message, update, decision, todo, event. Threads for all but events.
  (spec in 1a)
- **D19. Every kind is consumed**: read, decided, done, handled; consumed items leave the inbox and the owner's
  views, are kept, and are pruned by retention. (spec in 1a, retention in 6)
- **D20. Decisions have options plus a free-text answer.** (spec in 1b)

## Identity and instances

- **D21. No tokens in an agent's context.** The instance comes from where `aw` runs, the agent from the environment
  the runner sets. (ADR in 1a)
- **D22. One service per instance**, its own socket, port, store and units. (ADR in 1a)
- **D23. Core is organized by function** (inbox, threads, post, status, events, phase, metrics, team), not as
  "store + API". (spec in 1a)

## Runner and sessions

- **D24. The runner is core**: start, wake, restart; one per named agent, event-driven, as in the previous version
  (systemd user service, headless session in stream-JSON, session id stored, resume after restart). (ADR in 1c)
- **D25. One long session per named agent by default.** No fresh session after idle gaps, for simplicity.
- **D26. Keep the harness's default compaction thresholds**; add compaction instructions; compact at natural breaks.
- **D27. Each named agent has persistent memory** for what has no other home (what it learned), and prefers
  canonical external state (issues, ADRs, OpenSpec, git). (principle 7) How memory works sits behind an
  abstraction, because it will change with the models: see open.md. A plain markdown file per agent is the working
  assumption, not a decision.
- **D28. Runner budget is configurable per agent, off by default.**

Basis for D25-D27: research on 2026 guidance (Anthropic docs for Opus 5.5/5.6 and Sonnet 5.6, Claude Code docs).
Compaction keeps a session alive but loses detail over several rounds; the system prompt survives compaction but is
fixed at a session's first request; Anthropic advises saving progress to files.

## Watchers and tools

- **D29. "Connectors" split into watchers (inbound events) and tools (outbound actions).** Any named agent can use
  tools; watchers route events to named agents. (spec in 5)

## Process

- **D30. The process lives in a nested, separate git repo** at `<project>/.agent-works/`, ignored by the project
  repo, with its own remote. Branch checkouts never change the running team; the process stays versioned and backed
  up. (ADR in 1e)
- **D31. Process changes are recorded as a process log plus git history**; OpenSpec for process changes only if we
  find we need it. (spec in 1e)

## Repo practice

- **D32. ADRs for decisions that outlive one change; the rest in OpenSpec.** Infra ADRs in slice 0, product ADRs from
  slice 1. → [ADR 0000](../adrs/0000-record-architecture-decisions.md), [ADR 0001](../adrs/0001-plan-changes-with-openspec.md)
- **D33. One Nix devShell, `just`, blocking checks.** → [ADR 0002](../adrs/0002-one-environment-and-blocking-checks.md)
- **D34. `main` is protected**: PR required, `check` required, no force-push or deletion; admins can bypass.

## Technology (2026-12-30)

- **D35. Python, distributed with uv.** Users install with `uv tool install agent-works` (an isolated environment,
  `aw` on PATH) and upgrade with `uv tool upgrade`. It is an ordinary PyPI package, so pip and pipx still work. Go,
  Rust and TypeScript were weighed: Go and Rust put a compiler between the OM and the code; TypeScript would unify UI
  and server but gives up the language the previous version proved. (ADR in 1a)
- **D36. SQLite, behind one store module**, one file per instance, the service its only writer. Postgres pays off
  only with several machines or many writers; Dolt (versioned SQL, as Beads uses) adds a heavy dependency for
  history we can model with append-only tables where needed. (ADR in 1a)
- **D37. Each instance chooses its core source**: a released package, or a local checkout with a branch of local
  commits on top of upstream (`local/<instance>`). The instance runs from its own venv built from that source; the
  global `aw` hands off to it. The OM changes the core on that branch, deploys with a sync and a service restart,
  records the patch in the process log, and upstreams what is generally useful; `aw core status` shows the drift.
  When agent-works builds agent-works, the instance runs from a separate worktree pinned to `main`, never from the
  tree the team edits. (spec in 1a/1c; see architecture.md section 12)
- **D38. Our own memory, as files, behind a memory provider.** A flat directory per named agent in Claude Code's
  memory format: one memory per file with `name`, `description` and `type` (user, feedback, project, reference),
  and `MEMORY.md` as a one-line-per-memory index. Models already know this format, and it keeps the built-in memory
  easy to test. No `threads.md`: open conversations are `aw` threads; no `commitments.md`: commitments are scheduled
  messages (D39). The
  harness's built-in memory is off, for the same behaviour in every harness (principle 3); Claude Code's auto memory
  pointed at the agent's directory may be tested as a variant. Snapshots go to the store for the UI and history.
  No vector search to start. (spec in 1c)
- **D39. Commitments are scheduled messages, built into `aw`.** An agent schedules a message to itself (or another
  named agent) for a time, optionally with a link and a repeat rule; at its time it is delivered and wakes the target.
  The owner sees and can cancel pending ones. Per-agent schedules in `team.toml` are scheduled messages too, so there
  is one way to wake an agent on time. (spec and runner wake in 2)
- **D40. A scheduled message lands in a thread, and a repeating one keeps to one thread.** With `--thread`, it posts
  into that thread. Without, the first delivery opens a new thread and the schedule remembers it, so every later
  delivery of a repeating schedule posts there. The delivered item is a plain `message` linked to its schedule; only
  the target gets it in its inbox. Threads stay untyped. (spec in 2)
- **D41. Item bodies are GitHub-flavoured Markdown**, stored raw, rendered safely by the UI: no raw HTML (outside
  text can reach bodies), no images for now, references (`@agent`, `thread:<id>`, `#<n>`, SHAs) linked. Subjects,
  option labels and status lines are plain text. A size limit per body. Rendering lives in the UI starter, so an
  instance can extend it. (spec in 1a, rendering in 1d)
- **D42. Named agents have a handle and a title; sub-agents have a role.** Handle (`em`) for `aw`, ids and
  mentions (written `@em`, amended by D82); title ("Engineering Manager") for the UI; both in `team.toml`. A
  parent reports each sub-agent with its role (builder, analyst, reviewer, tester, researcher, or any other), so
  status can show what kind of work is running. (spec in 1a, sub-agent roles in 2)

## The `aw` CLI (2027-01-01)

From [cli.md](cli.md) section 9.2; the owner agreed to all of them after review.

- **D43. Output: text on a terminal, TOON otherwise, `--json` a versioned stable contract**; next-step hints in
  text and TOON only.
- **D44. Grammar `aw <module> <verb>`**, a bare module shows its home, a fixed set of top-level aliases (`send`,
  `reply`, `decide`, `whoami`, `help`; amended by D79); synonyms are usage errors that name the command.
- **D45. Ids are short prefixed integers** (`t42`, `i108`, `s7`); bare numbers and `thread:42` accepted where
  unambiguous; an item id stands for its thread where a thread is expected.
- **D46. One self-describing command tree** is the source of the parser, help, `aw commands`, the generated skill
  and the checker config.
- **D47. One home-view renderer** for bare `aw`, the runner's bootstrap and hooks, with a token budget.
- **D48. Core permissions by identity kind, never by role.** Only the owner decides and completes to-dos; authors may
  withdraw their own (new state `withdrawn`); agents' operational commands need `--reason` and notify the owner.
  (amended by D84: permissions on items go by relationship; the recipient decides and completes)
- **D49. Watchers act as `watcher:<name>` via `AW_WATCHER`**, and may only emit events and record metrics.
- **D50. Every mutation is idempotent and takes `--dry-run`; creating commands take `--key`.** Bodies come from an
  argument, `-` or `--body-file`, never implicitly from stdin.
- **D51. Schedule times**: relative, clock, weekday, date and ISO forms in the instance time zone; `--every`
  interval, `day`, `weekday` or a weekday list; no cron in v1; missed deliveries delivered once.
- **D52. `aw schedule <when>` becomes `aw schedule add <when>`; `aw decision answer` takes an option and `--text`; the
  `--free-text` flag is dropped** (free text is always allowed, D20).
- **D53. The CLI is checked by clerical** with a config generated from the command tree, plus pytest for
  `aw`-specific rules; an AXI-style agent benchmark runs on CLI changes and before releases, not blocking.
  clerical lives in its own repo, [dafrick/clerical](https://github.com/dafrick/clerical) (import: clerical#1; the
  rules agent-works needs: clerical#2-#5), and agent-works pins a tag of it as a flake input.
- **D54. TOON comes from the `toon-format` library** (the official Python implementation, MIT, no dependencies),
  pinned, not an encoder of our own.
- **D55. Only `aw inbox read` and `aw inbox done` consume items.** `aw thread show` never marks anything read, so
  an agent looking up context cannot drop work it has not acted on.
- **D56. Owner-only commands refuse a harness session without `AW_AGENT`.** When `aw` sees it runs inside a harness
  (`CLAUDECODE`, `CODEX_*`) and no `AW_AGENT` is set, `decision answer`, `todo done` and `inbox list --of` fail with
  `forbidden` unless `AW_OWNER=1`. The owner's own terminal is unaffected. It guards the CLI only; the owner decides
  mostly in the UI, whose path to the service is an open question. (amended by D84: the guard protects answering
  and completing items addressed to `@owner`, not a fixed command list)

## The service API (2027-01-01)

From [api.md](api.md); the owner reviewed and agreed to all of them on 2027-01-01.

- **D57. One HTTP API under `/api/v1`** backs every store-backed `aw` command; CLI `--json` and API responses are
  the same data object with the same schema id.
- **D58. Identity per transport**: the unix socket (0600, peer uid checked) trusts `AW-Agent` and `AW-Watcher`
  headers from the CLI; the TCP listener is owner-only and rejects identity headers.
- **D59. Owner browser sessions**: sign in once per browser, never a password. `aw open` mints a one-time login
  link over the socket; an HttpOnly, SameSite=Strict cookie signed with a per-instance `owner.secret`, renewed on
  use and ending only after 90 days unused or `aw open --revoke-all`; Host and Origin checks, no CORS. A guard rail
  and browser safety, not isolation (that needs agents under a separate Unix user, later).
- **D60. GET never changes state**: the consuming read is `POST /inbox/{id}/read`; only it and `POST /inbox/done`
  consume (D55).
- **D61. Lists page with an opaque cursor** (`cursor`, `next_cursor`), `limit` default 100, maximum 500.
- **D62. One error object and code table for both clients**, one HTTP status per code; new codes
  `unauthenticated`, `bad_origin`, `key_conflict`, `unavailable`.
- **D63. `Idempotency-Key` is `--key` and `dry_run=1` is `--dry-run`**; a reused key with a different request is
  `key_conflict`.
- **D64. Live updates are one SSE stream** of small typed events with a bounded `Last-Event-ID` backlog; clients
  refetch through the normal routes. The UI shares one stream across tabs and catches up when a tab becomes visible again.
- **D65. Runners are woken by the same stream over the unix socket**, filtered to their agent, and reconcile with
  the inbox on connect and every 5 minutes; no long-poll route.
- **D66. The service parses schedule times**, so the CLI and the UI share one parser and one clock.
- **D67. JSON Schemas in `agent_works/schemas/` and one route table generate the OpenAPI document** at
  `/api/v1/openapi.json`; the UI starter declares the API range it needs (D69).
- **D68. Service start/stop/restart, `aw init` and the `aw core` commands stay CLI-only** (they must work with the
  service down); team runner operations go through the API.
- **D69. The API is versioned with semver**, separate from the core's version: the major is in the path
  (`/api/v1`) and in every schema id, minor for compatible additions, patch for fixes; shown in `AW-API-Version`,
  `/meta` and OpenAPI; the previous major is served for two minor core releases; CI fails a contract change
  without the matching bump.

## Instance setup and the core source (2027-01-01)

- **D70. `aw init` sets up an instance with a vanilla core** (`pypi:agent-works==<version>`), flags only, every
  flag with a default, never overwriting a customised file. A basic version is part of slice 1e and sets up this
  repo's own instance; slice 8 adds the starter catalog and guided setup. ([cli.md](cli.md) 6.16)
- **D71. `aw core checkout` switches an instance to a checkout of the core, any time after init**: a clone `aw`
  owns (in the state dir, or at `--path`), an existing clone adopted as it is (`--path` to a clone you already
  have, for example next to your project; `aw` never switches its branch or deletes it), or a worktree of a repo
  (`--worktree-of`, how agent-works builds agent-works). `aw init --core-checkout` does both in one step;
  `aw core use [<version>]` goes to a released version from anywhere (D74). Extends D37.
- **D72. Consumption is always per recipient.** Every item has one `item_recipients` row per recipient with
  `consumed_at` and `consumed_how` (read, done, decided, handled, withdrawn); an item is in someone's inbox exactly
  when their row is open. `items.state` keeps the item's own lifecycle; `items.consumed_at` is dropped.
- **D73. No second harness adapter on the roadmap.** Packaging and the first public release become slice 10,
  continuous mode slice 11. The adapter interface stays, so Codex or another harness can be added when needed.
- **D74. `aw core use [<version>]` is the one way to a released version**, from a vanilla instance or from a
  checkout; there is no `aw core release` (it reads as cutting a release) and no `revert` (it reads as git's undo
  of commits). From a checkout it removes a clone `aw` owns, refuses while that has unpushed commits unless
  `--force`, and never touches an adopted clone.
- **D75. The two mandatory roles are the Engineering Manager (`em`) and the Operations Manager (`om`).** The
  Process Manager is renamed because "PM" reads as product or project manager; "Operations" keeps what the role
  does: metrics, the dashboard, runners, the core, and the process itself.
- **D76. Every write names its recipients in full** (handle and title), so a mistyped handle shows at once;
  detail views use both, compact lists the handle only. ([cli.md](cli.md) 4.15)

- **D77. The core is cut into vertical modules** (one package per function, each with its schemas, tables, rules,
  routes, commands, home-view section and stream events) that the service and a thin CLI assemble. Harness
  adapters, memory providers, owner auth and the store backend are interfaces with implementations found by name
  through package entry points. ([architecture.md](architecture.md) 13)
- **D78. No instance-specific `aw` commands in v1.** Project-specific actions are scripts or tools of their own
  (principle 6); what belongs in core is a local patch; a module plugin interface waits for a second user.
- **D79. Aliases are `send`, `reply`, `read`, `whoami` and `help`** (amends D44: `decide` dropped, since agents
  cannot decide and the owner decides in the UI; `read` added for `aw inbox read`). Common synonyms (`aw done`,
  `aw message`, `aw ask`, `aw ls`, `aw decide`, ...) are near misses whose error names the right command. Usage
  errors are counted by what was typed, as a metric the Operations Manager curates to add aliases or better hints.

## Sub-agents, handles, permissions (2027-01-01)

From [research/subagent-identity.md](research/subagent-identity.md) and the review of cli.md and api.md.

- **D80. Sub-agent enforcement per harness, starting with Claude Code** (amends D15). The Claude Code adapter
  installs a `PreToolUse` hook (`Bash|Monitor`) that marks commands run by a sub-agent with
  `AW_SUBAGENT=<agent_id>` and `AW_SUBAGENT_TYPE=<type>`, and denies plain `aw` write commands a sub-agent is not
  granted; `aw` and the service then apply the sub-agent's grants (D81). The runner derives sub-agent status from
  the stream (`task_started`, `task_notification`); `aw status sub` stays for labels and results. The runner's
  settings refuse inbound cross-session messages. Harnesses without such hooks stay prompt-enforced. A fail-closed
  per-call ticket is the later step. (amended by D99: no rewrite; the hook only allows or denies, and sub-agents
  use `aw-sub`)
- **D81. Sub-agent rights come from the kind of sub-agent** (the hook's `agent_type`), set per instance in
  `team.toml` (`[agents.em.subagents]`, for example `default = ["read", "progress"]`, `builder = ["read",
  "progress", "reply"]`, `fork = ["read", "progress", "reply", "send", "post"]`), never carried in context. `read`:
  inbox, threads, status, schedules, never consuming (D55). `progress`: its own progress line under the parent's
  status ("@em/ae15a2 (builder): running tests"). `reply`, `send`, `post`: writes on the parent's behalf, always
  attributed as "@em (via ae15a2, builder)" (author `@em`, `data.via` with label or agent id and type). Never for a
  sub-agent: answering decisions, completing to-dos, consuming the parent's inbox, team, service and core
  operations, `init`, `open`. `post` reaches the owner, so it is in no default except `fork`; the owner decides per
  instance (a caveat to principle 5), and the Operations Manager tunes grants (principle 4). Without a hook the
  sub-agent looks like its parent and the rule is prompt-enforced. The goal is to empower delegation. (amended by
  D99: the service takes the type from its own record of the sub-agents the runner reported, never from the caller;
  an id it does not know yet gets `default`)
- **D82. Handles are written `@em`** everywhere a person or agent reads or writes one: CLI output in all three
  modes (JSON values included: `"author": "@em"`), help, examples, docs, bodies (mentions, D41) and the UI. The
  owner is `@owner`; a sub-agent is `@em/ae15a2` (labels are unique only within the parent). The bare form `em` is
  always accepted as input (CLI arguments, API request fields), but docs and examples use `@em`. Names in config or
  the system stay bare: env vars (`AW_AGENT=em`), the `AW-Agent` header value, `team.toml` keys (`[agents.em]`),
  file and unit names (`roles/em.md`, `agent-works-runner@<i>-em`). Writes and detail views show the title next to
  the handle (D76): "@om (Operations Manager)".
- **D83. Python stays, with start-up targets measured on the box** (Nix Python 3.13): interpreter start 10 ms, with
  the modules the CLI needs 50 ms, an inbox query over 20k rows 0.06 ms, the hand-off to the instance venv one more
  start (~50 ms). The home view targets 150 ms p95 (warm, service up) with 300 ms the hard limit; `--version`
  100 ms and `--help` 150 ms stay. The OM edits the core, agents edit Python reliably, there is no build step, and
  load is far below the limits. If start-up ever matters, only the thin CLI (D77) would be rewritten (Go or Rust),
  because the API is its contract (D57).
- **D84. Permissions on items go by relationship, not by identity kind** (amends D48). The recipient answers a
  decision and marks a to-do done (usually `@owner`, but any named agent another agent asked); the author
  withdraws its own open decision or to-do; a recipient consumes its own row (D72); participants reply in a
  thread. `aw post decision` and `aw post todo` take `--to <@agent>` (default `@owner`), so agents may ask each
  other. Rules by kind stay only where they are about the kind: the owner does not post updates, watchers only
  emit events and record metrics, agents' operational commands need `--reason`, `init` and `open` are owner-only,
  sub-agents per D81. D56's guard now protects answering and completing items addressed to `@owner`. The owner's
  queues show what is addressed to `@owner`; `aw decision list` and `aw todo list` show the open ones addressed to
  you (`--by` for authored).
- **D85. A sub-agent's label is the first 6 characters of its harness id**: `@em/ae15a2`, the same id the hook, the
  stream and the harness's transcript carry, so nothing assigns or matches labels. Prefixes that clash within one
  parent are lengthened until they differ; the role is always shown beside it. `aw status sub start` stays only for
  harnesses without sub-agent events, where the parent picks the label.

## Open questions settled (2027-01-01)

Agreed by the owner on 2027-01-01; the runner answers come from [research/runner-spikes.md](research/runner-spikes.md).

- **D86. The HTTP server is the standard library's** `ThreadingHTTPServer`: no dependency, easy for the Operations
  Manager to edit, enough for the load; SSE takes one thread per stream, capped (16).
- **D87. The UI port is fixed per instance**: `aw init --port`, or the first free one from 8411 up, kept in
  `instance.toml` and the registry. The session cookie is named per instance (`aw_session_<instance>`), because
  browsers do not separate cookies by port.
- **D88. `aw open` gets no guard beyond D56**: it is socket-only and refuses agents and watchers.
- **D89. Owner writes record their channel**: `data.channel` is `ui` or `cli`.
- **D90. `author` everywhere**, in every schema and flag (`aw inbox --author`); `from` is gone.
- **D91. A reused `--key` with a different request is `key_conflict`** (exit 1), in the CLI as in the API.
- **D92. Memory routes for the UI** are defined now ([api.md](api.md) 4.13: list, show with history, the owner's
  edit with `If-Match`) and built in 1d (the runner's snapshots in 1c).
- **D93. No memory restriction for untrusted input, for now**: agent-works relies on the harness's own
  prompt-injection defences. Sanitising or isolating outside text is future work, to solve before watchers bring
  in text from untrusted sources (open.md).
- **D94. The runner compacts at natural breaks**: right after a turn, when over its threshold (or after a role
  edit), it sends `/compact`; instructions come from a `PreCompact` hook; the stream's `compact_boundary` is counted.
  The agent signals nothing. Harness thresholds stay at their defaults.
- **D95. `idleCompaction` is off for runners**: it applies only to interactive sessions.
- **D96. A role edit applies at the next compaction**: the runner passes the role file on every run, and Claude
  Code keeps a resumed session's system prompt until it compacts (tested). No fresh session is needed.
- **D97. claude.ai connectors are off for runner agents by default**; agents get only the MCP servers their role
  lists. `aw init` says so and offers to turn them on (`--claude-ai-connectors on`, a `team.toml` setting).
- **D98. An append-only audit table**: one row per write the service accepts or refuses (time, actor with `via`
  and `channel`, action, target ids, reason, result), no message bodies, committed with the write, not pruned with
  items, kept 1 year by default; read with `aw audit list`. Status history, a transcript archive and an `observe`
  grant come later (open.md).

## Sub-agent command (2027-01-02)

- **D99. Sub-agents use a separate restricted command, `aw-sub`; the hook only allows or denies, never rewrites**
  (amends D80, D81). The spike ([research/runner-spikes.md](research/runner-spikes.md) 3) showed that rewriting a
  command to prefix `AW_SUBAGENT=...` breaks the allowlist under `dontAsk` and leaves compound lines
  (`cd x && aw send`) unmarked; the owner rejected rewrites as not solid.
  - `aw-sub --as <id> <command>` holds only what a sub-agent may ever do: reads, its own progress line
    (`aw-sub --as ae15a2 status progress <text>`), and `reply`, `send`, `post` where its type has the grant (D81).
    It has its own short help, written for sub-agents. Anything else is not in the tree: `unknown_command`, exit 2,
    hint "report to your parent; it does that". `<id>` is the harness agent id or its label (`ae15a2`, D85).
  - The Claude Code `PreToolUse` hook (`Bash|Monitor`) decides only from the command text and the real `agent_id`:
    a sub-agent's line containing the word `aw` is denied (hint "use `aw-sub --as ae15a2 ...`"); a sub-agent's
    `aw-sub` whose `--as` is not its own id is denied; a parent's line containing `aw-sub` is denied; anything else
    gets no decision, so the allowlist (`Bash(aw *)`, `Bash(aw-sub *)`) keeps working under `dontAsk`. The check is
    on the text, so compound lines are covered. A `SubagentStart` hook adds "you are sub-agent ae15a2 (builder);
    use `aw-sub --as ae15a2`" to the sub-agent's context (to verify in slice 2).
  - `aw-sub` sends `AW-Subagent: <id>`. The service does not verify the id (the hook does); it takes the type from
    its own record of the sub-agents the runner reported, never from the caller. An id it does not know yet gets
    `default` (read, progress) and is attributed `@em (via ae15a2)` without a type; once reported, its type's
    grants apply. An unknown id never errors. Attribution is otherwise unchanged: "@em (via ae15a2, builder)".
  - `AW_SUBAGENT`, `AW_SUBAGENT_TYPE` and `AW-Subagent-Type` are gone. Harnesses without hooks: the team prompt
    tells sub-agents to use `aw-sub`; the service behaves the same.
  - Layers: L1 the hook allows or denies by text and `agent_id`, L2 `aw-sub`'s restricted tree, L3 sub-agent status
    from the stream, L4 inbound cross-session messages refused, L5 a per-call ticket later.
  - Still open: a script or program the sub-agent runs that calls plain `aw` inside acts as the parent (the hook
    sees only the command line). Closing that needs a per-call ticket or agents under a separate Unix user (open.md).

## Metrics and the slicing of slice 1 (2027-01-02)

- **D100. Metrics are time series**: `metrics` (name, unit, kind, description, source), `metric_series` (a metric
  plus one set of labels) and `metric_points` (series, `at`, value, recorded_at, recorded_by). Every point has
  `at`, the time the value is for; `(series, at)` is unique, so writing again replaces it. Built in slice 4.
- **D101. Slice 1 is "the EM works"**: 1a store, service, CLI basics, inbox, threads, audit, stream; 1b decisions
  and status; 1c runner and Claude Code adapter; 1d starter UI and `aw open`; 1e process repo, EM role, basic
  `aw init`. The Operations Manager, to-dos, updates, scheduled messages, `aw-sub` with the hook and sub-agent status,
  and the near-miss table move to slice 2, "the OM joins"; later slices shift by one. Verticals are built whole.
  Until slice 2 the EM asks the owner through messages and decisions, and sub-agents are told not to use `aw`.
- **D102. Every sub-slice ends with the owner trying it**: the pull request says how, and the next sub-slice starts
  only after the owner has tried it and said so.
- **D103. API contract tooling comes before slice 1** (slice 0.6): schemas as the single source, the OpenAPI
  document generated and committed, the semver check (D69) in `just check` and CI against `main`, and the API
  changelog.
- **D104. The extension contract waits until before slice 4** (metrics, the first extensions). Nothing in slice 1
  is an extension.
- **D105. agent-works points to the project, it does not hold it**: `[project]` in `instance.toml` has `name`,
  `brief` and `status` (repo paths or URLs); mode is in `instance.toml` and phase in the store. `aw home` shows
  them first, the team prompt tells agents to read the brief and keep the status current, and the UI header links
  them. Set by `aw init --brief --status`; in slice 1 (1a, 1d, 1e).
- **D106. The build is traced from decision to test**: decisions.md (why) -> OpenSpec specs (what, with scenarios)
  -> tests (one per scenario) -> code. Every decision names its destination (`→ spec:<capability> (<slice>)`,
  `→ ADR`, `→ principle`, `→ process`); each change's proposal lists "Implements: D...", and each requirement cites
  its decision. Changing an agreed decision takes a new decision (an amendment), never a quiet edit. `just
  trace-check` (in CI) fails when a decision has no destination, when a finished slice's decisions are not cited in
  a spec or ADR, or when a scenario has no test naming it. When a slice's specs are archived, the doc sections they
  cover point to them. Before the owner's try-out, a reviewer agent compares the change's decisions and specs with
  its diff (not with the implementer's summary). Slice 1's capabilities: 1a `identity`, `store`, `service-api`,
  `cli-core`, `inbox`, `threads`; 1b `decisions`, `status`; 1c `runner`, `harness-claude`, `memory`; 1d `ui`,
  `owner-sessions`; 1e `init-core`. The tooling is part of slice 0.6.

