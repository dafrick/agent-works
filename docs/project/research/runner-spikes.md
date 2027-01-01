# Research: runner spikes (compaction, idle compaction, sub-agent hook under permissions, role edits)

Date: 2027-01-01. Claude Code checked: **v2.1.358** (installed locally; docs at code.claude.com as served that day).
Context: architecture.md section 6 ("The runner"), [subagent-identity.md](subagent-identity.md) (D80, D81, open risk
R2).

Legend: **[verified]** = seen in a spike run on this machine, **[doc]** = stated in current official docs,
**[inferred]** = my reading, not tested.

Spike files: `~/projects/agent-sandbox/runner-spikes/` (scratch, lost on reinstall): `settings.json` (hooks passed
with `--settings`), `hook.py` (logs every hook input; rewrites sub-agent Bash/Monitor calls), `bin/aw` (fake `aw`
that logs `AW_*`), `drive.py` / `drive_midturn.py` (keep one `--input-format stream-json` process alive),
`logs/*.jsonl` (streams), `logs/hook.log`, `logs/aw.log`. All runs: `--model haiku`, `timeout` around each, no user
or global config changed. Total model spend about $0.13.

## Summary

| # | Question | Answer | Runner recommendation |
|---|---|---|---|
| 1 | Runner-triggered compaction between turns | **Yes.** `/compact <instructions>` as the prompt of a `--resume` run, or as the next user message on a live stream-json process, compacts the session with no agent involvement. Stream shows `system/status: compacting`, then `system/compact_boundary` (`trigger: manual`, `pre_tokens`, `post_tokens`), then a `result` with `num_turns: 0`. `PreCompact` fires with `custom_instructions`; `SessionStart` fires with `source: compact`; the session continues with the same id. A `/compact` sent mid-turn is queued and runs after the turn's `result`. [verified] | Compact in step 5, right after the turn's `result`, when context is large. Instructions come from the `PreCompact` hook's stdout (works for manual and, per docs, auto). "Between wakes only" is enough as the natural-break rule; no agent signal needed in v1. |
| 2 | `idleCompaction` under `claude -p` | Exists (default `true`), but only for interactive terminal, VS Code chat panel and desktop app sessions, on the 1-hour cache TTL, above 200K tokens (floor 100K), after about an hour idle. Not listed for `-p`. [doc] Not tested (needs 100K+ tokens and an hour). | Don't rely on it. The runner's own compaction (Q1) replaces it. Set `idleCompaction: false` in the runner's `--settings` anyway, so the "automatic summary on resume" path can never surprise us. |
| 3 | D80 hook under an unattended permission mode | The naive rewrite (`AW_SUBAGENT=… <cmd>`) is **denied** under `dontAsk` and `acceptEdits` with `Bash(aw *)`: not only `aw` calls but also read-only `ls` stop matching once prefixed. Works in `bypassPermissions`. A hook that returns `permissionDecision: "allow"` for every rewrite works but widens sub-agent permissions. **Working design**: rewrite only a plain `aw …` command and return `allow` with it; leave every other command untouched. Verified under `dontAsk`: marked `aw` runs, `ls` runs, `aw send` still denied by a deny rule (deny rules beat a hook `allow`). `Monitor` exists, reaches the hook with `agent_id` under matcher `Bash\|Monitor`, and the rewrite applies to it. [verified] | Adopt "rewrite-and-allow only plain `aw` commands" (details below). Deny compound commands that contain `aw` for sub-agents (L2) with the hint "run `aw` as its own command". |
| 4 | Changed `--append-system-prompt` on `--resume` | **Not applied** on resume (APPLE kept). Applied **after a compaction** (BANANA). `--system-prompt-snapshot off` applies the new text **for that launch only** (CHERRY), and the recorded prompt stays the old one (next plain resume: BANANA again). [verified, matches doc] | Role edit = runner sends `/compact` (with the new role file on the flag) at the next natural break. No fresh session needed. Keep `aw team restart <agent> --fresh` for real resets. |

## 1. Natural-break compaction in headless mode

### What I did

```sh
# fresh session, then a resume whose whole prompt is /compact with instructions
claude -p --settings ../settings.json --output-format stream-json --verbose --model haiku \
  --append-system-prompt "Role: always answer with the single word APPLE ..." "What fruit? Say hi."
claude -p ... --resume "$SID" "/compact Keep the role text word for word. Keep paths and IDs."   # q1a

# one live process, --input-format stream-json, messages sent after each result   (drive.py, q1b, q1d)
#   "Remember the code word ZEBRA-42. Reply OK."  ->  "/compact Keep the code word exactly."  ->  "What is the code word?"

# /compact sent while a Bash tool call of the first turn is still running      (drive_midturn.py, q1c)
```

### What I saw

`--resume` + `/compact …` (q1a) [verified]:

```
{"type":"system","subtype":"compact_boundary","session_id":"b2f54afd-…","compact_metadata":{"trigger":"manual",
 "pre_tokens":26097,"post_tokens":7471,"cumulative_dropped_tokens":18626,"duration_ms":7085,"preserved_segment":{…}}}
{"type":"user", … "This session is being continued from a previous conversation that ran out of context. …"}
{"type":"user", … "<local-command-stdout>Compacted PreCompact [python3 …/hook.py] completed successfully …"}
{"type":"result","subtype":"success","result":"","num_turns":0, …}        # cost $0.0045, 7.2 s
```

Hooks (hook.log):

```
{"hook_event_name": "SessionStart", "source": "resume"}
{"hook_event_name": "PreCompact", "trigger": "manual", "custom_instructions": "Keep the role text word for word. Keep paths and IDs."}
{"hook_event_name": "SessionStart", "source": "compact"}
{"hook_event_name": "PostCompact", "trigger": "manual"}
```

Live stream-json process (q1b): `system/status "compacting"` → `status null` → `compact_boundary {"trigger":
"manual","pre_tokens":25962,"post_tokens":7097}` → `result ''` (0 turns) → next message answered `'ZEBRA-42'`, same
`session_id` throughout. The `SessionStart` hook's `additionalContext` was injected again after compaction
(`SPIKE bootstrap (source=compact)` in the stream), so the memory bootstrap path in section 6 works.

`PreCompact` stdout as instructions (q1d, plain `/compact` without arguments, hook prints "start the summary with
the literal line PRECOMPACT-MARK-7 …"): `PostCompact.compact_summary` began with `PRECOMPACT-MARK-7\n\n<summary>…`.
[verified] Docs: "When a PreCompact hook exits 0 and doesn't block, Claude Code uses its stdout as instructions for
the compaction summary" (cap 10,000 chars) [doc: hooks, PreCompact output]; for `auto`, `custom_instructions` is
`null` [doc], but stdout still applies [doc; not tested for auto — needs a 100K+ context].

Mid-turn (q1c):

```
  1.7s tool_use sleep 8; aw whoami midturn
  1.7s SEND '/compact Keep the word DONE.'
 11.1s result 'DONE'              <- the running turn finished normally
 11.1s status compacting          <- then the queued /compact ran
 20.5s compact_boundary
 20.5s result ''
```

### Answer

- The runner can compact without the agent doing anything: send `/compact [instructions]` as a prompt (a new
  `--resume` run, or the next line on a live stream-json stdin). [verified] No flag or setting does this; the
  related knobs are `--autocompact <auto|tokens>` / `autoCompactWindow` (threshold, minimum 100000) and
  `DISABLE_AUTO_COMPACT` [doc].
- Stream: `system/status` `compacting` / `null`, `system/compact_boundary` with `compact_metadata.trigger`,
  `pre_tokens`, `post_tokens`, then a `result` with `num_turns: 0` and empty `result`. [verified]
- `PreCompact` fires with `trigger: manual` and `custom_instructions` = the `/compact` argument; `SessionStart`
  (`source: compact`) and `PostCompact` (`compact_summary`) follow. The session continues with the same id. [verified]
- A `/compact` that arrives mid-turn does not interrupt: it is queued and runs after that turn's `result`. [verified]
- -p runs on this login wrote the **1-hour** cache TTL (`usage.cache_creation.ephemeral_1h_input_tokens`, no 5m).
  [verified] A compaction right after a turn reads a warm cache; one at the next wake after more than an hour
  reprocesses the whole history uncached ("This is why `/compact` costs the most when you resume an old session"
  [doc: prompt-caching]).

### Recommendation

- **Step 5 ("after the turn")**: when the turn's final `usage` shows context above a runner threshold (for example
  60% of the auto-compact window, configurable), send `/compact` at once, on the same live process if the adapter
  keeps one, else a `--resume <sid> "/compact"` run. Do it right after the turn, not at the next wake, to hit the
  warm cache. Count the `compact_boundary` event (both `manual` and `auto`) for status.
- **Instructions**: put the runner's compaction instructions (keep the role, user instructions, paths and IDs word
  for word, open threads, pointers into memory) in the `PreCompact` hook's stdout, not in the `/compact` argument,
  so auto compactions get them too. The hook can add the `custom_instructions` it receives.
- **Natural break**: "only between wakes, never mid-turn" is enough, and the runner gets it for free because it
  only acts after `result`; even a mistimed `/compact` is queued behind the turn. [verified] An agent-side signal
  ("I'm mid-task, don't compact yet") is not needed for v1. If wanted later: the agent ends a turn with a memory
  note or `aw status set --busy`, and the runner skips compaction for that turn. Don't ask the agent to run
  `/compact` itself (the model cannot invoke built-in slash commands).
- **Don't send `/compact` while sub-agents or Monitor watches of the turn are still running** [inferred]: in -p the
  run keeps waiting for background work and can start another turn with its result; compact after the final
  `result` of the run (the stream can carry more than one `result`).

## 2. `idleCompaction` under `claude -p`

### What I did

Docs only: settings-reference (`idleCompaction`, "Change the idle compaction threshold"), prompt-caching, sessions,
headless. Not tested: the conditions need 100K+ tokens of context (the threshold floor) and about an hour idle, which
is not a cheap spike.

### What the docs say [doc]

- `idleCompaction`: "Idle compaction is on by default for conversations that meet all of these conditions:
  **Session**: you're in an interactive terminal session, in the VS Code extension's chat panel, or in the desktop
  app's Code tab …; **Auto-compaction** on; **Prompt cache**: one-hour TTL; **Size**: … default of 200,000;
  **Idle time**: about an hour has passed since the last request".
- Threshold: `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS`, "Values below `100000` are raised to `100000`".
- "If you see `Resumed from a summary to save usage`, Claude Code compacted the session you resumed." Setting the
  key to `false` turns off "idle compaction and the automatic summary on resume". Requires v2.1.290+.
- Related: `precomputeCompactionEnabled` (background summaries) is for interactive, background and desktop
  sessions, not listed for -p.
- Headless page: `claude -p` uses the `auto` auto-compact window unless one is set; nothing about idle compaction.

### Answer

The setting exists under the same name, but by the docs it applies to interactive surfaces only, not to `claude -p`
or resumed headless sessions. Whether the "automatic summary on resume" can trigger on `claude -p --resume` is not
stated; [inferred] unlikely, since it is described as a dialog/notice in interactive surfaces.

### Recommendation

Don't rely on it; the runner's between-wakes compaction (Q1) is the replacement and gives us the instructions and
timing we want. Put `"idleCompaction": false` in the runner's `--settings` so behaviour is the same if a future
version extends it to -p. Leave `autoCompactEnabled` on (safety net) and keep the default window (section 6 policy).

## 3. The D80 sub-agent hook under a realistic permission mode

### What I did

Hook: `PreToolUse`, matcher `Bash|Monitor`, in `--settings`; for inputs with `agent_id` it rewrites
`tool_input.command` via `updatedInput`. Prompt: the main thread (or only a `general-purpose` sub-agent, foreground)
runs `aw whoami sub`, `ls`, `aw send hello`, and the Monitor tool with `aw whoami mon`. Variants:

| Run | Mode / rules | Rewrite | Hook decision |
|---|---|---|---|
| q3_dontask_prefix | `--permission-mode dontAsk --allowedTools 'Bash(aw *),Agent'` | `AW_SUBAGENT=<id> AW_SUBAGENT_TYPE=<type> <cmd>` | none |
| q3_dontask_export | same | `export AW_SUBAGENT=… AW_SUBAGENT_TYPE=…; <cmd>` | none |
| q3_dontask_rule | same + `Bash(AW_SUBAGENT=* aw *)` | prefix | none |
| q3_accept_prefix | `acceptEdits`, `Bash(aw *),Agent` | prefix | none |
| q3_bypass_prefix | `bypassPermissions` | prefix | none |
| q3_dontask_hookallow | `dontAsk`, `Bash(aw *),Agent` | prefix | `allow` always |
| q3_dontask_awonly | `dontAsk`, `Bash(aw *),Agent,Monitor`, `--disallowedTools 'Bash(aw send *)'` | prefix, **only for a plain `aw …` command** | `allow` for those only |

### What I saw [verified]

- dontAsk + prefix: main `aw whoami main` ran; the sub-agent's call was denied:
  `"permission_denials":[{"tool_name":"Bash","tool_input":{"command":"AW_SUBAGENT=aad5aa9525bcc6b93 AW_SUBAGENT_TYPE=general-purpose aw whoami sub"}}]`.
- dontAsk + export: both `aw whoami sub` and `ls` denied ("Permission to use Bash has been denied because Claude Code
  is running in don't ask mode").
- dontAsk + extra rule `Bash(AW_SUBAGENT=* aw *)`: `aw` ran marked
  (`AW_SUBAGENT=a36ee7763e0dcb845 AW_SUBAGENT_TYPE=general-purpose`), but `AW_SUBAGENT=… ls` was denied. (And that
  rule is unsafe: the middle `*` also matches `AW_SUBAGENT=x rm -rf dir aw y`.)
- acceptEdits + prefix: both calls "This command requires approval" → denied in -p.
- bypassPermissions + prefix: both ran, `aw` saw the mark.
- dontAsk + hook `allow` always: both ran, marked. But this approves anything a sub-agent runs that no deny/ask rule
  covers — wider than the parent.
- **dontAsk + awonly** (the design below):

  ```
  Bash  aw whoami sub   -> "ok: acting as em (sub-agent a626d0ceb9de0f275)"
  Bash  ls              -> "(Bash completed with no output)"            # untouched, read-only set applies
  Bash  aw send hello   -> "Permission to use Bash with command AW_SUBAGENT=a626d0ceb9de0f275 … aw send hello has been denied."
  Monitor aw whoami mon -> started; aw.log: "=== aw whoami mon AW_AGENT=em AW_SUBAGENT=a626d0ceb9de0f275 AW_SUBAGENT_TYPE=general-purpose"
  hook.log: {"hook_event_name":"PreToolUse","agent_id":"a626d0ceb9de0f275","agent_type":"general-purpose","tool_name":"Monitor",
             "tool_input":{"command":"aw whoami mon","timeout_ms":60000,…},"permission_mode":"dontAsk"}
  ```

  So a deny rule still wins over the hook's `allow` (matches [doc: permissions, "PreToolUse hook decisions don't
  bypass permission rules … a matching deny rule blocks the call, and a matching ask rule still prompts"]), and
  deny rules "match past any leading assignment" [doc].
- Tools in this version (`system/init`): `Bash`, `Monitor`, `Task` (Agent), `CronCreate`, `ScheduleWakeup`,
  `Workflow`, `SendMessage`, `PushNotification`, `RemoteTrigger`, … Monitor is deferred: the sub-agent first called
  `ToolSearch select:Monitor`. Other shell-running tools: none besides Bash and Monitor here (no PowerShell on
  Linux). Docs: Monitor "uses the same permission rules as Bash" [doc: tools-reference]; Code Mode/Workflow tool
  calls reach `PreToolUse` under their own names [doc, not tested].
- No native per-sub-agent variable in the Bash environment: the sub-agent's command saw only session-wide ones
  (`CLAUDE_CODE_SESSION_ID`, `CLAUDE_PID`, `CLAUDE_CODE_MESSAGING_SOCKET`, `CLAUDE_CODE_SESSION_ATTENDED=0`,
  `CLAUDE_CODE_ENTRYPOINT=sdk-cli`, …). The hook mark is still needed.
- Side finding: the `-p` session loaded the owner's claude.ai connectors (`mcp__claude_ai_Gmail__*`,
  `…Google_Drive…`, etc.) into the tool list. [verified] A runner agent should not get those.

### Answer

- The plain D80 rewrite does **not** survive `dontAsk` or `acceptEdits`: the env-assignment prefix makes allow rules
  (and the read-only command set) stop matching, so sub-agent calls are denied — risk R2 is real. [verified]
- It works unchanged under `bypassPermissions`. [verified]
- It works under `dontAsk` if the hook rewrites **only a plain `aw …` command** (no `; & | $( ) \` < >` or newline)
  and returns `permissionDecision: "allow"` with the rewrite. That approves exactly what `Bash(aw *)` would have
  approved, deny/ask rules still apply, and every other command passes through untouched. [verified]
- `Monitor` exists, carries `agent_id`/`agent_type` into `PreToolUse`, and `updatedInput` applies with matcher
  `Bash|Monitor`. [verified]

### Recommendation

1. **Permission mode**: `dontAsk` plus a runner-owned allowlist (`Bash(aw *)`, the role's tools) and
   `--permission-prompts none` (or `permissions.denyInsteadOfPrompting`) so nothing ever waits. `bypassPermissions`
   also works with the simple hook but gives up the allowlist; use it only if roles need arbitrary shell and the box
   is the boundary. Avoid `auto` for now ("an `updatedInput` without a decision can be denied by the classifier"
   [doc], and the classifier adds cost) [not tested].
2. **Hook (L1+L2) rules**, for calls with `agent_id`, tools `Bash` and `Monitor`:
   - plain `aw <verb> …` that the sub-agent's type may use → rewrite with the `AW_SUBAGENT=… AW_SUBAGENT_TYPE=…`
     prefix and return `allow` (only if the runner's allowlist has `Bash(aw *)`; the hook must never allow more than
     the parent could);
   - plain `aw` write verb the type isn't granted → `deny` with "report to your parent; it posts for you" (L2);
   - any compound/substituted command whose text contains `aw` as a word → `deny` with "run `aw` as its own
     command" (closes the "`cd x && aw send`" hole the narrow rewrite leaves);
   - everything else → no output (untouched; normal permission rules and read-only set apply).
   This keeps L1's mark on every direct `aw` call. Scripts that call `aw` inside stay unmarked (fail-open, as
   already noted for L1; L5 remains the fix). `aw` and the service still check grants.
3. Also deny `aw` write verbs by rule for the whole session where the parent should not use them either; deny rules
   win over the hook's `allow`. [verified]
4. Runner `--settings` should also set `disableClaudeAiConnectors: true` (or the agent runs `--strict-mcp-config`
   with its own MCP list) so named agents don't inherit the owner's connectors. [inferred from the init tool list]

## 4. Role edits (`--append-system-prompt` on `--resume`)

### What I did

```sh
claude -p … --append-system-prompt "Role: always answer with the single word APPLE and nothing else." "What fruit? Say hi."   # q4a
claude -p … --resume $SID --append-system-prompt "…BANANA…" "What fruit now? Answer per your role."                          # q4b
claude -p … --resume $SID --append-system-prompt "…BANANA…" "/compact Keep the role text word for word. …"                 # q1a
claude -p … --resume $SID --append-system-prompt "…BANANA…" "What fruit now? …"                                              # q4c
claude -p … --resume $SID --system-prompt-snapshot off --append-system-prompt "…CHERRY…" "What fruit now? …"               # q4d
claude -p … --resume $SID --append-system-prompt "…DATE…" "What fruit now? …"                                                # q4e
```

### What I saw [verified]

```
q4a {"result":"APPLE"}    fresh
q4b {"result":"APPLE"}    resume with BANANA: old prompt kept
q1a compact_boundary       resume with BANANA, /compact
q4c {"result":"BANANA"}   after compaction: new prompt in effect
q4d {"result":"CHERRY"}   --system-prompt-snapshot off: new text used for this launch
q4e {"result":"BANANA"}   next plain resume (DATE on the flag): back to the recorded BANANA
```

Docs agree: "Claude Code builds the system prompt once, on a conversation's first request … Until the conversation is
compacted, every later request uses that recorded prompt, including after you return with `--resume` … it takes
effect once the conversation is compacted or when you start a new conversation"; `--system-prompt-snapshot off`
rebuilds the prompt on every request [doc: cli-reference, "System prompt flags in resumed conversations"]. Note: in
`--bare` mode recording is off unless `--system-prompt-snapshot on` [doc].

### Answer

A changed append-system-prompt does not take effect on resume. It takes effect after the next compaction (same
session, verified) or in a fresh session. `--system-prompt-snapshot off` applies it immediately but only while that
flag is passed, and it changes the prompt-cache prefix on every such launch [doc: prompt-caching].

### Recommendation

- Always pass the current per-agent prompt file (`--append-system-prompt-file`) on every run, fresh or resumed; it
  is harmless before compaction and becomes live at the next one. (Update architecture step 2, which says "fresh
  session only".)
- On a role edit, the runner marks the agent "role pending" and sends `/compact` at the next natural break (Q1
  path): the role then applies without losing the session. The turn-prompt reminder covers the gap until then.
  Keep `aw team restart <agent> --fresh` for real resets.
- Don't use `--system-prompt-snapshot off` in normal runs (cache churn); it is fine for a one-off while someone
  iterates on a role's wording.
- The `PreCompact` instructions should not tell the summary to keep the *old* role text word for word once the role
  lives in the system prompt; keep "user instructions, paths and IDs, open threads, memory pointers" instead, so a
  stale role doesn't survive in the summary next to the new system prompt. [inferred]
