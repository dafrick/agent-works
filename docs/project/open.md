# Open questions

Each question names where it gets answered. Remove an entry when it is answered, and record the answer where it
belongs (spec, ADR, or [decisions.md](decisions.md)).

## For slice 1

- **Wire format and HTTP stack.** Standard library `http.server` or a small dependency; JSON shapes; how the runner
  is notified of new inbox items (server-sent events, long poll, or a signal). → 1a design.
- **`aw` CLI questions left** ([cli.md](cli.md) section 9.1): owner-only commands from the owner's own harness
  sessions, and whether `thread show` consumes. → 1a design.
- **How the agent tells the runner a turn ended at a natural break**, and how compaction is triggered then in
  headless Claude Code. → 1b design; may need a spike.
- **How a role edit reaches a running agent.** A fresh session (`aw team restart --fresh`) versus a message with the
  change. Claude Code's docs say to change the system prompt only in new conversations. → 1b design.
- **Whether `idleCompaction` matters under `claude -p`.** The docs describe it for interactive sessions. → 1b spike.
- **Where the UI port comes from** (fixed in `instance.toml`, or picked and registered). → 1a/1c design.
- **Review the service API** ([api.md](api.md)) and its proposed decisions D57-D68, plus its open questions
  (section 9.1). → owner review, then the 1a spec.
- **Who may act as the owner.** Today: anyone on the machine without `AW_AGENT`. D56 guards the CLI against
  harness sessions; the UI's HTTP path, where most owner decisions come from, still accepts any local caller. How
  does the service recognise the owner's browser? → 1a design.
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

- **Per-harness enforcement of the sub-agent rule** (D15). → when a harness makes it possible.
- **Should process changes use OpenSpec** (D31)? → revisit after a few weeks of process log.
- **MCP server next to the CLI** (D6). → when a harness works better with MCP than with a shell.
- **Retention defaults** (how long consumed items stay). → slice 5.
- **macOS support** (launchd). → when someone needs it.
- **Name risk** (D1): if agent-works grows, check the pending AGENTWORKS trademark (US serial 99027729).
