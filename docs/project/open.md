# Open questions

Each question names where it gets answered. Remove an entry when it is answered, and record the answer where it
belongs (spec, ADR, or [decisions.md](decisions.md)).

## For slice 1

- **Wire format and HTTP stack.** Standard library `http.server` or a small dependency; JSON shapes; how the runner
  is notified of new inbox items (server-sent events, long poll, or a signal). → 1a design.
- **Exact `aw` command names and output.** [architecture.md](architecture.md) section 4 is the plan. → 1a spec.
- **How the agent tells the runner a turn ended at a natural break**, and how compaction is triggered then in
  headless Claude Code. → 1b design; may need a spike.
- **How a role edit reaches a running agent.** A fresh session (`aw team restart --fresh`) versus a message with the
  change. Claude Code's docs say to change the system prompt only in new conversations. → 1b design.
- **Whether `idleCompaction` matters under `claude -p`.** The docs describe it for interactive sessions. → 1b spike.
- **Where the UI port comes from** (fixed in `instance.toml`, or picked and registered). → 1a/1c design.
- **Who may run `aw` as the owner.** Today: anyone on the machine without `AW_AGENT`. Enough for one owner on one
  machine? → 1a design.
- **Notifications to the owner** outside the browser (phone push, email) for decisions and important items. → after
  slice 1; probably a watcher-like "notifier" starter.

## Later

- **Per-harness enforcement of the sub-agent rule** (D15). → when a harness makes it possible.
- **Should process changes use OpenSpec** (D31)? → revisit after a few weeks of process log.
- **MCP server next to the CLI** (D6). → when a harness works better with MCP than with a shell.
- **Retention defaults** (how long consumed items stay). → slice 5.
- **macOS support** (launchd). → when someone needs it.
- **Name risk** (D1): if agent-works grows, check the pending AGENTWORKS trademark (US serial 99027729).
