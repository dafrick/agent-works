# Principles

These guide every design decision in agent-works. When a proposal conflicts
with one of them, the proposal has to say why.

## 1. Every instance is customized

Every team that runs agent-works will need its own roles, metrics, process and
UI, and those will keep changing as the process improves. So agent-works has two
kinds of parts:

- **Core**: the backbone that every instance shares and updates from upstream,
  such as the inbox and message service, the CLI and the runner. Core changes
  carefully and stays backward compatible.
- **Starters**: role definitions, metrics, the UI, process docs and event rules.
  They are copied into an instance once and then belong to that instance. They
  are expected to diverge. How a project is described (docs in the repo, Jira,
  GitHub issues) is part of this: agent-works may suggest layouts but doesn't
  require one. Upstream improvements to starters are offered, never
  applied automatically.

## 2. We build agent-works with agent-works

We use agent-works to build agent-works as early as possible. The first team is
the smallest one that works: an Engineering Manager and an Operations Manager, the
only two mandatory named agents.

## 3. Agnostic to the LLM harness

Agents use agent-works through one unified CLI, whatever harness runs them
(Claude Code, Codex, others). Even if several services sit behind it, agents see
one tool. Where something has to be harness-specific, such as starting and
resuming a session, it sits behind a small adapter.

## 4. The whole process can be changed by the team

The Operations Manager can change any part of the process while the team is running:
roles, metrics, watchers, the UI, and agent-works itself. That only works if it
stays simple: plain, readable Python, the boring option first, a new moving part
only when a real need shows up.

## 5. The owner talks to named agents only

The owner works with named agents: messages, decisions, to-dos. Sub-agents
are run by a named agent and their work reaches the owner only through it. They
don't message the owner or other named agents, can't be messaged, and don't post
decisions. Their parent reports their status.

## 6. Use existing tools before building integrations

Agents already have `gh`, Jira CLIs and similar tools, and harnesses come with
sub-agents built in. Prefer telling agents how to use those over wrapping them.
Every custom integration is one more surface to maintain.

## 7. State lives where it belongs

Each piece of state has one canonical home, and agents keep it there: work status
on the issue that tracks it, decisions in ADRs or OpenSpec, code state in git.
An agent's own notes hold only what has no other home, and stay small. This is a
rule for the agents a team runs as much as for agent-works itself.

## 8. Self-hosted, next to the agents

For now, agent-works runs on the same machine as the agents, for a single owner.
