# Research: telling a sub-agent from its named agent

Date: 2027-01-01. Claude Code checked: **v2.1.358** (installed locally; docs at code.claude.com as served that day).
Codex: docs only (not installed here). Context: D14, D15, D16, D21, D56; architecture.md sections 3 and 6; cli.md
sections 4.2 and 5.

Legend: **[verified]** = seen in a probe run on this machine (section 7), **[doc]** = stated in current official
docs, **[inferred]** = my reading, not tested.

## 1. Question

A named agent (`em`) runs as one long `claude -p --output-format stream-json --resume ...` process with
`AW_INSTANCE` and `AW_AGENT=em` in its environment. Its sub-agents (Agent tool, custom `.claude/agents`, forks,
background agents) inherit that environment, so `aw` sees them as `em`. We want:

1. sub-agents may read (inbox, threads, status), but `aw` refuses their `send`, `reply`, `post *`, `decision *`,
   `todo *`, `schedule add`, `inbox read/done` (consuming) and `status set` — enforced, not only prompted (D15);
2. without putting any credential in an agent's context (D21);
3. with harness-specific parts only in the adapter (principle 3);
4. and, if possible, automatic sub-agent status instead of `aw status sub start/done` by hand.

## 2. Summary recommendation

Claude Code now tells us, reliably and in-band, when a tool call comes from a sub-agent: every hook input inside a
sub-agent carries `agent_id` and `agent_type` (forks included), and `PreToolUse` can rewrite a Bash command before it
runs. The stream-json output carries `task_started` / `task_notification` events and `parent_tool_use_id` for every
sub-agent. Both were confirmed in a probe on v2.1.358. So the limitation in D15 can be lifted for Claude Code
without tokens and without changing `aw`'s identity model. Use a layered design:

**v1 (Claude Code adapter, small):**

- **L1. Mark, in the adapter.** A `PreToolUse` hook, matcher `Bash|Monitor`, installed by the runner through
  `--settings`. When the input has `agent_id`, it rewrites the command to
  `AW_SUBAGENT=<agent_id> AW_SUBAGENT_TYPE=<agent_type> <original command>` (or an `export ...;` prefix) with
  `updatedInput`. `aw` already specifies the behaviour for `AW_SUBAGENT` (cli.md section 5): owner-facing and
  messaging commands fail with `forbidden`, "report to your parent; it posts for you"; reads work. Anything the
  command starts (scripts, `make`, nested `claude -p`) inherits the mark.
- **L2. Deny early, in the same hook.** If the sub-agent's command plainly calls an `aw` write verb, return
  `permissionDecision: "deny"` with the same hint, so the model gets the reason before anything runs. L1 catches
  what the text match misses (scripts, aliases).
- **L3. Automatic sub-agent status, in the runner's stream reader.** Map `system/task_started` (has `task_id`,
  `tool_use_id`, `description`, `task_type`) plus the Agent `tool_use` input (`subagent_type`) to
  `status sub start`, and `system/task_notification` (`status: completed|failed|stopped`) to `status sub done`. At
  the end of a run, close any sub still open. `aw status sub start/done` stays for the agent to add a label or a
  one-line result, and for harnesses without events.
- **L4. Close the side channels** in the runner's `--settings`: `crossSessionInbound: "refuse"` (named agents'
  `-p` sessions otherwise bind an inbox socket other local Claude sessions can `SendMessage` to); agent teams stay
  off (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` unset).

**Later (only if needed): L5, fail closed.** L1 is fail-open: a path that doesn't go through the hooked Bash/Monitor
tools (an MCP server that shells out, a skill's `!` shell injection, a hook command) runs unmarked, as the parent.
To turn that around, the hook marks *every* call, main thread included: it asks the service for a per-call ticket
(`{agent, main | sub:<agent_id>, tool_use_id}`) and prefixes `AW_CALL=<ticket>`; the service allows write verbs
only with a `main` ticket, and a harness process with `AW_AGENT` and no ticket is read-only. The ticket is minted
by the harness side per tool call, never needs remembering, and never appears in the model's context (the rewritten
command is not in the stream or transcript, [verified]), so it keeps the spirit of D21. Cost: a service endpoint and
a socket round trip per Bash call. Do this when a second harness or an MCP server of our own makes the fail-open
gap matter.

**Codex (when its adapter exists):** `SubagentStart`/`SubagentStop` carry `agent_id`/`agent_type`, and `PreToolUse`
can rewrite Bash with `updatedInput`, but the docs do not list `agent_id` on `PreToolUse` (only `turn_id`). The
same design may work by correlating `turn_id`; until tested, Codex stays prompt-enforced with L3 from its event
stream, if it has one. The adapter interface should therefore expose two optional capabilities:
`mark_subagent_calls` and `subagent_events`, and `aw` stays harness-agnostic (it only reads `AW_SUBAGENT`, later
`AW_CALL`).

**Rejected:** process-tree or `SO_PEERCRED` inspection (sub-agents are in-process: identical ancestry,
[verified]); per-sub-agent env or PATH (no such feature; asked for in
[#36981](https://github.com/anthropics/claude-code/issues/36981), closed as a duplicate of the open
[#23669](https://github.com/anthropics/claude-code/issues/23669)); permission rules (session-wide, cannot target
sub-agents); custom-agent `tools`/`disallowedTools` as the main guard (only covers our own agent types, not
built-ins or forks, and Bash specifiers remove the whole tool).

## 3. Options at a glance

| # | Option | Tells sub from parent? | Accidental bypass | Deliberate bypass | Cost | Harness-specific | Auto status |
|---|---|---|---|---|---|---|---|
| 1a | `PreToolUse` hook marks env (`AW_SUBAGENT`) via `updatedInput` | yes, `agent_id` in input [verified] | unlikely: only paths outside Bash/Monitor (MCP, skill `!` commands, hook commands) | easy: `env -u AW_SUBAGENT aw send ...` | small: one hook script + `aw` check already specified | hook: yes (adapter); `aw` check: no | no (see 1c) |
| 1b | `PreToolUse` hook denies `aw` write verbs by text | yes | scripts, `$(...)`, aliases slip past | trivial | tiny | adapter | no |
| 1c | `SubagentStart`/`SubagentStop` hooks report to `aw` | yes [verified] | n/a | n/a | small | adapter | yes, but no description (only `agent_id`, `agent_type`; Stop adds `last_assistant_message`) |
| 1d | Fail-closed per-call ticket (L5) | yes | none through Bash/Monitor; other paths become read-only | needs reading another process's env under the same uid, or editing hook config | medium: service endpoint, round trip per call | hook: adapter; ticket check: core | no |
| 2 | Process tree / pid | **no**: all Bash calls are children of the one `claude` process, same shell snapshot [verified] | — | — | — | — | — |
| 3a | Per-sub-agent env / PATH shim | **no such feature** [doc, issue] | — | — | — | — | — |
| 3b | Custom sub-agent frontmatter (`tools`, `disallowedTools`, `hooks`) | only for our own agent types | built-ins, forks, `general-purpose` not covered | pick another agent type | small | yes | frontmatter `Stop` hook -> `SubagentStop` |
| 3c | Permission rules `Bash(aw send *)` | **no**: rules apply to the whole session [doc] | — | — | — | — | — |
| 4 | Runner reads stream-json (`task_*`, `parent_tool_use_id`) | yes, after the fact [verified] | — | — | small: runner already parses the stream | adapter | **yes, best source** |
| 5 | Codex hooks | `SubagentStart/Stop` yes; `PreToolUse` only `turn_id` [doc] | — | — | untested | adapter | likely |
| 6 | Service checks caller (`SO_PEERCRED`, `/proc/<pid>/environ`, cmdline) | only what the env already says, or fragile cmdline matching | — | same as 1a | medium | partly | no |

## 4. Details per option

### 4.1 Hooks (Claude Code)

**How it works.** Hooks from settings files, managed settings and plugins run inside sub-agents too; "When a
subagent calls a tool, tool events such as `PreToolUse` and `PostToolUse` fire the same configured hooks as in the
main conversation, and the input carries the `agent_id` and `agent_type` common input fields that identify the
subagent" [doc: [hooks, "Hook locations"](https://code.claude.com/docs/en/hooks)]. `agent_type` is the built-in
name (`general-purpose`, `Explore`, `Plan`), the `name` of a custom agent, `plugin:name` for plugin agents, and
`fork` for forks [verified]. Added in v2.1.69 ("Added `agent_id` (for subagents) and `agent_type` ... to hook
events", [CHANGELOG](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)); compaction hooks fixed in
v2.1.323.

`PreToolUse` `updatedInput` "modifies the tool's input parameters before execution ... Replaces the entire input
object ... Claude Code evaluates permission rules against the input your hook returns"
[doc: [PreToolUse decision control](https://code.claude.com/docs/en/hooks#pretooluse-decision-control)].

`SubagentStart` (cannot block; can add `additionalContext` to the sub-agent) and `SubagentStop` (gets
`agent_transcript_path`, `last_assistant_message`) carry `agent_id`/`agent_type`
[doc: [SubagentStart](https://code.claude.com/docs/en/hooks#subagentstart)] [verified].

**Probe result** (section 7): for a `general-purpose` sub-agent and a fork, the hook saw `agent_id`
(`ae15a2664aeb352c3`, `abf0318bc765c2b2c`) and `agent_type`, rewrote the command, and the fake `aw` saw
`AW_SUBAGENT=<agent_id> AW_SUBAGENT_TYPE=general-purpose|fork`; the main thread's call had no `agent_id` and no
mark. The hook's `agent_id` equals the stream's `task_id` and the `agent_id` on sub-agent messages, so hooks and
stream can be joined.

**Why forks matter most.** A fork "sees the same system prompt, tools, model, and message history as its parent"
[doc: [sub-agents, forks](https://code.claude.com/docs/en/sub-agents#fork-the-current-conversation)]: it carries
`em`'s role prompt and believes it is `em`, so a prompt rule is weakest exactly there. Forks are on by default in
`claude -p` since v2.1.302. The hook marks them like any sub-agent [verified].

**Holes to close in the hook design.**

- *Monitor.* A `Bash` matcher runs for Monitor commands but "its `allow` and `updatedInput` have no effect on
  them"; use a matcher that includes Monitor (`Bash|Monitor`) so the rewrite applies
  [doc: [Match Monitor commands](https://code.claude.com/docs/en/hooks#match-monitor-commands)] [inferred it works;
  not probed].
- *Code Mode / REPL.* Tool calls inside code reach `PreToolUse` under their usual names (`Bash`)
  [doc: [code-mode](https://code.claude.com/docs/en/code-mode)]; [inferred] they carry `agent_id` too.
- *Skill shell injection* (`PreSkillShellCommand`): can deny, cannot rewrite [doc]. Our skills don't run `aw`
  writes; L5 would make such calls read-only.
- *MCP servers* are started once per session and inherit the parent env; a tool that shells out runs unmarked.
  Don't give named agents an MCP server that runs `aw` (or, if agent-works ships one, gate its tools in the same
  hook: `mcp__aw__*` calls from a sub-agent are denied by name, which is exact, not text matching).
- *Permissions.* The rewritten command is what permission rules see. An allow rule `Bash(aw *)` "matches past only
  certain known-safe variables" [doc: [permissions, wrappers](https://code.claude.com/docs/en/permissions)], so a
  sub-agent's marked command may prompt or, in `dontAsk`, be refused. In `bypassPermissions` this is moot. The hook
  must not answer `allow` just to get around this (that would widen a sub-agent's permissions); test against the
  runner's real permission mode (open risk R2). In auto mode an `updatedInput` without a decision can be denied by
  the classifier [doc].
- *Hook config tampering.* Hooks from `--settings` are runner-owned, but any file the agent's uid can write
  (project `.claude/settings.json` with `disableAllHooks`, the settings file itself) can switch them off. Managed
  settings (`/etc/claude-code/managed-settings.json`, root-owned) cannot be disabled from outside managed settings
  [doc: hooks, "Hook entries merge"] — the strongest placement, at the cost of a system-level install.

**Reliability.** Accidental bypass through Bash is very unlikely: the mark is in the real process environment and
inherited by every child. Deliberate bypass is easy (`env -u AW_SUBAGENT`, `AW_SUBAGENT= aw send`), which is fine
for guard rails against a confused or over-eager sub-agent; nothing under one uid stops a determined one. Make `aw`
treat an `AW_SUBAGENT` that is set at all, even empty, as a sub-agent, and log every `forbidden` so the owner sees
attempts.

**Harness-specific:** the hook script lives in the Claude Code adapter (`install_hooks`); `aw` only reads
`AW_SUBAGENT`.

### 4.2 Process level

**Verified: sub-agents are in-process.** In the probe, the main thread's, the sub-agent's and the fork's Bash calls
were each a fresh `zsh -c source <snapshot> ... eval <cmd>` whose parent was the same `claude -p` pid, using the
same shell snapshot file; only `AW_SUBAGENT` (our mark) differed. Memory cgroups are per session, not per agent
[doc: [tools-reference, memory limit](https://code.claude.com/docs/en/tools-reference)]. Agent-team teammates in
split-pane mode are separate processes, but agent teams are experimental and off by default
[doc: [agent-teams](https://code.claude.com/docs/en/agent-teams)]. So pid or process tree cannot identify a
sub-agent; at most it shows "a Bash call of the `em` session".

Other per-agent signals exist but are not reachable from a Bash child: API requests carry
`x-claude-code-agent-id` headers (v2.1.139) and OTEL tool spans carry `agent_id` / `parent_agent_id` (v2.1.145)
[CHANGELOG]. Useful for metrics later, not for gating.

### 4.3 Per-sub-agent env, custom agents, permission rules

- **Per-sub-agent env / PATH:** no setting for it. `CLAUDE_ENV_FILE` applies only to `SessionStart`, `Setup`,
  `CwdChanged`, `FileChanged` hooks, session-wide [doc: hooks]. Feature request
  [#36981](https://github.com/anthropics/claude-code/issues/36981) ("Subagent environment variable isolation for
  multi-identity workflows") was closed 2026-03-24 as a duplicate of
  [#23669](https://github.com/anthropics/claude-code/issues/23669) (open; about per-teammate config). The hook
  rewrite is the working substitute.
- **Custom sub-agent frontmatter:** `tools`, `disallowedTools`, `permissionMode`, `hooks` and more
  [doc: [sub-agents, frontmatter](https://code.claude.com/docs/en/sub-agents#supported-frontmatter-fields)].
  But a `disallowedTools` entry like `Bash(git push *)` "still removes the whole tool"; frontmatter hooks run only
  while that agent runs; plugin agents ignore `hooks`; project-agent hooks need workspace trust. It covers only
  agent types we define, not `general-purpose`, `Explore` or forks. Useful later for role-shaped sub-agents
  (a read-only `reviewer` without Bash), not as the guard.
- **Permission rules:** a Bash deny rule "applies to the main conversation and to subagents" [doc: sub-agents,
  restrict tools]; there is no per-agent scope. `Agent(<type>)` deny rules can forbid whole sub-agent types (e.g.
  `Agent(fork)`), which we don't want (D16).
- **`--append-subagent-system-prompt[-file]`** (v2.1.205/2.1.261) appends text to every sub-agent's prompt except
  forks [doc]. Cheap way to state the rule to non-fork sub-agents; `SubagentStart` `additionalContext` does it for
  forks too [doc] — a better prompt layer than the team prompt alone.

### 4.4 Stream-json in the runner

**Verified** (probe): the stream carries, per sub-agent, `system/task_started` with `task_id` (= hook `agent_id`),
`tool_use_id` (the Agent call), `description`, `task_type: local_agent`; `system/task_progress` with a short
description of the current step; `system/task_updated`; `system/task_notification` with `status: completed`; and
every sub-agent `assistant`/`user` message has `parent_tool_use_id` and `agent_id`. The Agent `tool_use` input has
`subagent_type` and `description`. [doc: [headless, "Follow subagent messages"](https://code.claude.com/docs/en/headless);
[Agent SDK subagents](https://code.claude.com/docs/en/agent-sdk/subagents)]. `--forward-subagent-text` adds their
text and thinking. Nested sub-agents are linked by `parent_tool_use_id`.

**Use for status:** this is the best source: richer than `SubagentStart` (has a description), no extra process,
and the runner already reads the stream (architecture section 6, step 4). Map: `sub start` label = short form of
`task_id` or the agent's own label if it set one, role = `subagent_type`, doing = `description`, later `doing` from
`task_progress`; `sub done` with `--result` from the status. Background sub-agents: in `-p` the run waits for
background work up to a 10-minute ceiling (`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`) [doc], so the runner sees their
end, or closes them itself when the run ends.

**Use for gating:** not by itself. The runner sees a sub-agent's Bash `tool_use` before it runs, but `aw` calls
reach the service on their own socket; correlating by timing would be racy. It is a good audit trail: the runner can
flag any sub-agent `tool_use` whose command calls an `aw` write verb.

### 4.5 Codex and others

Codex [doc: [Codex hooks](https://developers.openai.com/codex/hooks), [Codex
subagents](https://developers.openai.com/codex/subagents); pages undated, fetched 2027-01-01]:

- `SubagentStart` and `SubagentStop` exist with `agent_id`, `agent_type` (`SubagentStop` also
  `agent_transcript_path`, `last_assistant_message`). Subagent hooks use the parent's `session_id`.
- `PreToolUse` has `turn_id`, `tool_name`, `tool_use_id`, `tool_input` and can deny or return `updatedInput`
  (Bash needs a `command` string) with `permissionDecision: "allow"` only. No `agent_id` is documented on
  `PreToolUse` (only on `SubagentStart/Stop` and `Pre/PostModelRequest`, "when available").
- Sub-agents inherit the parent's sandbox, approvals, provider and MCP servers; a custom agent file (TOML in
  `.codex/agents/`) can't override them.
- [inferred, untested] A `PreToolUse` hook might tell sub-agent calls by `turn_id` if sub-agent threads have their
  own turn ids that `SubagentStart` reveals; this needs a probe when the Codex adapter is built. Note the Codex
  rewrite requires `allow`, which also skips approval — a permission widening to weigh.

Other harnesses: not investigated (Gemini CLI, OpenCode are not installed here).

### 4.6 Without the harness

`aw` connects over a Unix socket, so the service can read `SO_PEERCRED` (pid, uid), then `/proc/<pid>/environ`,
the ancestry and cmdlines. [verified] Without a hook, a sub-agent's `aw` process and the parent's look the same:
same env, same ancestor `claude` pid, shell snapshot and cwd. The only difference is the command text in the shell's
cmdline, which one could match against commands a hook registered, but that depends on Claude Code's internal
shell wrapper format and is ambiguous for identical concurrent commands. Peer credentials are still worth having as a
cross-check in L5 (the calling process must descend from the runner's `claude` pid for the agent it claims), and to
read the mark from the real process environment rather than trust the client.

## 5. Open risks

- **R1. Undocumented edges.** Monitor, REPL/Code Mode, background Bash and nested sub-agents (depth up to 3) are
  expected to carry `agent_id`, but only plain Bash in a `general-purpose` sub-agent and a fork was probed. Add a
  Claude Code adapter test that runs the probe on each Claude Code upgrade (the fields are docs-level API, but the
  rewrite path is behaviour).
- **R2. Permission interplay.** The rewritten command is what permission rules and the auto-mode classifier see.
  Must be tested with the runner's real mode; choose the prefix form that the mode accepts without the hook
  answering `allow`.
- **R3. Fail-open paths** (MCP, skill `!` commands, hook commands, anything not Bash/Monitor). Acceptable for v1;
  L5 closes them.
- **R4. Tampering under one uid.** The agent can edit hook config or unset the variable on purpose. Guard rails, not
  a security boundary; managed settings would make the hook hard to switch off. Log every `forbidden`.
- **R5. Cross-session messaging** is on by default and `-p` sessions bind an inbox socket: a side channel around
  `aw` between named agents' sessions. `crossSessionInbound: "refuse"` in the runner's settings closes receiving;
  denying `SendMessage` is not an option because the parent uses it to steer its own sub-agents.
- **R6. Semantics of "sub-agent" drift.** Forked skills (`context: fork`), workflow agents, `/btw` internal agents
  and teammates all show up as agents; internal agents fire `SubagentStop` with the session's own `agent_type`
  (empty here) [doc]. The mark must key on `agent_id` being present, and status must only count `local_agent`
  tasks started by the Agent tool.
- **R7. Codex parity** is unproven (no `agent_id` on `PreToolUse`).

## 6. Proposed decision

> **D80 (proposed). Sub-agent enforcement per harness, starting with Claude Code.** The Claude Code adapter
> installs a `PreToolUse` hook (`Bash|Monitor`) that marks commands run by a sub-agent with
> `AW_SUBAGENT=<agent_id>` (and `AW_SUBAGENT_TYPE`) and denies plain `aw` write verbs from sub-agents; `aw` refuses
> owner-facing and messaging commands when `AW_SUBAGENT` is set (cli.md section 5). The runner derives sub-agent
> status from the stream (`task_started`, `task_notification`); `aw status sub` stays for labels and results. The
> runner's settings refuse inbound cross-session messages. Harnesses without these hooks stay prompt-enforced
> (D15). A fail-closed per-call ticket is the next step if a fail-open path matters. Amends D15.

## 7. Probe (reproducible)

Scratch files in `~/projects/agent-sandbox/subagent-probe/` (not part of this repo): a fake `aw` on `PATH` that logs
env and process ancestry; `hook.py` that logs hook input and, when `agent_id` is present, returns
`{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow", "updatedInput": {...,
"command": "export AW_SUBAGENT=<id> AW_SUBAGENT_TYPE=<type>; <cmd>"}}}` (the `allow` was for the probe only); hooks
for `PreToolUse` (Bash), `SubagentStart`, `SubagentStop` passed with `--settings`. Run:

```
AW_INSTANCE=probe AW_AGENT=em claude -p --settings settings.json --output-format stream-json --verbose \
  --model haiku --allowedTools "Bash(aw *)" Agent --no-session-persistence \
  "(1) run 'aw whoami'; (2) Agent general-purpose runs 'aw whoami'; (3) Agent fork runs 'aw whoami'"
```

Result on v2.1.358:

| Caller | hook `agent_id` / `agent_type` | env seen by `aw` | parent process |
|---|---|---|---|
| main thread | none | `AW_AGENT=em` | the `claude -p` pid |
| general-purpose | `ae15a2664aeb352c3` / `general-purpose` | `AW_AGENT=em AW_SUBAGENT=ae15a2664aeb352c3 AW_SUBAGENT_TYPE=general-purpose` | same pid, same shell snapshot |
| fork | `abf0318bc765c2b2c` / `fork` | `... AW_SUBAGENT=abf0318bc765c2b2c AW_SUBAGENT_TYPE=fork` | same pid, same shell snapshot |

`SubagentStart`/`SubagentStop` fired for both with the same ids; `SubagentStop` gave
`.../subagents/agent-<id>.jsonl`. The stream had `task_started`/`task_notification` with `task_id` equal to those
ids. The rewritten command appeared in neither the stream nor the transcript: they record the model's original
`aw whoami`.

## Sources

- Claude Code hooks reference: https://code.claude.com/docs/en/hooks (common input fields, SubagentStart/Stop,
  PreToolUse decision control, Match Monitor commands, CLAUDE_ENV_FILE)
- Sub-agents: https://code.claude.com/docs/en/sub-agents (frontmatter, tools, forks, background)
- Headless / stream-json: https://code.claude.com/docs/en/headless ("Follow subagent messages", bare mode)
- Agent SDK subagents and hooks: https://code.claude.com/docs/en/agent-sdk/subagents,
  https://code.claude.com/docs/en/agent-sdk/hooks
- Permissions: https://code.claude.com/docs/en/permissions (compound commands, env assignments, Agent rules)
- Environment variables: https://code.claude.com/docs/en/env-vars (`CLAUDECODE`, `CLAUDE_CODE_CHILD_SESSION`,
  `CLAUDE_CODE_FORK_SUBAGENT`, `CLAUDE_CODE_FORWARD_SUBAGENT_TEXT`)
- Tools reference: https://code.claude.com/docs/en/tools-reference (Monitor, memory cgroup)
- Code Mode: https://code.claude.com/docs/en/code-mode
- Cross-session messaging: https://code.claude.com/docs/en/cross-session-messaging
- Agent teams: https://code.claude.com/docs/en/agent-teams
- Changelog: https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md (2.1.69 agent_id in hooks; 2.1.139
  agent-id headers; 2.1.145 OTEL agent_id; 2.1.302 forks default in `-p`; 2.1.323 compaction hooks)
- Issues: https://github.com/anthropics/claude-code/issues/36981, https://github.com/anthropics/claude-code/issues/23669
- Codex: https://developers.openai.com/codex/hooks, https://developers.openai.com/codex/subagents
