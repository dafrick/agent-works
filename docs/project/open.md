# Open questions

Each question names where it gets answered. Remove an entry when it is answered, and record the answer where it
belongs (spec, ADR, or [decisions.md](decisions.md)).

## For slice 1

- **Sub-agent hook under the runner's permission mode** (D80): the spike found that the plain rewrite is denied
  under `dontAsk` ([research/runner-spikes.md](research/runner-spikes.md) 3); the proposed narrow design waits for
  the owner. → this exploration, then 1b.
- **An audit log, and what the Operations Manager may see** for metrics and process work (asked 2027-01-01).
  → this exploration; affects the 1a data model.
- **Notifications to the owner** outside the browser (phone push, email) for decisions and important items. → after
  slice 1; probably a watcher-like "notifier" starter.
- **The extension contract** (watchers, metrics, notifiers, UI API, prompts, harness adapters). Proposed on
  2026-12-30: executables with JSON on stdin and stdout, a contract version in every payload, `aw` for side effects,
  extensions never writing to the store; the harness adapter as the only in-process extension. The owner wants to
  go deeper before deciding. → its own exploration before 1b; watchers in 4.
- **Sanitising untrusted input** (D93): outside text (issues from strangers, via watchers) can carry prompt
  injection that reaches memory and actions. For now agent-works relies on the harness's own defences; a real
  answer (sanitising or isolating outside text before agents see it) is future work, before watchers bring in
  text from untrusted sources. → with watchers, slice 4.
- **Claude Code auto memory as a variant** (D38): worth testing once the files provider works. → 1b spike.

## Later

- **Per-harness enforcement of the sub-agent rule** (D15, D80) for harnesses other than Claude Code, and the
  fail-closed per-call ticket. → when a second harness or an MCP server of our own makes it matter.
- **Should process changes use OpenSpec** (D31)? → revisit after a few weeks of process log.
- **MCP server next to the CLI** (D6). → when a harness works better with MCP than with a shell.
- **Retention defaults** (how long consumed items stay). → slice 5.
- **macOS support** (launchd). → when someone needs it.
- **Name risk** (D1): if agent-works grows, check the pending AGENTWORKS trademark (US serial 99027729).
