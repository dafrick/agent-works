# Architecture

How agent-works is built. This is the baseline slice 1 is planned from. Where a part becomes an OpenSpec spec or an
ADR, that becomes the source of truth and this file links to it. Terms are defined in [concepts.md](concepts.md).

Diagrams use plain ASCII on purpose: they render the same in every terminal and editor.

## 1. The whole system

```
  +-----------------------------------------------------------------------------------------+
  |  OWNER  (browser, http://127.0.0.1:<port>)                                              |
  |   inbox | threads | decisions | to-dos | team status | metrics | phase                  |
  +---------------------------------------------+-------------------------------------------+
                                                | HTTP: JSON API + server-sent events
                                                | (UI files served from the process repo)
  +---------------------------------------------v-------------------------------------------+
  |  SERVICE  agent-works@<instance>      one process per instance, Python                  |
  |                                                                                         |
  |   modules:  inbox   threads   post   status   events   phase   metrics   team           |
  |                \       |        |       |        |       |        |       /             |
  |                 +------+--------+-------+--------+-------+--------+------+              |
  |                                          |                                              |
  |                                 store (SQLite, one file)                                |
  |   listens on:  unix socket (aw CLI)   +   127.0.0.1:<port> (UI)                         |
  +------^---------------------------^---------------------------------^--------------------+
         | aw ... (HTTP over          | wake signals                    | aw event emit
         | the unix socket)           | (new inbox items)               | (HTTP)
  +------+-------------------+  +-----+-----------------------+  +------+------------------+
  | NAMED AGENTS             |  | RUNNERS                     |  | WATCHERS                |
  | (Claude Code, Codex, ..) |  | agent-works-runner@<i>-<r>  |  | agent-works-watch@<i>   |
  |  @em, @om, custom ...    |<-+ one per named agent         |  | polls gh, CI, Jira ...  |
  |   |                      |  | starts / resumes / wakes    |  | -> events for agents    |
  |   +-> sub-agents         |  | harness adapter per tool    |  +-----------+-------------+
  +------+-------------------+  +-----------------------------+              |
         | gh, jira, git, ... (tools: existing CLIs)                         | polls
         v                                                                   v
  +-----------------------------------------------------------------------------------------+
  |  OUTSIDE WORLD:  GitHub (issues, PRs, CI)  |  Jira  |  the project's git repo           |
  +-----------------------------------------------------------------------------------------+
```

Three kinds of processes per instance, all systemd user services: one **service**, one **runner** per named
agent, one **watcher** process running all of the instance's watchers. Agents never touch the store directly; they
use `aw`, which talks to the service.

## 2. Repos and folders

Three places, kept apart on purpose:

```
  ~/projects/my-app/                      PROJECT REPO  (the code the team works on)
  |-- .gitignore                          contains  /.agent-works/
  |-- src/ ...  docs/ ...  openspec/ ...
  |-- docs/project/                       project docs (a starter layout; optional)
  |
  +-- .agent-works/                       PROCESS REPO  (separate git repo, own remote)
      |-- instance.toml                   instance name, mode, port, harness defaults, [project] pointers
      |-- team.toml                       named agents: handle, title, role file, harness, model,
      |                                   schedule, budget (optional), enabled, and the grants
      |                                   of each kind of sub-agent (D81)
      |-- team.md                         team prompt: rules for every named agent
      |-- roles/
      |   |-- em.md                       role prompts, one per named agent
      |   |-- om.md
      |   +-- <custom>.md
      |-- watchers/
      |   +-- github_issues.py            watcher rules (Python, owned by the instance)
      |-- metrics/
      |   +-- *.py | *.toml               metric definitions
      |-- ui/                             the instance's UI (starter, owned here)
      |-- process-log/
      |   +-- NNNN-<slug>.md              one entry per process change
      +-- starters.lock                   which starters were copied, from which version

  ~/.local/state/agent-works/<instance>/  STATE  (not in any repo; back up if wanted)
  |-- aw.db                               SQLite store
  |-- agents/<name>/memory/               the agent's memory (files provider, D38):
  |       MEMORY.md                       index: one line per memory, "- [Title](file.md) - hook";
  |                                       its first ~200 lines are given back on every bootstrap
  |       <slug>.md                       one memory per file, flat; frontmatter: name,
  |                                       description, type (user | feedback | project |
  |                                       reference); feedback and project add Why and
  |                                       How to apply; [[name]] links between memories
  |-- core/venv/                          the instance's core, built from its core source
  +-- logs/                               runner and watcher logs

  $XDG_RUNTIME_DIR/agent-works/<instance>/
  +-- aw.sock                             the service's unix socket

  ~/.config/agent-works/instances.toml    registry: instance name -> project path
                                          (used by systemd units and `aw` outside a repo)

  agent-works (upstream, this repo)       CORE: service, aw CLI, runner, adapters,
  |-- src/agent_works/                    watcher framework  ->  installed as a package
  +-- starters/                           templates copied by `aw init` / `aw starter add`
```

- The project repo never contains the process. Checking out a branch does not change the running team.
- The process repo can be private while the project is public, and has its own review rules.
- State is not in git: it is the live data. The process repo records *how* the team works; the store records *what
  happened*.
- The upstream repo has both `src/` (core) and `starters/` (templates). When agent-works builds agent-works, its own
  process lives in `agent-works/.agent-works/`, a different repo from `starters/`.

## 3. Finding the instance and the agent

No tokens are carried in an agent's context. Identity comes from where `aw` runs.

```
  aw <command>
     |
     v
  WHICH INSTANCE?
     1. AW_INSTANCE set?                 -> use it (the runner and units set it)
     2. walk up from cwd to a folder that has .agent-works/instance.toml
     3. cwd is in a git worktree elsewhere?
          git rev-parse --git-common-dir -> main checkout -> walk up from there
     4. none found                       -> error: "not inside an agent-works instance"
     |
     v
  WHICH AGENT?
     AW_AGENT set (by the runner)        -> acting as that named agent, @<handle>
       run as `aw-sub --as <id>`         -> acting as its sub-agent @<handle>/<label>; the service
                                            takes the type from its own record and applies its
                                            grants from team.toml (D81, D99)
     not set                             -> acting as the owner, @owner
     |
     v
  connect to $XDG_RUNTIME_DIR/agent-works/<instance>/aw.sock
```

- The runner starts the harness with `AW_INSTANCE` and `AW_AGENT` in its environment. They survive compaction
  because they are not in the context.
- Sub-agents inherit the environment, so on their own `aw` sees them as their parent. A sub-agent uses a separate
  command instead, `aw-sub --as <id> <command>`, with only what a sub-agent may ever do (D99, cli.md 6.7a). `aw-sub`
  sends the id to the service as a header; the service takes the type from its own record of the sub-agents the
  runner reported and applies that type's grants. In Claude Code the runner's `PreToolUse` hook denies a
  sub-agent's plain `aw` and an `aw-sub --as` with an id that is not its own. Harnesses without such a hook stay
  prompt-enforced: the team prompt tells sub-agents to use `aw-sub`, and the service behaves the same.
- Handles are written `@em` in output, docs and bodies and accepted bare as input (D82); env vars, header values,
  `team.toml` keys and file and unit names stay bare (`AW_AGENT=em`).
- Several instances on one machine never meet: each has its own socket, port, store and units.

## 4. The `aw` CLI

One CLI for agents and for the owner (principle 3); its code layout is in section 13. **[cli.md](cli.md) is the full specification** (design rules,
discoverability, output modes, every command); the sketch below is the overview it refined.

```
  aw inbox     [list] [--all] | read <id> | done <id> | important <id>
  aw thread    show <id> | reply <id> <text>
  aw send      <@agent|@owner> <text> [--important]        new thread, kind message
  aw post      update <text>
               decision <question> --option <a> --option <b> [--to <@agent>]   default: to @owner
               todo <text> [--to <@agent>]
  aw decision  list | show <id> | answer <id> [<option>] [--text t] | withdraw <id>   recipient answers
  aw todo      list | done <id> | withdraw <id>                                    recipient completes
  aw status    set <active|idle|blocked> [--doing <text>]
               sub start <label> --role <builder|analyst|...> <what> | sub progress <text> | sub done <label>
                                                            runner and parent report sub-agents
               show [<@agent>]
  aw event     emit <@agent> <type> [--source s] [--data json] | list
  aw schedule  add <when> <text> [--to <@agent>] [--thread <id>] [--link url] [--every <rule>]   default: to self
               list [--all] | cancel <id>
  aw phase     show | set <name> [--note text]
  aw metrics   show | record <name> <value>
  aw team      list | start <@agent> | stop <@agent> | restart <@agent> | wake <@agent>
  aw service   start | stop | restart | status              (usually via systemd)
  aw core      status | sync | checkout [--path d | --worktree-of r] | use [<version>]
  aw init      [--mode] [--team] [--harness] [--core <v>] [--core-checkout | --core-worktree-of r]   (slice 1e)
  aw open      one-time login link for the UI
  aw starter add ...    aw new <kind> <name>                  (later slices)
```

cli.md adds a few names: `aw decision`/`aw todo` modules and the `aw reply` alias (D44); a decision always allows
a free-text answer, so there is no `--free-text` flag (D52). Decisions and to-dos go to `--to`, default `@owner`,
and only their recipient answers or completes them (D84).

## 5. Data model

One SQLite file per instance. Tables and their main columns:

```
  agents                         threads                        items
  -----------------------        -----------------------        ----------------------------------
  handle (pk) "em", "owner"      id (pk)                        id (pk)
  title       "Engineering Mgr"  subject                        thread_id  -> threads (null: event)
  kind        owner | named      created_by -> agents           kind  message|update|decision|todo|event
  role_file
  enabled                        created_at                     author     -> agents (or watcher id)
  created_at                     last_item_at                   body       (markdown)
                                                                important
                                                                created_at
                                                                state      open|decided|done|
         +-----------------------------------------------+                 handled|withdrawn
         |                                               |      data       json (event payload,
         v                                               |                 decision answer, via:
                                                         |                 {label, type} for a
                                                         |                 sub-agent's write, ...)
  item_recipients                decision_options        |
  -----------------------        -----------------------  \__ one row per (item, recipient), for
  item_id   -> items             item_id  -> items            every kind (D72): an item is in X's
  recipient -> agents            position                     inbox exactly when X's row has no
  consumed_at                    label                        consumed_at
  consumed_how read|done|        chosen   (bool)
    decided|handled|withdrawn

  agent_status                   sub_agents                     phases
  -----------------------        -----------------------        ----------------------------------
  agent (pk) -> agents           agent    -> agents (parent)    id (pk)
  state  active|idle|blocked|    label                          name       "kickoff", "build", ...
         stopped                 role  builder|analyst|...      started_at
                                 agent_id (harness), type
  doing  short text              doing    (progress line)       note
  since                          source   runner | agent        (current = latest row)
  session_tokens (optional)      started_at, ended_at

  scheduled                      retention: consumed items older than
  -----------------------        a configured age are pruned; events
  id (pk)                        first, threads with no open items
  author   -> agents             later. Nothing in the inbox or an
  target   -> agents             open decision or to-do is pruned.
  body, link
                                 due_at, every (rule or null)
                                 thread_id -> threads (null until the first delivery opens one,
                                              unless --thread gave it)
                                 cancelled_at
                                 last_item_id -> items          (the message it last delivered)

  metrics (time series, D100)
  -----------------------------------------------------------------------------------------------
  metrics        name (pk) "cycle_time_h", unit, kind gauge|counter, description, source
  metric_series  id (pk), metric -> metrics, labels (canonical JSON), unique (metric, labels)
  metric_points  series_id -> metric_series, at (the time the value is for; required), value,
                 recorded_at, recorded_by; pk (series_id, at): writing a point again replaces it,
                 so recomputing or backfilling is safe. Roll-ups and point retention: slice 4.

  audit  (append-only, D98)
  -----------------------
  id (pk), at
  actor      @em | @owner | watcher:<name>, via (sub-agent label, type), channel (ui | cli)
  action     the route or command, e.g. decision.answer, team.restart
  targets    ids it touched (i180, t42, @em)
  reason     when given
  result     ok | error code
  (no message bodies; a service write and its audit row commit in one transaction; not pruned with items;
   own retention, default 1 year: about 35 MB a year at 1000 writes a day)
```

How items move (a scheduled message becomes a normal `message` item, with `data.scheduled_id`, when it comes due:
in `scheduled.thread_id` if set, otherwise in a new thread whose id is then saved on the schedule; a repeating one
then moves its `due_at` to the next time):

```
  kind               recipients         recipient row closed by           items.state
  message / update   one or more        aw inbox read | done  (read)      open (messages have no end state)
  decision           one, default owner aw decision answer   (decided)    open -> decided
  todo               one, default owner aw todo done         (done)       open -> done
  event              the target agent   aw inbox done        (handled)    open -> handled
  decision / todo    (author withdraws) aw ... withdraw      (withdrawn)  open -> withdrawn

  an item whose state is final and whose recipient rows are all consumed ---- retention age ----> pruned
```

Consumption is always per recipient, in `item_recipients` (D72). `items.state` is the item's own lifecycle, which
the owner's queues and thread views show; changing it and closing the recipient rows happen in one transaction.
Only the recipient answers a decision or completes a to-do (D84). A sub-agent's granted write (D81) is stored with
the parent as `author` and `data.via = {label, type}` (the harness agent id when there is no label; the type only
once the runner has reported the sub-agent, D99); a sub-agent never consumes. Handles are stored bare, as in
`team.toml`; the API and the CLI show them as `@em` (D82).

## 6. The runner

One runner per named agent (`agent-works-runner@<instance>-<agent>`). It owns that agent's harness process. Wakes run
one at a time per agent: never two resumes of one session at once.

```
                     +-----------------------------------------+
  wake sources  ---> |  WAIT                                   |
   - new inbox item  |  (service notifies the runner; polls    |
   - scheduled msg   |   as a fallback)                        |
     comes due       |                                         |
   - aw team wake    +--------------------+--------------------+
                                          |
                                          v
                     +-----------------------------------------+
                     |  1. SESSION                             |
                     |     stored session id -> resume         |
                     |     none, or reset asked   -> fresh     |
                     +--------------------+--------------------+
                                          v
                     +-----------------------------------------+
                     |  2. SYSTEM PROMPT  (passed on every run)|
                     |     team.md + roles/<agent>.md          |
                     |     -> one per-agent prompt file        |
                     +--------------------+--------------------+
                                          v
                     +-----------------------------------------+
                     |  3. TURN PROMPT                         |
                     |     short role reminder                 |
                     |     + the inbox items that woke it      |
                     |     + "update your memory and the       |
                     |        canonical places before you end" |
                     +--------------------+--------------------+
                                          v
                     +-----------------------------------------+
                     |  4. adapter.run(prompt, session)        |  <- harness-specific
                     |     stream -> status (active, doing),   |
                     |     sub-agents started and done,        |
                     |     compactions counted, session id     |
                     +--------------------+--------------------+
                                          v
                     +-----------------------------------------+
                     |  5. AFTER THE TURN                      |
                     |     status idle; save the session;      |
                     |     over the threshold, or role edited  |
                     |     -> send /compact (D94, D96)         |
                     |     budget spent?                       |
                     |     -> new process, same session,       |
                     |        deliver the item again           |
                     +--------------------+--------------------+
                                          |
                                          +----> back to WAIT
```

### Session policy

- **One long session per named agent by default.** No fresh session after idle gaps.
- **The role is in the system prompt**, never in `CLAUDE.md`, and the runner passes the role file on every run.
  Claude Code keeps a resumed session's system prompt until the next compaction (tested, D96), so after a role edit
  the runner compacts at the next break and the new role applies from then; the turn prompt's short reminder
  covers the turns in between. `aw team restart <agent> --fresh` stays for a clean start.
- **Compaction** (D94): keep the harness's default thresholds, and let the runner compact at natural breaks: right
  after a turn ends, when the context is over the runner's threshold or the role changed, it sends `/compact` as
  the next message. The gap between wakes is the break, so the agent signals nothing; a `/compact` sent mid-turn
  waits for the turn to end. Compaction instructions (keep the role, user instructions, paths and IDs word for
  word, open threads) come from a `PreCompact` hook. The stream's `compact_boundary` event is what the runner
  counts. `idleCompaction` applies only to interactive sessions and is switched off in the runner's settings (D95).
- **claude.ai connectors** (D97): off for runner agents by default (the runner's settings, or
  `--strict-mcp-config` with the role's MCP list); `aw init` says so and offers to turn them on.
- **Memory**: through the memory provider (below); the adapter gives it back after compaction (in Claude Code: a
  `SessionStart` hook with matcher `compact`).
- **Budget**: optional per agent in `team.toml`; off by default.

### Sub-agents

From [research/subagent-identity.md](research/subagent-identity.md) (D80, D81, D99). In Claude Code:

- **L1. Allow or deny.** The runner installs a `PreToolUse` hook, matcher `Bash|Monitor`, through `--settings`. It
  never rewrites a command; it decides only from the command text and the real `agent_id` in the hook input:
  - a sub-agent's line (it has `agent_id`) containing the word `aw`: deny, with the hint "use
    `aw-sub --as ae15a2 ...`";
  - a sub-agent's `aw-sub` line whose `--as` is not its own id: deny;
  - a parent's line (no `agent_id`) containing `aw-sub`: deny;
  - anything else: no decision, so the normal permission rules apply and the allowlist (`Bash(aw *)`,
    `Bash(aw-sub *)`) keeps working under `dontAsk`.

  The check is on the text, not its shape, so compound lines (`cd x && aw send`) are covered. A `SubagentStart`
  hook adds "you are sub-agent ae15a2 (builder); use `aw-sub --as ae15a2`" to the sub-agent's context, so it
  need not fail first (to verify in slice 2); the first deny's hint teaches it anyway.
- **L2. A restricted command.** `aw-sub` is its own command tree with only what a sub-agent may ever do: reads,
  its own progress line, and `reply`, `send`, `post` where its type has the grant (cli.md 6.7a). Anything else is
  not in the tree. `aw-sub` sends `AW-Subagent: <id>`; the service looks the id up among the sub-agents the runner
  reported (L3) and takes the type from that record, never from the caller. An id it does not know yet (the
  runner's report can lag the first call) gets the `default` grants and is attributed without a type; once the
  runner reports it, its type's grants apply.
- **L3. Status from the stream.** The stream reader maps `system/task_started` (with the Agent `tool_use` input's
  `subagent_type`) to a sub-agent entry and `system/task_notification` (`completed`, `failed`, `stopped`) to its
  end, and closes any entry still open at the end of a run. `aw status sub` stays for labels, progress and
  results, and for harnesses without events.
- **L4. Close the side channels.** The runner's settings refuse inbound cross-session messages
  (`crossSessionInbound: "refuse"`) and leave agent teams off.

The service does not verify ids: the hook is the check that `--as` is the caller's own id. L1 is fail-open: a call
that does not go through the hooked tools runs as the parent, and so does a script or program the sub-agent runs
that calls plain `aw` inside (the hook sees only the command line). **L5**, a fail-closed per-call ticket, or agents
under a separate Unix user, is the later step (open.md). Harnesses without such hooks stay prompt-enforced.

The grants per kind of sub-agent are in `team.toml`, set per instance by the owner and tuned by the OM:

```
  [agents.em.subagents]
  default = ["read", "progress"]
  builder = ["read", "progress", "reply"]
  fork    = ["read", "progress", "reply", "send", "post"]
```

### Memory provider

Memory will change with the models, so the runner only talks to a provider through a small interface:

```
  MemoryProvider
      mount(agent)                 -> directory + env (AW_MEMORY_DIR) + instructions for the team prompt
      bootstrap(agent, reason)     -> short text the runner injects; reason: startup | resume | compact | wake
      snapshot(agent)              -> versioned documents the service stores for the UI and history
      owner_edit(agent, path, rev) -> the owner corrects a memory; refused if it changed since rev
      consolidate(agent)           -> optional, scheduled clean-up pass that proposes changes (later)
```

The first provider is **files** (D38): the directory above, edited by the agent with its normal tools. After each
turn the runner hands changed files to the service, which stores a version, so the UI shows each agent's memory with
its history. Files are canonical; the store never writes back except through `owner_edit`. In Claude Code the
bootstrap text comes in through a `SessionStart` hook (startup, resume, compact), and a `PreCompact` hook tells the
summary to keep pointers into memory; Claude Code's auto memory is turned off. In Codex: built-in memories off, the
bootstrap text in the prompt. Full-text search (SQLite FTS5) can come once there are many notes; an MCP or vector
provider can replace this one without changing the runner.

Research behind this (2026-12-30): every major harness and API now keeps memory as files or path-addressed notes
with a small always-loaded index; on real coding tasks, retrieval-based memory systems mostly did no better than no
memory, while injecting verified notes helped (VibeMemBench, Sep 2026).

### Harness adapters

Only steps 4 and parts of 1–2 depend on the harness. Each adapter is a small Python class:

```
  class HarnessAdapter:
      start(system_prompt_file, prompt, env, cwd)   -> Run
      resume(session_id, prompt, env, cwd)          -> Run
      Run.events()   -> iterator of: text | tool_use | compacted | usage | subagent_started |
                        subagent_done | done(session_id)
      install_hooks(agent_dir)                      # e.g. Claude Code SessionStart/PreCompact/PreToolUse/SubagentStart
      capabilities   -> {subagent_hooks, subagent_events}   # optional; aw-sub works without them
```

First adapter: Claude Code (`claude -p --output-format stream-json`, `--resume`, `--append-system-prompt-file`).
Later, when someone needs it: Codex (not on the roadmap).

## 7. Watchers

```
  agent-works-watch@<instance>
     every N seconds, for each watcher in .agent-works/watchers/:
        new_things = watcher.poll(cursor)          # e.g. gh issue list --json ... since cursor
        for thing in new_things:
            target, type, data = watcher.route(thing)
            aw event emit <target> <type> --data ...   (dedup key: source + id)
        save cursor
```

- A watcher is a Python file with `poll` and `route`, owned by the instance. It uses existing CLIs (`gh`) where it
  can.
- Events go to one named agent, for example new issues to `@bug-triage`, or to `@em` while there is no triage role.
- The runner wakes the target. The agent marks the event handled with `aw inbox done`.

## 8. The UI

- The service serves the instance's `ui/` folder as static files, plus a JSON API and a server-sent-events stream
  for live updates.
- The starter UI is plain HTML, CSS and a little JavaScript with no build step, so the Operations Manager can change it
  directly (principle 4).
- Item bodies are rendered from Markdown (D41) with raw HTML off and the output sanitized; external links open in
  a new tab; references (`@agent`, `thread:<id>`, `#<n>`, commit SHAs) become links. The store keeps the raw
  Markdown, the service only enforces the size limit, and the terminal shows it as is.
- Header: the project's name, mode and phase, with links to its brief and status (D105): a repo file opens
  rendered, a URL in a new tab.
- Views: inbox (all unconsumed items for the owner), thread view with reply, decision queue (option buttons plus
  free text), to-do list, team status (each named agent: state, doing, sub-agents), phase, metrics.
- The UI listens on 127.0.0.1 only. Reaching it from another machine (an SSH tunnel, Tailscale) is the owner's
  choice and outside agent-works.

## 9. Processes on one machine

```
  systemd --user
    agent-works@my-app.service                 service
    agent-works-runner@my-app-em.service       runner for em
    agent-works-runner@my-app-om.service       runner for om
    agent-works-watch@my-app.service           watchers
    agent-works@other.service                  a second instance: own socket, port, store
    agent-works-runner@other-em.service
```

The units are templates installed once; `aw team start` and `aw service start` enable instances of them. Each unit
reads the instance's project path from `~/.config/agent-works/instances.toml`.

## 10. How it is updated

```
  upstream agent-works --- package update ---> core (service, aw, runner, adapters)
          |                                    replaces cleanly; backward compatible
          |
          +---- starters/ (new version) ----> offered to the instance as a diff
                                              against starters.lock; the OM decides
                                              what to take, commits in the process repo,
                                              and logs it in process-log/
```

## 11. Technology

- Python 3.13, standard library first, distributed with uv (D35). SQLite through the standard `sqlite3` module,
  behind one store module; the service is its only writer (D36). Schema migrations run at service start; the
  service refuses to start on a store newer than its code.
- HTTP: a small server (the standard library, or a small dependency if slice 1 needs one), chosen in slice 1; the
  API itself is specified in [api.md](api.md).
- The CLI is a Python entry point `aw` in the `agent-works` package.
- Processes: systemd user services on Linux. macOS (launchd) later, if needed.
- Repo tooling: see ADR 0002 (Nix devShell, `just`, checks).

## 12. Running a core with local changes

The OM will change the core, not only starters, and not every change can wait for a release. Each instance chooses
its core source (D37):

```
  .agent-works/instance.toml
    [core]
    source = "pypi:agent-works==0.4.2"            # the normal case
    # or
    source = "path:~/projects/agent-works-core"   # a checkout with local commits
    owned_by = "you"                              # "aw": made by aw core checkout;
                                                  # "you": a clone you had, adopted

  ~/projects/agent-works-core          clone of upstream (remote "upstream")
     upstream/v0.4.2 --o--o--o local/<instance>    the instance's own commits

  ~/.local/state/agent-works/<instance>/core/venv  built by `aw core sync` with uv;
                                                    units and runners use it; the global
                                                    `aw` hands off to it
```

How an instance gets its source (D70, D71):

```
  aw init                         vanilla: pypi:agent-works==<version>
     |
     +-- aw core checkout                      clone in the state dir, branch local/<instance>   (aw owns it)
     +-- aw core checkout --path <new dir>     the same clone, where you want it                 (aw owns it)
     +-- aw core checkout --path <your clone>  adopt a clone you already have, as it is          (you own it)
     +-- aw core checkout --worktree-of <repo> a worktree pinned to main (agent-works itself)    (aw owns it)
     |
  aw core use [<version>]         a released version, from anywhere: from a checkout, back to vanilla
                                  (an adopted clone is never touched)
```

1. **Change**: the OM (through a builder) commits on `local/<instance>` and runs `just check`.
2. **Deploy**: `aw core sync && aw service restart`; migrations run, runners reconnect.
3. **Record**: a process-log entry for the patch: why, expected effect.
4. **Upstream**: generally useful patches go to agent-works as PRs; after merge they drop out on the next rebase.
5. **Update**: `git fetch upstream && git rebase upstream/<version>`; resolve, check, deploy.
6. **See the drift**: `aw core status` ("0.4.2 + 3 local commits"), also shown in the UI.

When agent-works builds agent-works, the core source is a separate worktree of this repo pinned to `main`;
deploying means fast-forwarding it after a merge. The instance never runs from the tree the team is editing.

## 13. Code layout and extension points

How the core package is cut (D77). Module names follow D23; the commands and routes they carry are in
[cli.md](cli.md) and [api.md](api.md).

```
  src/agent_works/
    modules/            one package per function, each a vertical slice
      inbox/  threads/  posts/  decisions/  todos/  status/  events/
      schedules/  phase/  metrics/  team/
        schema.py       its JSON schemas          -> the API and --json contract (api.md 7)
        store.py        its tables and migrations -> through store/
        logic.py        its rules: permissions, state changes, consumption
        routes.py       its /api/v1 routes
        commands.py     its entries in the command tree (declarative)
        home.py         its section of the home view
        events.py       its stream event types

    store/              SQLite connection, migration runner, transactions; no domain logic
    service/            assembles the modules' routes; socket and TCP transports, owner auth, SSE stream
    cli/                the thin client
      tree.py           assembles the modules' commands: parser, help, `aw commands`, skill, checker config
      identity.py       instance and acting identity from cwd and env; the D56 guard
      client.py         HTTP over the unix socket
      render/           text, TOON (toon-format), JSON, from one data object
      local/            commands that do not go through the service: init, core, service, help, open
    runner/             the wake loop and session policy
      adapters/         the harness adapter interface; claude.py
      memory/           the memory provider interface; files.py
    watch/              the watcher host
```

**Vertical modules.** A module owns everything about its function: tables, rules, routes, commands, its part of the
home view and its stream events. `service/`, `cli/` and the home view only assemble what the modules register, so
adding or changing a function touches one folder, and a local core patch (section 12) stays small and rebases
cleanly. Modules talk to each other only through each other's `logic.py` (deciding a decision posts a message in
its thread through `threads.logic`), never through another module's tables.

**A thin CLI.** Most commands carry no code. A `commands.py` entry names the route it calls, how arguments map to
the request, and the list or detail shape of the result; the generic client and the renderers do the rest. So the
command tree, the routes and the schemas cannot disagree, and the contract tests (api.md 8.1) compare one command
with one route. Only `cli/local/` is hand-written, because those commands work with the service down.

**Three kinds of extension point**, by who changes them:

| Kind | What | How it is swapped or changed |
|---|---|---|
| Replaceable interfaces in core | harness adapter, memory provider, owner auth on TCP, store backend (SQLite only for now) | A small Python interface (`typing.Protocol`) with implementations found by name through package entry points (`agent_works.adapters`, `agent_works.memory`, `agent_works.auth`). The instance picks one in `team.toml` (per agent) or `instance.toml`. A third party ships one as its own package, with no fork. (D77) |
| Instance extensions (starters) | watchers, metrics, the UI, roles, prompts, project-docs layout | Files in the process repo, owned by the instance. They reach core only through `aw` and the API, never by importing it. The extension contract for watchers and metrics is still open ([open.md](open.md)). |
| Core itself | any module | A local patch on `local/<instance>` (section 12, D37), upstreamed when generally useful. |

```
  entry points in a package's pyproject.toml:
    [project.entry-points."agent_works.adapters"]
    claude = "agent_works.runner.adapters.claude:ClaudeAdapter"
    [project.entry-points."agent_works.memory"]
    files  = "agent_works.runner.memory.files:FilesMemory"

  team.toml:   [agents.em]  harness = "claude"   memory = "files"
               [agents.em.subagents]  default = ["read", "progress"]   (D81)
```

**Not in v1: instance commands** (D78). The layout would let an instance register its own module, with commands,
routes and tables, through an `agent_works.modules` entry point. It is left out: something specific to one project
(an `aw deploy`) is usually better as its own script or tool (principle 6), a local patch covers what truly belongs
in core, and a plugin interface should not be promised before there is a second user for it.
