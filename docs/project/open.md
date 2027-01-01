# Open questions

Each question names where it gets answered. Remove an entry when it is answered, and record the answer where it
belongs (spec, ADR, or [decisions.md](decisions.md)).

## For slice 1

- **HTTP stack.** Standard library `http.server` or a small dependency ([api.md](api.md) section 9.1). The JSON
  shapes and how the runner is notified are proposed in api.md (D57, D64, D65). → 1a design.
- **How the agent tells the runner a turn ended at a natural break**, and how compaction is triggered then in
  headless Claude Code. → 1b design; may need a spike.
- **How a role edit reaches a running agent.** A fresh session (`aw team restart --fresh`) versus a message with the
  change. Claude Code's docs say to change the system prompt only in new conversations. → 1b design.
- **Whether `idleCompaction` matters under `claude -p`.** The docs describe it for interactive sessions. → 1b spike.
- **Where the UI port comes from** (fixed in `instance.toml`, or picked and registered). → 1a/1c design.
- **Review the service API** ([api.md](api.md)) and its proposed decisions D57-D69, plus its open questions
  (section 9.1). → owner review, then the 1a spec.
- **Sub-agent hook, to verify in 1b** (D80): the `PreToolUse` hook under the runner's real permission mode, and
  the Monitor tool ([research/subagent-identity.md](research/subagent-identity.md)). → 1b spike.
- **Who may act as the owner.** Today: anyone on the machine without `AW_AGENT`. D56 guards the CLI against
  harness sessions; the UI's HTTP path, where most owner decisions come from, still accepts any local caller. How
  does the service recognise the owner's browser? Proposed: `aw open` and a signed session cookie (api.md 3.2,
  D59). → api.md review, 1a design.
- **Notifications to the owner** outside the browser (phone push, email) for decisions and important items. → after
  slice 1; probably a watcher-like "notifier" starter.
- **The extension contract** (watchers, metrics, notifiers, UI API, prompts, harness adapters). Proposed on
  2026-12-30: executables with JSON on stdin and stdout, a contract version in every payload, `aw` for side effects,
  extensions never writing to the store; the harness adapter as the only in-process extension. The owner wants to
  go deeper before deciding. → its own exploration before 1b; watchers in 4.
- **Memory and untrusted input.** Writable memory can be poisoned through prompt injection. Sessions that process
  outside text (issues from strangers, via watchers) may need read-only memory or reviewed writes. → 1b design, 4.
- **Claude Code auto memory as a variant** (D38): worth testing once the files provider works. → 1b spike.

## Later

- **Per-harness enforcement of the sub-agent rule** (D15, D80) for harnesses other than Claude Code, and the
  fail-closed per-call ticket. → when a second harness or an MCP server of our own makes it matter.
- **Should process changes use OpenSpec** (D31)? → revisit after a few weeks of process log.
- **MCP server next to the CLI** (D6). → when a harness works better with MCP than with a shell.
- **Retention defaults** (how long consumed items stay). → slice 5.
- **macOS support** (launchd). → when someone needs it.
- **Name risk** (D1): if agent-works grows, check the pending AGENTWORKS trademark (US serial 99027729).
