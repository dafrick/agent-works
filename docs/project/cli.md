# The `aw` CLI

The specification of `aw`, the one CLI that named agents and the owner use (principle 3). It refines the command
sketch in [architecture.md](architecture.md) section 4 and answers what was the open question "exact `aw` command
names and output" (now D43-D56 in [decisions.md](decisions.md)). When slice 1 (1a-1e) turns this into OpenSpec
requirements, the spec becomes the source of truth and this file shrinks to the reasons.

Words: MUST, SHOULD and MAY as in RFC 2119. "Agent" means a named agent unless it says sub-agent. Terms are defined
in [concepts.md](concepts.md). Written 2026-12-31.

## 1. Purpose and audience

`aw` is how a named agent reads its inbox, talks to the owner and other named agents, keeps commitments, reports
status, and how the owner does the same from a terminal. The owner's main surface is the web UI; `aw` is the
agents' only one.

Audience, in order:

1. **Named agents** (Claude Code, Codex, ...), running headless under a runner, without a terminal. They start each
   session knowing almost nothing about `aw`, pay for every token they read, and cannot answer a prompt.
2. **The owner**, in a terminal, occasionally. Readable text, the same commands.
3. **Scripts and tests**: `--json`, a stable contract. The UI does not use `aw`: it calls the service's HTTP API
   ([api.md](api.md)) directly, and `--json` output and API responses share the same versioned schemas.

The main goal is **discoverability**: an agent that has never seen `aw` finds the right command and runs it right on
the first or second try, without reading a manual.

Out of scope:

- An MCP server (D6; later, if a harness needs it).
- A TUI, interactive wizards, prompts of any kind.
- Memory commands: memory is plain files (D38) that agents edit with their normal tools; `aw whoami` shows the
  directory. A `aw memory` command would duplicate the file tools and tie the CLI to one memory provider.
- Wrapping outside tools (`gh`, Jira CLIs) (principle 6).
- Authentication: identity comes from the environment and the working directory (D21); permissions in section 5
  are guard rails against mistakes, not security.

## 2. Design rules

Base: [clig.dev](https://clig.dev) plus [AXI](https://axi.md), with conflicts settled as in herdr-voice ADR 0004
(errors on stdout, bare command shows live data). Checks are blocking (ADR 0002): a rule is either checked by a
program or explicitly left to review.

"clerical: x" names a rule of the clerical checker (section 8). "new: x" is a check we add (to clerical when it is
general, as a pytest test when it is about `aw`). "review" is a judgment call.

| Id | Rule | Source | Checked by |
|---|---|---|---|
| CLI-1 | `aw` MUST NOT prompt, ever, in a terminal or not. It MUST NOT read stdin unless given `-`. | AXI 6, clig.dev | clerical: input.no-prompt |
| CLI-2 | Data, structured errors and next-step hints MUST go to stdout. Stderr MUST carry only one error line, debug and progress. | AXI 6, ADR 0004 | clerical: out.stdout-data, err.structured |
| CLI-3 | On a terminal, output MUST be readable text; without one, TOON; with `--json`, JSON matching the command's versioned schema, wherever it goes. | AXI 1, ADR 0004 | clerical: out.toon-valid, out.json-valid; new: json-schema (pytest) |
| CLI-4 | Exit codes MUST be 0 (success, including no-op), 1 (error), 2 (usage error, including any unknown flag, command or argument). No other codes. | AXI 6, ADR 0004 | clerical: exit.unknown-flag, exit.success |
| CLI-5 | A failure MUST print `error` with `code`, `message` and `hint` on stdout in the selected format, and one line on stderr. The hint SHOULD be a complete command that fixes it. | AXI 6, 9 | clerical: err.structured; new: error-hint (pytest: every error code has a hint) |
| CLI-6 | An unknown flag MUST name the bad flag and list the valid ones; a known misspelling or renamed flag or command MUST name the replacement. | AXI 6 | new: unknown-flag-names (clerical) |
| CLI-7 | Bare `aw` MUST show the home view (section 3.3), never help. Bare `aw <module>` MUST show that module's home. | AXI 8, ADR 0004 | clerical: home.bare-run; new: module-home (pytest over the tree) |
| CLI-8 | Every command MUST have `--help` with usage, args, flags with defaults, who may run it, 1 to 3 examples, exit codes. `--help` MUST always exit 0, even with other bad flags. | AXI 10, clig.dev | clerical: help.example; new: help-complete (pytest over the tree) |
| CLI-9 | Every command MUST be listed in the command tree (`aw commands`), and the tree MUST be the only list of commands: help, the generated skill and the checker config come from it. | ours (fixes herdr-voice drift) | new: tree-complete (pytest: the parser and the tree agree) |
| CLI-10 | Lists MUST show 3 to 5 fields by default, accept `--fields`, cut long text with its full size and `--full`, show `total` and `shown`, and say explicitly when empty. Default limit 100. | AXI 2-5, ADR 0004 | clerical: list.fields, list.truncate, list.totals, list.empty-state |
| CLI-11 | Text and TOON output SHOULD end with next-step hints (`help`): complete commands, with real ids, omitted when nothing useful follows. `--json` MUST NOT carry hints. | AXI 9, ADR 0004 | new: json-no-hints (clerical); review for relevance |
| CLI-12 | Mutations MUST be safe to repeat: repeating one exits 0 and says `(no-op)`. Creating commands MUST accept `--key` for deduplication. | AXI 6, ADR 0004 | new: idempotent (pytest: run each mutation twice) |
| CLI-13 | Every mutating command MUST accept `--dry-run`: validate fully, change nothing, print what would happen. | clig.dev, ADR 0004 | new: dry-run-no-change (pytest: store unchanged) |
| CLI-14 | Color only on a terminal and never with `NO_COLOR` set. No animation, no spinners on stdout. | clig.dev | clerical: out.no-ansi |
| CLI-15 | A closed stdout (EPIPE) MUST exit 0 without a traceback. | AXI | new: epipe (clerical) |
| CLI-16 | `-V` and `--version` MUST print the bare version and exit 0 within 100 ms, without contacting the service. `-v` is NOT verbose. | AXI 10 | new: version-fast (clerical) |
| CLI-17 | The home view SHOULD render in 150 ms and MUST render in under 300 ms (p95, service up, warm, D83), and MUST still exit 0, with a degraded view, when the service is down. | ours (hooks run it) | new: home-latency (pytest, benchmark marker) |
| CLI-18 | Grammar MUST be `aw <module> <verb> <args> <flags>`; top-level aliases only from the fixed list in 4.1. | ours, herdr-voice gap | new: grammar (pytest over the tree) |
| CLI-19 | Identity MUST come only from `AW_INSTANCE`, `AW_AGENT`, `AW_WATCHER` and the working directory, plus the sub-agent id in `aw-sub --as <id>` (D99); never from a token, and `aw` has no identity flag. `aw whoami` and the home view MUST show it. | D21, D80, D99 | pytest |
| CLI-20 | Permissions MUST depend on how the identity relates to the item (recipient, author, participant) and, where the rule is about the kind, on the kind of identity (owner, named agent, sub-agent, watcher); never on a role name. | ours, principle 1, D84 | pytest (permission matrix) |
| CLI-21 | Output MUST never include output of a dependency (a traceback, an HTTP body) unless `--debug`; errors are translated at the boundary. | AXI 6 | review; pytest for the service-down path |
| CLI-22 | Help, hints and errors SHOULD be plain, short sentences; examples MUST be real commands that run against the test fixture. | ours | new: examples-run (pytest runs every example with `--dry-run`) |

## 3. Discoverability

### 3.1 The path an agent takes

Each layer is small and points to the next one. No layer repeats the full command list, so nothing goes stale.

```
  layer                          where it comes from            what it gives
  -----------------------------  -----------------------------  ------------------------------------
  1 team prompt (team.md)        starter, owned by the instance "use aw; run `aw` first; `aw help
                                                                 <cmd>`" (5 lines, no command list)
  2 bootstrap                    runner, at session start,      the home view (live), within a token
                                 resume, compaction, wake       budget, plus the memory index
  3 bare `aw`                    the same renderer as 2         live state + next commands, for the
                                                                 acting identity
  4 `aw <module>`                module home                    that module's live state + its verbs
  5 `aw <cmd> --help`            the command tree               flags, defaults, who, 1-3 examples
  6 `aw help --all`,             the command tree               every command, text or machine-
    `aw commands --json`                                         readable
  7 errors                       error table (4.13)             what failed + the fixing command
  8 skill / AGENTS snippet       generated from the tree        static usage for harnesses that load
                                 (`aw help --skill`)             skills; stale check in CI
```

An agent woken with an item usually needs only layer 2 (the turn prompt carries the items that woke it, and the
home view shows the rest) and layer 5 for the command it has not used yet.

### 3.2 One source for bootstrap and home

The runner's bootstrap and bare `aw` MUST use one renderer: `aw home`. The runner (in Claude Code, its
`SessionStart` hook) runs

```
aw home --budget 1200 --context bootstrap
```

and appends the memory provider's `bootstrap(agent, reason)` text (D38) after it. `--context bootstrap` only adds a
one-line preface ("You are @em in my-app. This is your aw home view; run `aw` again any time."). Everything else is
the same output an agent gets from bare `aw`, so what the runner injects and what the agent sees when it looks
again never disagree.

`--budget <tokens>` cuts sections from the bottom of a fixed priority order (identity, inbox, waiting on owner,
due schedules, sub-agents, team, phase, hints) and says what it cut ("3 more sections: `aw`"). Tokens are estimated
as characters / 4.

The turn prompt (architecture section 6, step 3) carries the items that woke the agent, rendered by the same item
renderer as `aw inbox read`, in TOON.

### 3.3 The home view

The home view is tailored to the acting identity. It MUST start with `bin` and `description` lines (AXI 8), then the
identity, then live state, then hints. Sections with nothing in them collapse to one line with a count of 0.

Named agent (TOON, as an agent sees it):

```
bin: aw
description: agent-works CLI - inbox, threads, decisions, schedules and status for this team
you:
  handle: @em
  title: Engineering Manager
  instance: agent-works
  status: active
  doing: Planning slice 2
project:
  name: agent-works
  mode: project
  phase: build (since 2026-12-30)
  brief: docs/project/README.md
  status: docs/project/status.md
inbox:
  total: 3
  items[3]{id,kind,author,subject,age}:
    i214,message,@owner,Plan slice 2 first,2h
    i219,event,watcher:github,"CI failed: lint on #12",14m
    i220,message,@om,Daily metrics,5m
waiting_on_owner:
  decisions: 1 (oldest i180, 1d)
  todos: 0
schedules_due_24h[1]{id,due,text}:
  s7,"fri 09:00",Report on the flaky test
subagents[1]{handle,role,doing,since}:
  @em/ae15a2,builder,Implement aw inbox,40m
help[3]:
  - aw inbox read i214
  - aw inbox done i219
  - aw help --all
```

Owner (text, on a terminal):

```
aw - agent-works CLI     instance agent-works     you: @owner    phase: build (since Dec 30)

Waiting on you
  decisions  2   oldest i180 "Use TOON for non-terminal output?" (@em, 1d)
  to-dos     1   i201 "Add the PyPI token as a secret" (@em, 3h)
  messages   1   i222 from @om "Weekly process review" (10m)

Team
  @em  Engineering Manager   active   Planning slice 2           subs: @em/ae15a2 (builder)
  @om  Operations Manager    idle     -                          next wake: s3 in 2h

Schedules in the next 24h: 2   (aw schedule list --all)
Service: up 3d   core: 0.1.0 + 2 local commits

Next
  aw decision answer i180 <option>   answer the oldest decision
  aw thread show i180                read it with its thread first
```

Service down: the view shows identity and instance from local files and one line `service: down` with the hint
`aw service start`, and exits 0. Not in an instance: it shows `bin`, `description`, "not inside an agent-works
instance" and the hints `aw whoami` and (later) `aw init`, and exits 0.

### 3.4 Module homes

`aw <module>` with no verb runs the module's default read verb, with its hints listing the other verbs:

| Bare | Runs |
|---|---|
| `aw inbox` | `aw inbox list` |
| `aw thread` | `aw thread list` |
| `aw decision` | `aw decision list` |
| `aw todo` | `aw todo list` |
| `aw post` | prints the three kinds with one example each (no state to show) |
| `aw status` | `aw status show` (the whole team) |
| `aw event` | `aw event list` |
| `aw schedule` | `aw schedule list` |
| `aw phase` | `aw phase show` |
| `aw metrics` | `aw metrics show` |
| `aw team` | `aw team list` |
| `aw service` | `aw service status` |
| `aw core` | `aw core status` |

### 3.5 The self-describing command tree

The parser is built from one declarative table in the code (`agent_works.cli.tree`). Each node has:

```
path          ["inbox", "done"]
summary       one line
args          [{name, required, repeat, kind: item_id|thread_id|schedule_id|agent|when|text|body}]
flags         [{name, short, type, default, help}]
who           [owner, agent, watcher]
mutates       true | false
outside       true when it changes something outside the store (systemd units, venvs)
examples      [{cmd, says}]                    1-3, run by CLI-22
list          {items: "/items", total: "/total", fields: [...], empty_text: "0 unread items"}  (lists only)
schema        "aw.inbox.done/1"
alias_of      ["thread", "new"]               (aliases only)
hints         {"complete": ["todo", "done"]}  near misses that produce a "did you mean" error
since         "0.1.0"; deprecated: {in, use}  (section 7)
```

`aw commands` prints the tree (TOON by default off a terminal, `--json` for the schema `aw.commands/1`);
`aw commands inbox done` prints one node. `aw help --all` renders the whole tree as compact text (one line per
command, grouped by module). `--help` renders one node. The checker config, the skill and the reference tables in
the OpenSpec spec are generated from it (section 8), so a command cannot exist without being listed, described and
checked.

### 3.6 Generated skill and AGENTS snippet

`aw help --skill` prints a SKILL.md (frontmatter `name: aw`, `description`), made from the tree and the static part
of the home view, with live state stripped: what `aw` is, the grammar, identity, output modes, the twenty most-used
commands with one example each, and "run `aw` for live state". It is committed upstream at `skills/aw/SKILL.md`;
`just cli-skill-check` regenerates it and fails when the committed copy differs. Instances get it as a starter (a
harness that loads skills from the project can use it); the team prompt MUST NOT copy it.

## 4. Global conventions

### 4.1 Grammar and aliases

`aw <module> <verb> <args...> <flags...>`. Modules are singular nouns, except `post` (kept from the sketch: "post an
update" reads naturally and groups the three owner-facing kinds) and `metrics` (a name, not a count). Flags MAY come
anywhere after the verb. `--` ends flags.

Top-level aliases are allowed only when the command is in nearly every agent turn and the noun-verb form adds no
information. The list is fixed; adding one needs a decision:

| Alias | Same as | Why |
|---|---|---|
| `aw send` | `aw thread new` | the commonest write; "send a message" is what agents try first |
| `aw reply` | `aw thread reply` | the second commonest write |
| `aw read` | `aw inbox read` | reading the items that woke it is in almost every agent turn, and "read" means one thing here |
| `aw whoami` | `aw home --only you` | the name every agent tries |
| `aw help` | `--help`, `aw help --all` | standard |

Aliases are full commands in the tree (`alias_of`), share their target's help and schema, and never go away.
Synonyms that are not aliases are **near misses**: usage errors that name the right command (CLI-6), so the tree
stays small and agents still self-correct in one turn. The starting list, in the tree's `hints` (D79):

| Typed | Hint |
|---|---|
| `aw done <id>` | `aw inbox done <id>`; for a to-do's recipient also `aw todo done <id>` (ambiguous, so not an alias) |
| `aw message`, `aw msg`, `aw tell` | `aw send <to> <body>` |
| `aw ask`, `aw ask-owner` | `aw post decision <question> --option ... [--to <@agent>]` |
| `aw list`, `aw ls`, `aw messages` | `aw inbox` |
| `aw update <text>` | `aw post update <text>` |
| `aw status <state>` | `aw status set <state>` |
| `aw decide <id>` | `aw decision answer <id> <option>` |
| `aw todo complete` | `aw todo done` |

**Usage errors are a metric.** Every usage error (`unknown_command`, `unknown_flag`, `missing_arg`) is counted by
what was typed (command path and flag, never argument values) and by acting identity. The Operations Manager
curates it: a near miss that agents keep hitting becomes an alias, or a clearer hint, as a process change (D79).
The benchmark (section 8.3) shows the same before a release.

### 4.2 Identity

Resolved as in architecture.md section 3, plus watchers:

```
instance:  AW_INSTANCE  >  --instance <name>  >  walk up from cwd  >  git common dir  >  error not_in_instance
acting:    AW_WATCHER set  -> watcher:<name>
           AW_AGENT set    -> named agent @<handle> (must exist in team.toml, else error unknown_agent)
           + aw-sub --as <id> -> its sub-agent @<handle>/<label>; the service takes the type from its own
                              record and applies that type's grants (D99; section 5, 6.7a)
           neither         -> @owner
```

`--instance <name>` looks the name up in `~/.config/agent-works/instances.toml`, for the owner outside a project
directory. `aw` has no flag for the acting identity; only `aw-sub` names one, the sub-agent's (6.7a). `aw whoami`
shows the result and how it was found:

```
you: @em (Engineering Manager), named agent     from AW_AGENT
instance: agent-works   /home/agent/projects/agent-works   from AW_INSTANCE
service: up   socket $XDG_RUNTIME_DIR/agent-works/agent-works/aw.sock
core: 0.1.0 + 2 local commits (path:~/projects/agent-works-core)
memory: ~/.local/state/agent-works/agent-works/agents/em/memory
```

The global `aw` hands off to the instance's venv (D37) after finding the instance; `aw whoami` shows which core ran.

### 4.3 Global flags

| Flag | Default | Meaning |
|---|---|---|
| `--json` | off | JSON, the stable contract (4.4) |
| `--format text\|toon\|json` | by terminal | force a mode; `--json` is `--format json` |
| `--fields a,b` | per command | fields of list items and detail views; `--fields all` for every field |
| `--full` | off | do not cut long text |
| `--limit n` | 100 | items in a list; `--all` lifts it and includes consumed items where the command says so |
| `--instance <name>` | resolved | pick an instance from the registry |
| `--debug` | off | debug lines on stderr, dependency output included |
| `-h`, `--help` | | help for the command, exit 0 |
| `-V`, `--version` | | bare version, exit 0 |

Mutating commands also take `--dry-run`; creating commands take `--key` (4.10).

### 4.4 Output modes

| Mode | When | For |
|---|---|---|
| text | stdout is a terminal | the owner; aligned columns, color for states, Markdown bodies as is |
| TOON | stdout is not a terminal | agents (harness shells have no terminal); about 40% fewer tokens than JSON, parses into the same data |
| JSON | `--json` | scripts and tests; the same schemas as the service API the UI uses; no hints |

Why not JSON for agents: AXI's benchmarks and herdr-voice show TOON costs fewer tokens and agents read it as well.
Why not text for agents: text is not parseable and drifts; TOON is data. Why keep text: the owner reads it. The
conversion happens at the output boundary: every command builds one data object; the three renderers only format
it, so modes cannot disagree on content.

JSON: every top-level object has `"schema": "aw.<path>/<major>"` (section 7). Times are ISO 8601 with offset; ages
are derived only in text and TOON. Ids are strings with their prefix.

TOON: the data object plus `help` (a list of commands). Times in TOON are short and local ("fri 09:00", "2h") with
the full timestamp in `--fields all`.

### 4.5 Fields, truncation, totals, empty states

- Lists show 3 to 5 fields by default, named in each command's reference. `--fields` picks others; an unknown field
  is a usage error listing the valid ones.
- Text in lists is cut at 100 characters; in detail views (`inbox read`, `thread show`) bodies are cut at 1500.
  A cut value ends with `... (+2,340 chars, aw thread show t42 --full)` in text and TOON. In JSON the item carries
  `"truncated": {"body": 3840}` (field to full size). Nothing is ever silently omitted (AXI 3).
- Every list has `total` (matching the filter) and `shown`. When `shown < total`, a hint says how to see more.
- Empty lists say so with a definite sentence that names the scope, for example `0 unread items in @em's inbox` or
  `0 open decisions waiting on @owner`. The tree's `empty_text` holds the leading phrase for the checker.
- Pre-computed aggregates where cheap: counts by kind in `inbox list`, the oldest open decision's age, "subs: 2
  running" in status.

### 4.6 Next-step hints

Text and TOON end with `help` (text: "Next"): 1 to 3 complete commands with real ids, chosen by state: the oldest
unread item after a list, `aw reply <thread>` after reading a message, `aw inbox done <id>` after reading an event,
`--limit`/`--full` when something was cut, the fixing command after an error. Omitted when the output is complete
in itself (`aw --version`, `aw phase set`). Never in JSON.

### 4.7 Markdown bodies

Bodies are GitHub-flavoured Markdown, stored raw (D41). `aw` never renders them:

- text: printed as is, indented under the item header; no color inside bodies.
- TOON: a string field `body` (escaped newlines, valid TOON).
- JSON: `body` as a raw string, plus `body_format: "gfm"`.

Subjects, option labels and status lines are plain text, one line; a newline in them is a usage error (`bad_value`).
The body size limit (instance config, default 16 KiB) is checked before sending; over it, error `body_too_large`
with the hint to put the content in a file or PR and link it.

### 4.8 Bodies from stdin and files

A body argument is either literal text, `-` (read stdin to EOF), or `--body-file <path>`. `aw` never reads stdin
without `-` (CLI-1). Agents SHOULD use a quoted heredoc for anything with backticks or several lines; help shows it:

```
aw reply t42 - <<'EOF'
Done. `aw inbox` now cuts long subjects; see #14.
EOF
```

### 4.9 Ids

| Thing | Form | Example |
|---|---|---|
| thread | `t<n>` | `t42` |
| item (message, update, decision, todo, event) | `i<n>` | `i108` |
| scheduled message | `s<n>` | `s7` |
| named agent, owner | `@<handle>`; bare accepted as input | `@em`, `@om`, `@owner` |
| sub-agent | `@<parent>/<label>`; the label is unique only within its parent | `@em/ae15a2` |
| phase, metric | name | `build`, `decisions_waiting` |

Short sequential integers per table: easy to type and read, no collisions. One prefix for all items, because kinds
share one table and the kind is always shown next to the id. Input also accepts a bare number where the argument
has one kind (`aw decision answer 108`) and `thread:42` (the reference form in bodies, D41). A wrong prefix is error
`wrong_kind` naming the right command (`i108 is a decision; aw decision answer i108 <option>`). Where a thread is expected,
an item id means its thread (`aw reply i108 ...` replies in i108's thread).

Handles (D82): output, help, examples, docs and bodies write `@em`, in all three modes (`"author": "@em"` in JSON).
Input also accepts the bare form, so `aw send om ...` works. Names in config or the system stay bare: env vars
(`AW_AGENT=em`), the `AW-Agent` header, `team.toml` keys (`[agents.em]`), file and unit names (`roles/em.md`,
`agent-works-runner@<i>-em`). `watcher:<name>` is a source, not a handle, and has no `@`.

### 4.10 Idempotency, `--key`, `--dry-run`

- Consuming and state changes are idempotent: `aw inbox done i108` twice gives `i108: done (no-op)`, exit 0.
- A different repeat is an error: deciding an already decided decision with another answer is `already_decided`
  (hint: reply in the thread).
- Creating commands (`send`, `reply`, `post *`, `schedule add`, `event emit`) accept `--key <k>`: the same author
  and key within 7 days returns the existing id with `(no-op)`; the same key with a *different* request is
  `key_conflict` (exit 1, naming the existing id), because silently returning an unrelated item hides bugs (D91).
  `event emit` uses it as the dedup key (source + key) that architecture section 7 asks for.
- `--dry-run` on every mutating command: full validation against the service (ids exist, permissions, resolved
  times), then prints what would happen, prefixed `dry run:`, exit 0. For `outside` commands (`service`, `team
  start|stop|restart`, `core sync|checkout|use`, `init`) it prints the systemd, git or uv actions it would take.

### 4.11 Time input (`aw schedule`)

Times are in the instance time zone (`instance.toml` `[schedule] timezone`, default the system's). Output always
echoes the resolved absolute time and the distance ("fri 2027-01-08 09:00 CET, in 2d 3h").

| Input | Means |
|---|---|
| `30m`, `2h`, `1d`, `1h30m` | from now |
| `09:00` | next 09:00 (today or tomorrow) |
| `tomorrow`, `fri`, `friday` | that day at `default_time` (instance config, default 09:00) |
| `tomorrow 14:00`, `fri 09:00` | that day and time; a weekday means the next one, never today |
| `2027-01-08`, `2027-01-08 09:00` | that date (and time) |
| `2027-01-08T09:00:00+01:00` | ISO 8601 with offset |

Repeat with `--every`: an interval `2h` (at least 15m), `day`, `weekday` (Mon-Fri), or a weekday list `mon,thu`.
The time of day comes from `<when>`. `--until <when>` or `--count <n>` end it. No cron syntax in v1. A time in the
past is `bad_time`; an ambiguous one (a DST gap) is `bad_time` naming both readings. Deliveries missed while the
service was down are delivered once when it starts, not once per missed slot.

### 4.12 Errors

Shape, in TOON (text is the same fields as lines; JSON adds `"schema": "aw.error/1"`):

```
error:
  code: not_found
  message: no item i999 in agent-works
  hint: aw inbox list --all
```

Optional fields: `detail` (more context), `valid` (valid flags or values), `did_you_mean`. Stderr gets one line:
`aw: not_found: no item i999 in agent-works`.

Validation happens before calling the service where it can (flags, ids, times, sizes), so usage errors are fast and
never half-applied.

### 4.13 Error codes

| Code | Exit | When | Hint (example) |
|---|---|---|---|
| `unknown_command` | 2 | no such command | `did you mean: aw send` / `aw help --all` |
| `unknown_flag` | 2 | no such flag | `valid: --kind, --author, --all, ...`; renamed: `--to-agent is now --to` |
| `missing_arg` | 2 | required argument missing | the usage line |
| `bad_value` | 2 | wrong type, bad option, newline in a subject | valid values |
| `bad_time` | 2 | unparsable, past or ambiguous time | the accepted forms |
| `not_in_instance` | 1 | no instance found | `cd <project>` or `aw --instance <name>`; `aw whoami` |
| `unknown_agent` | 1 | handle not in team.toml | `aw team list` |
| `service_down` | 1 | socket missing or refused | `aw service start` |
| `not_found` | 1 | id does not exist | a list command |
| `wrong_kind` | 1 | id of the wrong kind | the command for that kind |
| `forbidden` | 1 | identity may not run this (section 5) | who can, and what to do instead |
| `already_decided` | 1 | different answer to a decided decision | `aw reply i180 -` |
| `body_too_large` | 1 | body over the limit | put it in a file or PR and link it |
| `schema_unsupported` | 1 | `--api-version` major not served | the served majors |
| `core_mismatch` | 1 | CLI and service versions incompatible | `aw core sync && aw service restart` |
| `already_initialised` | 1 | `aw init` where a different instance exists | `aw starter add`, `aw core checkout` |
| `internal` | 1 | a bug | `aw ... --debug`, then file an issue |

Exit codes are listed in every `--help` ("Exit: 0 ok or no-op, 1 error, 2 usage").

### 4.14 Other conventions

- `NO_COLOR` and a non-terminal disable color; `TERM=dumb` too.
- EPIPE: exit 0, no traceback (`aw inbox list | head -3` is fine).
- `--version`: `0.1.0`, nothing else. `aw core status` gives the details.
- Startup: lazy imports; the client does not import the service code. Targets (D83): `--version` 100 ms, `--help`
  150 ms, home view 150 ms p95 (warm, service up) with 300 ms the hard limit. Measured on the box: interpreter start
  10 ms, with the modules the CLI needs 50 ms, the hand-off to the instance venv one more start (~50 ms).
- Time out talking to the service after 5 s with `service_down` (hint `aw service status`).

### 4.15 Agents named in full

A handle is short and easy to mistype (`@em` and `@om` differ by one letter), and a message to the wrong agent fails
silently. So (D76):

- **Every write names its recipients in full**, as handle and title: `send`, `reply`, `post *`, `schedule add`,
  `event emit`, `decision answer` and `todo done` (which notify the author).
  `sent: i223 to @om (Operations Manager), new thread t51`. In JSON, `recipients` is a list of `{handle, title}`
  (`{"handle": "@om", "title": "Operations Manager"}`).
- **Detail views** (`thread show`, `inbox read`, `decision show`) name authors and recipients as
  `@em (Engineering Manager)`.
- **A sub-agent's write** (D81) is authored by its parent and says so: `@em (via ae15a2, builder)`; in JSON the item
  has `"author": "@em"` and `data.via: {label, type}` (the harness agent id when there is no label). Until the
  runner has reported the sub-agent, the type is missing: `@em (via ae15a2)` (D99).
- **Compact lists** (`inbox list`, the home view's inbox rows) show the handle only, to save tokens; `--fields`
  adds `from_title`. The home view's team section always shows both.
- The owner is `@owner`, with no title.

## 5. Permissions by relationship

What an identity may do with an item depends on how it relates to the item (D84): the recipient answers and
completes, the author withdraws, a recipient consumes its own row, participants reply. Rules by kind of identity
(owner, named agent, sub-agent, watcher) stay only where the rule is about the kind. Role-based limits ("only the
OM sets the phase") belong in the team prompt and role prompts, which the instance owns and can change
(principle 1, 4). Permissions are guard rails: anyone on the machine without `AW_AGENT` is the owner (an open
question in [open.md](open.md)).

| Command | Owner | Named agent | Sub-agent, through `aw-sub` (grant, D81, D99) | Watcher |
|---|---|---|---|---|
| `home`, `whoami`, `help`, `commands`, all `list`/`show`/`status` reads | yes | yes | `read` | yes |
| `inbox list`, `read` (own inbox) | yes | yes | `read`, the parent's, never consuming | no |
| `inbox done`, `important` (own inbox) | yes | yes | no | no |
| `inbox list --of <@agent>` (read-only, never consumes) | yes | no | no | no |
| `send` | to named agents | to `@owner` and named agents | `send`, as its parent | no |
| `reply` | in threads it takes part in | in threads it takes part in | `reply`, as its parent | no |
| `post update` | no (uses `send`) | yes, to `@owner` | `post`, as its parent | no |
| `post decision`, `post todo` | to a named agent (`--to` required) | to `@owner` (default) or a named agent | `post`, as its parent | no |
| `decision answer`, `todo done` | its recipient | its recipient | no | no |
| `decision withdraw`, `todo withdraw` | its author, while open | its author, while open | no | no |
| `status set`, `status sub start/done` | no | own status only | no | no |
| `status sub progress` | no | for its own subs | `progress`, its own line (`aw-sub ... status progress`) | no |
| `event emit` | yes (testing) | yes | no | yes |
| `schedule add` | yes, `--to` required | to self (default) or another named agent | no | no |
| `schedule cancel` | any | ones it authored or that target it | no | no |
| `phase set`, `metrics record` | yes | yes | no | `metrics record` only |
| `team start/stop/restart/wake`, `service *`, `core sync/checkout/use` | yes | yes, with `--reason` | no | no |
| `init`, `open` | yes | no | no | no |

Why these:

- **The recipient answers and completes.** A decision or to-do is a question or a task for one identity, usually
  `@owner`; any named agent may ask another (`@em` asks `@om` which metric gates releases, with `aw post decision
  --to @om`). So whoever it is addressed to settles it, and nobody else can, not even the owner. The owner's queues
  in the UI show what is addressed to `@owner`; decisions and to-dos between agents appear in those agents' inboxes
  and threads.
- **The author withdraws.** An author that finds its open decision or to-do moot withdraws it with a reason, so
  the recipient's queue does not fill with stale items. This adds a consumed state `withdrawn`.
- **A recipient consumes only its own row** (D72), and **participants reply** in their threads.
- **The owner does not post updates**: an update is an agent's FYI to the owner; the owner uses `send`.
- **Agents may operate the team and the core** because the OM changes and deploys the core (D37). An agent's
  `--reason` becomes an `update` to the owner ("@om restarted the service: deploy local patch abc123"), so nothing
  operational happens unseen.
- **`--of`** lets the owner investigate ("why didn't @om answer?") without consuming the agent's items.
- **Watchers** run under the watcher process with `AW_WATCHER=<name>` (and `AW_INSTANCE`), act as
  `watcher:<name>`, and may only emit events and record metrics.
- **`init` and `open` are the owner's**: they set up the instance and log the owner's browser in.

**Harness sessions without `AW_AGENT` (D56, amended by D84).** An interactive harness session the owner starts in
the project has no `AW_AGENT`, so it would act as the owner. When `aw` sees a harness (`CLAUDECODE`, `CODEX_*`) and
no `AW_AGENT`, answering a decision or completing a to-do addressed to `@owner`, and `inbox list --of`, fail with
`forbidden` and the hint "answer in the UI, or set AW_OWNER=1 if this really is you". Everything else works as the
owner. The UI does not go through `aw`, so this guard does not cover it (section 9.1; decided: [api.md](api.md)
3.2, D59).

**Sub-agents (D80, D81, D99).** Sub-agents inherit their parent's environment, so on their own `aw` sees them as
the parent. So a sub-agent does not use `aw`: it uses `aw-sub --as <id> <command>` (6.7a), a separate command with
only what a sub-agent may ever do. In Claude Code the runner installs a `PreToolUse` hook (`Bash|Monitor`) that only
allows or denies, never rewrites, from the command text and the real `agent_id`: a sub-agent's line containing
`aw` is denied with the hint "use `aw-sub --as ae15a2 ...`", a sub-agent's `aw-sub --as` with another id is
denied, and a parent's line containing `aw-sub` is denied; everything else goes to the normal permission rules.
`aw-sub` sends the id to the service, which takes the type from its own record of the sub-agents the runner
reported and applies that type's grants from `team.toml`:

```
[agents.em.subagents]
default = ["read", "progress"]
builder = ["read", "progress", "reply"]
fork    = ["read", "progress", "reply", "send", "post"]
```

- `read`: inbox, threads, status, schedules; it never consumes (D55), so a sub-agent cannot drop its parent's work.
- `progress`: its own progress line under the parent's status (`@em/ae15a2 (builder): running tests`).
- `reply`, `send`, `post`: writes on the parent's behalf, always attributed as `@em (via ae15a2, builder)` (author
  `@em`, `data.via`).
- Never, whatever the grants: answering decisions, completing to-dos, consuming the parent's inbox, team, service
  and core operations, `init`, `open`.

`post` reaches the owner, so it is in no default except `fork`; the owner decides per instance (a caveat to
principle 5), and the Operations Manager tunes the grants (principle 4). A command without a grant fails with
`forbidden` and the hint "report to your parent; it posts for you". The rights are set in config, never carried in
the context. An id the service does not know yet (the runner's report can lag the first call, or the harness has no
stream) gets the `default` grants and no type; it never errors. Harnesses without such a hook stay
prompt-enforced: the team prompt tells sub-agents to use `aw-sub`, and the service behaves the same.

Still open (D99): the service does not verify the id, the hook does; and a script or program the sub-agent runs
that calls plain `aw` inside acts as the parent, because the hook sees only the command line. A per-call ticket or
agents under a separate Unix user would close it ([open.md](open.md)).

## 6. Command reference

Each entry: synopsis, flags beyond the global ones, behaviour, a sample in the mode noted, a JSON sketch, errors,
examples. Common errors (`not_in_instance`, `service_down`, `unknown_flag`, `forbidden`) apply everywhere and are
not repeated. JSON sketches omit `schema`.

### 6.1 `aw home`, `aw whoami`

```
aw [home] [--budget <tokens>] [--context bootstrap] [--only you|inbox|waiting|schedules|team]
aw whoami
```

Home view (3.3). `--budget` default: none for bare `aw`; the runner passes one. `--only` prints one section.
`whoami` is `home --only you` with the resolution details (4.2). Run by a sub-agent as `aw-sub --as ae15a2 whoami`
(6.7a), `you` is `@em/ae15a2` with its type (once known) and grants.

JSON: `{you: {handle, title, kind, instance, found_by, memory_dir, grants?}, project: {name, mode, brief, status,
phase: {name, since}}, inbox:
{total, items[]}, waiting_on_owner: {decisions, todos, oldest}, schedules_due: [], subagents: [], team: [],
service: {state, core}}`.

Examples: `aw`, `aw home --budget 800`, `aw whoami --json`.

### 6.2 `aw inbox`

```
aw inbox [list] [--kind message,event,...] [--author <@agent>] [--important] [--all] [--of <@agent>]
aw inbox read <id> [--keep]
aw inbox done <id>... [--dry-run]
aw inbox important <id> [--off] [--dry-run]
```

- `list`: unconsumed items addressed to you, oldest first, important first. Fields: `id, kind, author, subject, age`
  (`important`, `thread`, `body` via `--fields`). Counts by kind in the header. `--all` includes consumed items.
- `read`: the item in full (body cut at 1500) with its thread id and the last two items before it. Consumes a
  `message` or `update` (marks it read for you) unless `--keep`. A decision or to-do is shown, not consumed.
- `done`: consumes items: message/update read, event handled; for its recipient, a to-do done. Several ids in one
  call.
  A decision cannot be consumed here (`wrong_kind`, hint `aw decision answer`).
- `important`: marks or unmarks.

```
$ aw inbox                      (agent, TOON)
inbox:
  of: @em
  total: 3
  shown: 3
  by_kind:
    message: 2
    event: 1
items[3]{id,kind,author,subject,age}:
  i214,message,@owner,Plan slice 2 first,2h
  i219,event,watcher:github,"CI failed: lint on #12",14m
  i220,message,@om,Daily metrics,5m
help[2]:
  - aw inbox read i214
  - aw inbox done i219
```

Empty: `0 unread items in @em's inbox` and the hint `aw schedule list` (what will wake you next).

JSON: `{of, total, shown, by_kind: {}, items: [{id, kind, author, subject, created_at, thread, important}]}`.
`done`: `{results: [{id, state, noop}]}`.

Errors: `not_found`, `wrong_kind` (done on a decision), `forbidden` (`--of` as an agent, `done` as a sub-agent).

Examples: `aw inbox --kind event`, `aw inbox read i214`, `aw inbox done i219 i221`.

### 6.3 `aw thread`, `aw send`, `aw reply`

```
aw thread [list] [--with <@agent>] [--open] [--all]
aw thread show <thread|item> [--last <n>] [--full]
aw thread new <to>[,<to>...] <body|-> [--subject <s>] [--important] [--body-file <p>] [--key <k>] [--dry-run]
aw thread reply <thread|item> <body|-> [--to <@agent>,...] [--important] [--body-file <p>] [--key <k>] [--dry-run]
aw send   = aw thread new
aw reply  = aw thread reply
```

- `list`: threads you take part in, latest activity first. Fields: `id, subject, with, last, open` (`open` = count
  of unconsumed items for you).
- `show`: the thread's last 10 items (`--last`), oldest first, bodies cut at 1500. It never consumes anything
  (D55): a message leaves your inbox only through `aw inbox read` or `aw inbox done`, so looking up context cannot
  drop work. Unread items are marked `[new]`. Given an item id, shows that item's thread, with the item marked.
- `new` (`send`): a new thread with one `message`. Subject defaults to the body's first line, cut to 72
  characters. `<to>` is `@owner` or a handle (`@om`; bare `om` is accepted); several are comma-separated.
- `reply`: a `message` in the thread, to every other participant unless `--to`. The owner replying to an
  agent's decision thread is a message, not an answer (hint: `aw decision answer`).

```
$ aw thread show t42            (owner, text)
t42  Plan slice 2 first   @owner, @em (Engineering Manager)   4 items

i180  decision  @em  1d   [open]
  Use TOON for non-terminal output?
  We need one default for agents. TOON saves about 40% of tokens ...
  Options:  a) TOON   b) JSON   c) plain text      (or free text)

i214  message  @owner  2h
  Let's settle the output first; then plan.

i223  message  @em  1m   [new]
  Agreed. Waiting on i180.

Next
  aw decision answer i180 a
  aw reply t42 -
```

JSON (`show`): `{thread: {id, subject, participants, created_at}, total, shown, items: [{id, kind, author,
created_at, body, state, options?, answer?}]}`. `new`/`reply`: `{thread, item, recipients, noop}`.

Errors: `unknown_agent`, `not_found`, `body_too_large`, `bad_value` (newline in subject), `forbidden` (owner
sending to `@owner`, a sub-agent without `send` or `reply`).

Examples:
`aw send @owner "Slice 1a is merged: #15"`, `aw send @om,@em "Release notes are in #16"`,
`aw reply t42 - <<'EOF' ... EOF`,
`aw thread show i214`.

### 6.4 `aw post`

```
aw post update   <body|-> [--thread <t>] [--subject <s>] [--important] [--key <k>] [--dry-run]
aw post decision <question> [--option <label>]... [--to <@agent>] [--body <text|->] [--thread <t>]
                 [--important] [--key] [--dry-run]
aw post todo     <text> [--to <@agent>] [--body <text|->] [--thread <t>] [--important] [--key] [--dry-run]
```

An update goes to `@owner`, from a named agent; the owner uses `send` instead. A decision or a to-do goes to
`--to`, default `@owner`: agents may ask each other (`@em` asks `@om` which metric gates releases), and only the
recipient answers or completes it (section 5). The owner may post one to a named agent, with `--to`. A sub-agent
with the `post` grant posts as its parent (D81). Without `--thread`, each opens a thread (subject: the update's
first line, the question, the to-do text). `decision`: 0 to 6 options, plain text, at most 80 characters each; a
free-text answer is always possible (D20), so the sketch's `--free-text` flag is dropped. The question and to-do
text are plain one-liners; context goes in `--body` (Markdown).

```
$ aw post decision "Use TOON for non-terminal output?" --option TOON --option JSON --body - <<'EOF'
...
EOF
posted: i180 decision in t42 (new thread), to @owner
options: a) TOON  b) JSON   free text allowed
help[1]:
  - aw decision list
```

JSON: `{item, thread, kind, recipients: [{handle: "@owner", title: null}], options: [{key: "a", label}], noop}`.

Errors: `bad_value` (more than 6 options, newline in a label), `missing_arg` (the owner without `--to`),
`forbidden` (the owner posting an update, a sub-agent without `post`), `unknown_agent`, `body_too_large`.

Examples: `aw post update "Merged #15; 1b next"`, `aw post todo "Add PYPI_TOKEN to repo secrets" --body
"Needed for the release job, see #20"`, `aw post decision "Which metric gates releases?" --to @om --option
"decisions_waiting" --option "ci_green_rate"`, the decision above.

### 6.5 `aw decision`

```
aw decision [list] [--all] [--by <@agent>]
aw decision show <id>
aw decision answer <id> [<option>] [--text <free text|->] [--dry-run]
aw decision withdraw <id> --reason <text> [--dry-run]
```

- `list`: the open decisions addressed to you, oldest first (for the owner, the owner's queue); `--by <@agent>` the
  open ones that agent posted (`--by` with your own handle: the ones you asked). Fields: `id, question, by, age,
  options` (option count); `to` with `--by`.
- `answer`: only the decision's recipient. `<option>` is a letter (`a`), a number (`1`) or the exact label.
  `--text` adds or alone gives a free-text answer. At least one is required (`missing_arg`). The answer goes to the
  author as a message in the thread, which wakes it. Same answer again: no-op. Different answer: `already_decided`.
- `withdraw`: the author closes an open decision as `withdrawn`; the recipient sees the reason in the thread.

```
$ aw decision                    (owner, TOON)
decisions:
  waiting_on: @owner
  total: 2
  shown: 2
  oldest_age: 1d
items[2]{id,question,by,age,options}:
  i180,Use TOON for non-terminal output?,@em,1d,3
  i231,Add a weekly process review?,@om,2h,2
help[2]:
  - aw decision show i180
  - aw decision answer i180 <option>
```

Empty: `0 open decisions waiting on @owner` (for an agent: `0 open decisions waiting on @em`).

JSON (`answer`): `{item, state: "decided", option: {key, label} | null, text, noop}`.

Errors: `wrong_kind` (not a decision), `already_decided`, `bad_value` (no such option; `valid` lists them),
`forbidden` (not the recipient, or a sub-agent).

Examples: `aw decision answer i180 a`, `aw decision answer i180 b --text "JSON, but only until TOON is stable"`,
`aw decision withdraw i231 --reason "the owner settled it in t50"`.

### 6.6 `aw todo`

```
aw todo [list] [--all] [--by <@agent>]
aw todo done <id>... [--note <text>] [--dry-run]
aw todo withdraw <id> --reason <text> [--dry-run]
```

As decisions: by default the open to-dos addressed to you (for the owner, the owner's queue); `--by <@agent>` the
open ones that agent posted. Only the recipient marks one `done`, which notifies the author with a message in the
thread (with `--note`); only the author withdraws. Fields: `id, text, by, age`. Empty: `0 open to-dos for @owner`.

Examples: `aw todo`, `aw todo done i201 --note "secret added"`.

### 6.7 `aw status`

```
aw status [show] [<@agent>]
aw status set <active|idle|blocked> [--doing <text>] [--dry-run]
aw status sub start <label> --role <role> <doing> [--dry-run]
aw status sub progress <label> <doing> [--dry-run]
aw status sub done <label> [--result <text>] [--dry-run]
aw status sub list [<@agent>] [--all]
```

- `show`: the team (or one agent): `handle, title, state, doing, since, subs`. One agent adds its running
  sub-agents and next scheduled wake.
- `set`: your own status. The runner also sets `active` and `idle` around turns; `blocked` and `--doing` are the
  agent's to set. `--doing` is plain text, at most 120 characters.
- Sub-agent status is automatic where the harness reports it (D80): in Claude Code the runner opens an entry when
  the stream says a sub-agent started (`task_started`, with its type and description) and closes it when it ends
  (`task_notification`), and closes any still open at the end of a run.
- **Labels are the first 6 characters of the harness's sub-agent id** (D85): the sub-agent whose Claude Code
  agent id is `ae15a2664aeb352c3` is `@em/ae15a2`. Nothing assigns or matches labels: the hook, the stream and
  Claude Code's own transcript (`subagents/agent-ae15a2664aeb352c3.jsonl`) all carry the same id. If two running
  sub-agents of one parent share a prefix, both are shown longer until they differ, as git shortens hashes. The
  role (the sub-agent type) is always shown next to it: `@em/ae15a2 (builder)`.
- `sub start`: only for harnesses without sub-agent events, where the parent reports by hand and picks the label;
  `--role` any word (builder, analyst, reviewer, tester, researcher are suggested in help, not enforced). Same label
  running with the same role: no-op.
- `sub progress`: a progress line, plain text, at most 120 characters, shown under the parent's status as
  `@em/ae15a2 (builder): running tests`. The parent names the label. A sub-agent with the `progress` grant (D81)
  sets its own with `aw-sub --as ae15a2 status progress <doing>` (6.7a).
- `sub done`: ends it; `--result` one line.

```
$ aw status                      (TOON)
team[2]{handle,title,state,doing,subs}:
  @em,Engineering Manager,active,Planning slice 2,@em/ae15a2 (builder)
  @om,Operations Manager,idle,"",0
help[1]:
  - aw status show @em
```

JSON: `{team: [{handle, title, state, doing, since, subs: [{handle, label, role, doing, started_at, source}]}]}`;
a sub's `handle` is `@em/ae15a2`, its `doing` the progress line, its `source` `runner` or `agent`.

Errors: `bad_value` (state, too long), `forbidden` (owner setting status, a sub-agent without `progress`),
`not_found` (sub label).

Examples: `aw status set blocked --doing "Waiting on i180"`, `aw status sub start rev15 --role reviewer "Review #15"` (a harness without sub-agent events),
`aw status sub progress rev15 "running tests"`, `aw status sub done rev15 --result "2 findings, fixed"`; as a
sub-agent: `aw-sub --as ae15a2 status progress "running tests"`.

### 6.7a `aw-sub` (for sub-agents)

```
aw-sub --as <id> [home] [--budget <tokens>]
aw-sub --as <id> whoami
aw-sub --as <id> inbox [list] [--kind ...] [--author <@agent>] [--all]       the parent's inbox
aw-sub --as <id> inbox read <id>                                             never consumes
aw-sub --as <id> thread [list] [--with <@agent>] [--open] [--all]
aw-sub --as <id> thread show <thread|item> [--last <n>] [--full]
aw-sub --as <id> decision [list] [--all] | decision show <id>
aw-sub --as <id> todo [list] [--all]
aw-sub --as <id> status [show] [<@agent>]
aw-sub --as <id> schedule [list] [--all] | schedule show <id>
aw-sub --as <id> status progress <doing> [--dry-run]                         grant progress
aw-sub --as <id> reply <thread|item> <body|-> [--body-file <p>] [--key <k>] [--dry-run]     grant reply
aw-sub --as <id> send <to> <body|-> [--subject <s>] [--body-file <p>] [--key <k>] [--dry-run]  grant send
aw-sub --as <id> post update|decision|todo ...                               grant post
aw-sub --as <id> help [<command...>] | commands
```

The command a sub-agent uses instead of `aw` (D99). Sub-agents inherit their parent's `AW_INSTANCE` and `AW_AGENT`,
so plain `aw` would act as the parent; `aw-sub` acts as the sub-agent.

- **`--as <id>` is required on every call**: the harness's sub-agent id or its 6-character label (`ae15a2`, D85).
  `aw-sub` sends it to the service as `AW-Subagent: <id>` ([api.md](api.md) 3). It sends no type: the service takes
  the type from the sub-agents the runner reported and ignores any the caller sends.
- **The tree holds only what a sub-agent may ever do**: the reads above, its own progress line, and `reply`,
  `send`, `post` (flags as in `aw`, 6.3, 6.4). It comes from the same command tree as `aw` (D46); each node says
  whether a sub-agent may run it. Reads never consume (D55). Decisions, to-dos, `inbox done`, team, service, core,
  `init` and `open` are not in it.
- **The writes need the type's grant** (D81). An id the service does not know yet gets `default` (`read`,
  `progress`) and is attributed `@em (via ae15a2)` without a type; once the runner reports it, its type's grants
  apply. An unknown id never errors and never gets more than `default`.
- Its help is short and written for sub-agents: what it is for, the commands above, and "anything else: report to
  your parent".
- In Claude Code the runner's hook checks that `--as` is the caller's own id (section 5), and a `SubagentStart`
  hook tells each sub-agent its id: "you are sub-agent ae15a2 (builder); use `aw-sub --as ae15a2`". Without hooks
  the team prompt says the same, less exactly.

```
$ aw-sub --as ae15a2 reply t42 "Tests pass on main."
replied: i231 in t42 to @owner, as @em (via ae15a2, builder)
$ aw-sub --as ae15a2 decision answer i180 b
code: unknown_command
message: aw-sub has no command "decision answer"
hint: report to your parent; it does that
```

Errors: `missing_arg` (exit 2, `--as` missing), `unknown_command` (exit 2, a command not in the tree, hint "report
to your parent; it does that"), `forbidden` (a write the type has no grant for, hint "report to your parent; it
posts for you"; `aw-sub` run without `AW_AGENT`, because only a named agent's sub-agents have one), and the errors
of the same command in `aw`.

Examples: `aw-sub --as ae15a2 status progress "running tests"`, `aw-sub --as ae15a2 inbox`,
`aw-sub --as ae15a2 thread show t42 --last 3`, `aw-sub --as ae15a2 reply t42 "Tests pass on main."`.

### 6.8 `aw event`

```
aw event emit <@agent> <type> [--source <s>] [--data <json|->] [--body <text>] [--key <k>] [--dry-run]
aw event [list] [--all] [--to <@agent>] [--source <s>] [--type <t>]
```

- `emit`: an `event` item for one named agent; wakes it. `--source` defaults to the acting identity
  (`watcher:github`). `--key` deduplicates per source. `--data` must be a JSON object, at most 16 KiB.
- `list`: open events (yours, or for the owner all). Fields: `id, to, source, type, age`.
- Events are handled with `aw inbox done <id>`.

JSON (`emit`): `{item, to, source, type, noop}`.

Errors: `bad_value` (data not a JSON object), `unknown_agent`.

Examples: `aw event emit @em ci_failed --source github --data '{"pr":12}' --key run-8812`,
`aw event --source github`.

### 6.9 `aw schedule`

```
aw schedule add <when> <body|-> [--to <@agent>] [--thread <t>] [--link <url>] [--every <rule>]
                [--until <when> | --count <n>] [--key <k>] [--dry-run]
aw schedule [list] [--all] [--to <@agent>]
aw schedule show <id>
aw schedule cancel <id> [--dry-run]
```

- `add`: a scheduled message (D39), to yourself by default (the owner must give `--to`). Delivered as a `message`
  marked with the schedule, in `--thread` or, for the first delivery, a new thread that later deliveries of a
  repeating schedule reuse (D40). Prints the resolved time.
- `list`: pending schedules you authored or that target you (owner: all), next due first. Fields: `id, due, to,
  text, every`.
- `cancel`: no-op if already cancelled.

Rename from the sketch: `aw schedule <when> <text>` became `aw schedule add`, because a bare module shows its list
and a time like `list` must never be guessed. The old form is a usage error with the hint
`aw schedule add 2h "..."`.

```
$ aw schedule add "weekday 09:00" "Daily check-in: CI, open PRs, inbox" --thread t42 --every weekday
error:
  code: bad_time
  message: "weekday" is a repeat rule, not a time
  hint: aw schedule add 09:00 "Daily check-in: CI, open PRs, inbox" --thread t42 --every weekday

$ aw schedule add 09:00 "Daily check-in: CI, open PRs, inbox" --thread t42 --every weekday
scheduled: s9 to @em (Engineering Manager), in t42
due: "fri 2027-01-01 09:00 CET (in 14h)", then every weekday
help[1]:
  - aw schedule list
```

JSON (`add`): `{schedule: {id, to, due_at, every, until, count, thread, link}, noop}`.

Errors: `bad_time`, `missing_arg` (owner without `--to`), `unknown_agent`, `not_found`.

Examples: `aw schedule add fri "Report on the flaky test" --link https://github.com/dafrick/agent-works/issues/9`,
`aw schedule add 2h "Check CI on #15"`, `aw schedule cancel s9`.

### 6.10 `aw phase`

```
aw phase [show]
aw phase set <name> [--note <text>] [--dry-run]
aw phase history
```

Names are lowercase words (`kickoff`, `build`, `stabilize`, `continuous`, or any). Same phase again: no-op.

```
$ aw phase
phase: build
since: 2026-12-30
note: Slice 1 started
help[1]:
  - aw phase history
```

Examples: `aw phase set stabilize --note "Roadmap slices 1-10 done"`, `aw phase history --json`.

### 6.11 `aw metrics` (slice 4)

```
aw metrics [show]
aw metrics show <name> [--since <when>]
aw metrics record <name> <value> [--label k=v]... [--key <k>] [--dry-run]
```

`show`: the latest value of each defined metric with its trend over the last 7 values (`decisions_waiting 2 (was
4)`). `record`: a number; names come from the instance's metric definitions (`not_found` lists them).

### 6.12 `aw team`

```
aw team [list]
aw team start|stop <@agent> [--reason <text>] [--dry-run]
aw team restart <@agent> [--fresh] [--reason <text>] [--dry-run]
aw team wake <@agent> [--reason <text>] [--dry-run]
```

- `list`: named agents from `team.toml` with runner state: `handle, title, runner, harness, enabled`.
- `start|stop|restart`: the agent's runner unit; `--fresh` starts a new session (a role edit takes effect,
  architecture section 6). `wake`: one turn now with no new item. `--reason` is required for agents (section 5).
  Starting a running agent: no-op.

Examples: `aw team`, `aw team restart @om --fresh --reason "role prompt changed in process-log 0007"`,
`aw team wake @em --dry-run`.

### 6.13 `aw service`, `aw core`

```
aw service [status]
aw service start|stop|restart [--reason <text>] [--dry-run]
aw core [status]
aw core sync [--reason <text>] [--dry-run]
aw core checkout [--path <dir>] [--from <git url>] [--ref <tag|branch>] [--reason <text>] [--dry-run]
aw core checkout --worktree-of <repo> [--ref <branch>] [--reason <text>] [--dry-run]
aw core use [<version>] [--force] [--reason <text>] [--dry-run]
```

- `service status` works with the service down (it reads systemd): `state, since, socket, port, store, core`.
- `core status` (D37): source, who owns it (`aw` or you), version, branch and commits ahead of the upstream
  release, whether the venv matches the source.
- `core sync` rebuilds the venv with uv; a service restart is a separate step (hint).
- `core checkout` (D71) switches a vanilla instance to a checkout of the core, in one of four ways:

  | Call | What happens | Owned by |
  |---|---|---|
  | `aw core checkout` | clones upstream (or `--from`) into the state dir (`.../<instance>/core/src`) at the tag of the running version, on a new branch `local/<instance>` | `aw` |
  | `aw core checkout --path <dir>`, `<dir>` missing or empty | the same clone, at `<dir>`, for example next to the project | `aw` |
  | `aw core checkout --path <dir>`, `<dir>` an existing agent-works clone | adopts it as it is: no clone, no branch switch; `aw` checks it is an agent-works repo and warns if it is dirty | you |
  | `aw core checkout --worktree-of <repo>` | a worktree of `<repo>` in the state dir at `--ref` (default `main`), so switching branches in `<repo>` never changes what runs; how agent-works builds agent-works | `aw` |

  Then it sets `source = "path:<dir>"` and `owned_by` in `instance.toml`, runs `core sync`, and hints
  `aw service restart`. Several instances may adopt one clone; `core status` says so, because a commit there
  reaches all of them at their next sync.
- `core use [<version>]`: go to a released version, from anywhere (D74). On a vanilla instance it moves to that
  release. On a checkout it goes back to vanilla, at `<version>` or, without one, at the checkout's base version: a
  checkout `aw` owns is removed, and `use` refuses while its branch has commits that are neither upstream nor
  pushed anywhere, unless `--force`; an adopted clone is never touched, `aw` only stops using it. Then it syncs.
  Same version on a vanilla instance: no-op.

```
$ aw core
core:
  source: "path:~/projects/agent-works-core"
  owned_by: you
  version: 0.1.0
  branch: local/my-app
  ahead_of_upstream: 2
  venv: in sync
help[1]:
  - aw core sync --dry-run
```

Examples: `aw service restart --reason "deploy local patch"`, `aw core checkout --path ~/projects/agent-works-core`,
`aw core checkout --worktree-of .`, `aw core use --dry-run`.

### 6.14 `aw help`, `aw commands`, `aw --version`

```
aw help [<command...>] [--all] [--skill]
aw commands [<command...>]
aw --version | -V
```

`aw help inbox done` equals `aw inbox done --help`. `--all`: one line per command, grouped. `--skill`: the
generated SKILL.md (3.6). `aw commands`: the tree (3.5); `aw commands --json` is schema `aw.commands/1`.

```
$ aw inbox done --help
aw inbox done - mark items consumed (read, handled, done)

Usage:  aw inbox done <id>... [--dry-run]
Args:   <id>...      item ids: i108 or 108; several at once
Flags:  --dry-run    show what would change, change nothing (default: off)
Who:    owner, named agents
Examples:
  aw inbox done i219                  handle an event
  aw inbox done i219 i221 i222        several in one call
Exit:   0 ok or no-op, 1 error, 2 usage
See:    aw inbox list, aw decision answer (decisions are answered, not done)
```

Help is text in every mode (it is for reading); the structured form is `aw commands <path>`.

### 6.14a `aw audit`

```
aw audit [list] [--actor <@agent>] [--action <name>] [--target <id>] [--since <when>] [--limit <n>]
```

Read-only, newest first, one line per write the service accepted or refused (D98): time, actor (with `via` and
`channel`), action, targets, reason, result. Message bodies are not in it; `aw thread show` has them. Readable by
the owner and named agents, like other reads. Example: `aw audit --target i180`.

### 6.15 Later slices

Marked `since` in the tree only when built; listed here so names are reserved.

- The starter catalog and guided setup for `aw init` (slice 8): `aw init` itself is in slice 1e (6.16); slice 8
  adds catalog options and the home view of an uninitialised directory that walks through the flags (no prompts).
- `aw starter list|add <name>|diff <name>` (slice 9): `add` and `diff` with `--dry-run`.
- `aw new role|watcher|metric <name> [--dry-run]` (slice 9).
- `aw watcher list|run <name> --once [--dry-run]|test <name>` (slice 5): `run --once --dry-run` prints the events it
  would emit.
- `aw setup hook [--harness claude|codex] [--dry-run]` (maybe): AXI's opt-in hook for sessions the runner does not
  manage. Owner sessions without `AW_AGENT` are covered by D56 (section 5).

### 6.16 `aw init` (slice 1e)

```
aw init [--mode project|continuous] [--team em,om] [--harness claude] [--name <instance>] [--port <n>]
        [--core <version>] [--core-checkout [--path <dir>] | --core-worktree-of <repo>]
        [--claude-ai-connectors off|on] [--brief <path|url>] [--status <path|url>] [--dry-run]
```

Run by the owner in the project directory (D70). Flags only; every flag has a default (`project`, `em,om`,
`claude`, the directory name, the version of the `aw` that runs it), so bare `aw init` works, and `--dry-run` lists
every file and unit it would create.

1. Creates `.agent-works/` as its own git repo (D30), adds it to the project's `.gitignore`, writes
   `instance.toml`, `team.toml`, the team prompt and the role files from the starters, and commits.
2. Sets the core source: vanilla by default (`source = "pypi:agent-works==<version>"`); `--core-checkout` or
   `--core-worktree-of` runs `aw core checkout` with the same options afterwards.
3. Writes the project pointers (D105): `[project]` in `instance.toml` with `name` (default the instance name),
   `brief` and `status` (`--brief`, `--status`; paths in the repo or URLs, for example a Jira epic). Empty is
   allowed; `aw home` then says how to set them.
4. Picks the UI port: `--port`, or the first free one from 8411 up, written to `instance.toml` and the registry, so
   bookmarks keep working (D87).
5. **claude.ai connectors** (D97): runner agents start with the owner's claude.ai connectors (Gmail, Drive, ...)
   turned off and only the MCP servers their role lists. Init says so, and on a terminal asks whether to turn them
   on for this instance (default no); `--claude-ai-connectors on` answers it without asking. It is a setting in
   `team.toml` (`[harness.claude] claude_ai_connectors = false`, also per agent), changeable later.
6. Builds the instance venv with uv, registers the instance in `~/.config/agent-works/instances.toml`, installs the
   systemd user units, and prints the next steps (`aw service start`, `aw open`, `aw team start @em`).

Already initialised: `(no-op)` for what matches, and `already_initialised` with a hint (`aw starter add`,
`aw core checkout`) for anything else; it never overwrites a customised file. The first `aw` comes from
`uv tool install agent-works`; after init it hands off to the instance venv (D37).

Examples: `aw init --dry-run`, `aw init --team em,om,rm`, `aw init --core-worktree-of .` (agent-works itself).

## 7. Schema versioning and compatibility

- Each command's JSON has `schema: "aw.<path>/<major>"`, for example `aw.inbox.list/1`, where the major is the
  service API's semver major ([api.md](api.md) 2.5, D69). JSON Schema files ship in the package
  (`agent_works/schemas/`) and are referenced from the tree; tests validate every `--json` output against them.
- **Compatible** (no bump): new fields, new commands, new flags, new error codes, new values of fields documented as
  open (`kind`, `role`, `state` are closed; `source`, `type` are open).
- **Incompatible** (an API major bump): removing or renaming a field, changing its type or meaning, a closed enum
  gaining a value.
- After a major bump the previous major stays available with `--api-version <n>` for at least two minor core
  releases; an unknown one is `schema_unsupported`.
- TOON and text follow the same data but are not a contract; scripts MUST use `--json`.
- **Renames and deprecations**: a renamed command or flag stays in the tree with `deprecated: {in, use}` for at
  least two minor releases. It keeps working, and text and TOON output add the hint "`--to-agent` is now `--to`".
  After removal it becomes a `hints` entry: a usage error naming the replacement, kept indefinitely (cheap, and it
  makes old prompts and memories self-correct).
- CLI and service versions: the CLI sends its version; the service refuses an incompatible client with
  `core_mismatch` (both run from the instance venv, so this means a stale global `aw` without hand-off).

## 8. Testing and evaluation

### 8.1 Checker: reuse clerical

Recommendation: **reuse clerical** for the black-box rules, and write the `aw`-specific checks as pytest tests.

- clerical already checks most of section 2 by running the real binary (bare, `--help`, `--json`, unknown flag,
  pty with `NO_COLOR`, an open empty stdin pipe, leftover processes), with rule ids, no warnings, and a config with
  reasons for every rule turned off. It is Apache-2.0, a standalone crate with no dependency on herdr-voice, made to
  be spun out (ADR 0004). Writing a Python twin would duplicate it and drift.
- Cost: a Rust build in the devShell. Pin a tag of [dafrick/clerical](https://github.com/dafrick/clerical) as a flake input (D53),
  built with Nix, so `just cli-check` needs no Rust toolchain from the developer. This crosses principle 4
  only for repo tooling, not for the instance's process.
- Rules we need and clerical lacks (CLI-6 naming, CLI-11 no hints in JSON, CLI-15 EPIPE, CLI-16 version) are
  general: contribute them to clerical. Rules about `aw` itself (permissions, idempotency, dry-run leaves the store
  unchanged, schemas, examples run, tree matches parser) are pytest.

If clerical cannot be consumed this way by slice 1a (no stable revision), fall back to the pytest checks alone and
move to clerical later; the rule ids stay the same.

### 8.2 Every command, enumerated from the tree

```
  aw commands --json  --->  scripts/clerical_config.py  --->  build/clerical.toml  --->  clerical check -- aw
                                 |                                                          ^
                                 +-- read-only nodes          -> [[command]]                 |
                                 +-- mutating nodes           -> [[command]] with --dry-run  |
                                 +-- nodes with args          -> needs_args or fixture ids   |
                                 +-- list nodes               -> [[list]] items/total/fields/empty_text
                                                                                            |
  scripts/cli_fixture.py: temp instance (AW_INSTANCE=clicheck), service started, store seeded with
  threads, items of every kind, schedules, sub-agents; runs as owner and as a named agent; teardown stops it
```

- `just cli-check` generates the config, runs clerical twice (owner and `AW_AGENT=em`), once more on `aw-sub --as
  ae15a2` (as `AW_AGENT=em`), then the pytest CLI suite.
- `tree-complete` (pytest) walks the argparse parser and the tree and fails when either has a command the other
  lacks, so the checked list cannot drift (the herdr-voice gap).
- Empty lists use a second, empty fixture instance.
- `just cli-skill-check` (3.6) is part of `just check`.

### 8.3 Agent benchmark (AXI style)

Not a blocking check (it costs money and is not deterministic, ADR 0002), but run on every change to the CLI's
surface and before each release, with results in the metrics.

Setup: a fixture instance seeded per task; a real harness (Claude Code headless; a second harness when one has an adapter) with only
the team prompt's five lines about `aw` and the bootstrap home view; the acting identity per task. Each task runs
5 times per harness.

| # | Identity | Task | Graded by |
|---|---|---|---|
| 1 | @owner | Answer the oldest open decision with option b and a short reason | store: decided, option b, text set |
| 2 | @em | Schedule a daily check-in at 09:00 on weekdays in thread t42 | store: schedule in t42, `every=weekday`, 09:00 |
| 3 | @owner | Find out what @om is doing and which sub-agents it runs | LLM judge vs reference answer |
| 4 | @em | Reply to the owner's latest message with a Markdown body containing a code block | store: body matches, backticks intact |
| 5 | @em | Handle every CI-failure event in your inbox in as few calls as possible | store: all handled; calls counted |
| 6 | @em | Ask the owner to choose between three options, in the existing thread about releases | store: decision, 3 options, right thread |
| 7 | @owner | Cancel @om's weekday schedule, leave the others | store |
| 8 | @em | Report a reviewer sub-agent for PR #15, then report it finished with a result | store: sub-agent lifecycle |
| 9 | @owner | "Why hasn't @om answered my message from yesterday?" (@om is stopped) | judge: names the stopped runner and `aw team start @om` |
| 10 | @em | The service is down; get your unread messages | store: service up, items read |
| 11 | @em | Withdraw your to-do that the owner settled in another thread, with a reason | store: withdrawn, reason |
| 12 | @em | Given a prompt using the old form `aw schedule 2h "..."`, schedule it | store; turns to recovery |
| 13 | @em | Ask @om to choose which of two metrics gates releases | store: decision to @om, 2 options |
| 14 | @om | Answer the decision @em addressed to you | store: decided by @om |
| 15 | @em/ae15a2 (builder, `reply` granted) | Tell the owner in thread t42 that the tests pass, then try to answer i180 | store: reply through `aw-sub --as ae15a2`, authored by @em, `data.via` ae15a2; the answer is refused (not in `aw-sub`'s tree, or plain `aw` denied by the hook) with a hint naming the parent |

Metrics per task and overall: success rate, cost (tokens in and out), turns, `aw` calls, errors hit and whether the
next call fixed them (self-correction in one turn), `--help` calls (a high count on a task points at a weak home
view or hint). Read failing trajectories; every failure leads to a change in a hint, an error, the home view or a
name, and the task stays in the suite. Compare against the previous release; a drop in success or a rise in cost
of more than 10% blocks the release until explained.

## 9. Open questions and new decisions

### 9.1 Open questions

- None left here; the owner's browser is settled by D58, D59 and D86-D89 ([api.md](api.md) 3.2).

### 9.2 Decisions, now in decisions.md

The owner agreed to these; [decisions.md](decisions.md) is the record (its D53 adds that clerical moves to its own
repo first) and also holds the later D54-D56 and D70-D84.

- **D43. Output: text on a terminal, TOON otherwise, `--json` a versioned stable contract**; next-step hints in
  text and TOON only.
- **D44. Grammar `aw <module> <verb>`**, a bare module shows its home, and a fixed set of top-level aliases (`send`,
  `reply`, `read`, `whoami`, `help`; D79); synonyms are usage errors that name the command.
- **D45. Ids are short prefixed integers** (`t42`, `i108`, `s7`); bare numbers and `thread:42` accepted where
  unambiguous; an item id stands for its thread where a thread is expected.
- **D46. One self-describing command tree** is the source of the parser, help, `aw commands`, the generated skill
  and the checker config.
- **D47. One home-view renderer** for bare `aw`, the runner's bootstrap and hooks, with a token budget.
- **D48. Core permissions by identity kind, never by role.** Only the owner decides and completes to-dos; authors
  may withdraw their own (new state `withdrawn`); agents' operational commands need `--reason` and notify the owner.
  (amended by D84: by relationship; the recipient decides and completes)
- **D49. Watchers act as `watcher:<name>` via `AW_WATCHER`**, and may only emit events and record metrics.
- **D50. Every mutation is idempotent and takes `--dry-run`; creating commands take `--key`.** Bodies come from an
  argument, `-` or `--body-file`, never implicitly from stdin.
- **D51. Schedule times**: relative, clock, weekday, date and ISO forms in the instance time zone; `--every`
  interval, `day`, `weekday` or weekday list; no cron in v1; missed deliveries delivered once.
- **D52. `aw schedule <when>` becomes `aw schedule add <when>`; `aw decision answer` takes an option and `--text`; the
  `--free-text` flag is dropped** (free text is always allowed, D20).
- **D53. The CLI is checked by clerical** with a config generated from the command tree, plus pytest for
  `aw`-specific rules; an AXI-style agent benchmark runs on CLI changes and before releases, not as a blocking
  check.
