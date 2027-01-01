# Vision

## The problem

One person can now run several AI coding agents at once, for days. Without structure that falls apart:

- agents work out of sight; the owner does not know who is doing what, who is stuck, or who is waiting on them;
- questions and decisions for the owner are scattered across terminals and chats;
- agents forget their role over long sessions, and the role was never written down anyway;
- there is no shared place where agents hand work to each other;
- nobody watches whether the process works, so it never improves.

## What agent-works is

A backbone for running a **team of AI agents** on a codebase, led by one human, the **owner**. The owner runs the
team from **one web page** and talks only to a small number of **named agents** (an Engineering Manager, an Operations
Manager, and whoever else the team needs). Named agents do the work through **sub-agents** they start and manage.

agent-works provides:

- **a stateful service** where agents and the owner exchange messages in threads, and where agents post updates
  (FYI), decisions for the owner (with options, or free text), and to-dos for the owner;
- **status**: what each named agent is doing, whether it is active or idle, and what sub-agents it is running;
- **metrics** and a dashboard, curated by the Operations Manager;
- **one CLI, `aw`**, through which agents use all of it, whatever harness runs them (Claude Code, Codex, ...);
- **a runner** that starts each named agent, wakes it on events, messages or a schedule, keeps its session and its
  role, and restarts it;
- **watchers** that turn outside events (a new GitHub issue, a failed CI run, a Jira ticket) into events for an agent;
- **starters**: role definitions, a team prompt, watchers, metrics, a UI and project-doc layouts that an instance
  copies once and then owns.

## Two modes

- **Project mode**: a kickoff describes the project in the repo (or in Jira, or issues); the team works until it is
  done.
- **Continuous mode**: the team works on what comes in: feature requests, bugs, CI failures.

A mode is a starting point, not a type. An instance usually starts in project mode and moves to continuous mode when
the project is done; the Operations Manager does that by adding starters (roles, watchers) and changing configuration.

## Who it is for

- First: the owner of this repo, running teams on their own projects on their own machine.
- Then: anyone who wants to do the same. agent-works is public (Apache-2.0) and meant to be forked and changed.

## What makes it different

- **Every instance is customized** (principle 1). The core is small and shared; roles, metrics, process, UI and
  project docs are starters that diverge from day one.
- **The process improves itself** (principle 4). The Operations Manager can change any part of the process,
  agent-works included, while the team runs.
- **Harness-agnostic** (principle 3). Agents only need a shell and `aw`.
- **Simple**: plain Python, SQLite, systemd user services. The previous, private version worked because it was
  not over-complicated.

## Out of scope (for now)

- More than one owner per instance; access control between humans.
- Running across several machines or in the cloud (principle 8: self-hosted, next to the agents).
- Custom wrappers around tools agents already have (`gh`, Jira CLIs), unless there is a clear need (principle 6).
- A hosted product.

## Example team

The previous version ran this team. It is the menu the starters will offer, not a required set. Only the
Engineering Manager and the Operations Manager are mandatory.

| Role | Does |
|---|---|
| Engineering Manager (EM) | Coordinates the project or the incoming work; hands tasks to builders, analysts and reviewers (sub-agents). |
| Operations Manager (OM) | Owns the process and agent-works itself: metrics, dashboard, what is surfaced to the owner, process improvements. The owner's channel for process changes. |
| Release Manager | Optional, when merge load is high: merge queues, rebases, fixing merge issues through builders, rerunning CI, pinging agents whose PRs need work. |
| Bug Triage | Looks at new bugs from the EM, GitHub issues or Jira; reproduces, sorts, routes. |
| Tester | Manual and hardware-in-the-loop tests, smoke, release, longevity and evaluation runs; reproduces issues and validates fixes. |
| Personal Assistant (PA) | Investigations for the owner outside the project. |
| Custom | Any role an instance needs, with any name. |
