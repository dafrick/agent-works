# Concepts

The vocabulary of agent-works. [architecture.md](architecture.md) says how each piece is built.

## People and agents

```
                        +------------------+
                        |      OWNER       |   one human per instance
                        +--------+---------+
                                 | messages, decisions, to-dos
                                 | (only with named agents)
            +--------------------+--------------------+
            v                    v                    v
     +-------------+      +-------------+      +-------------+
     | @em (named) |<---->| @om (named) |<---->| ...(named)  |   named agents talk to the
     +------+------+      +------+------+      +------+------+   owner and to each other
            |                    |                    |
       starts and           starts and           starts and
       manages              manages              manages
            v                    v                    v
     builder, analyst,     analyst, builder     tester, builder ...
     reviewer (sub)        (sub)                (sub)           sub-agents: no inbox; rights
                                                                per type, writes only as
                                                                their parent
```

- **Owner**: the human who runs the team. Uses only the web page (and, if they like, `aw`).
- **Named agent**: a long-lived agent with a role, a **handle** and a **title** (D42): `@em` and "Engineering
  Manager", `@om` and "Operations Manager", or any custom pair. The handle is its id in `aw` and in mentions, written
  `@em` (D82; `aw` also accepts `em`); the owner is `@owner`. The title is what the UI shows, next to the handle. It
  has an inbox, a status, a session, and a runner that wakes it. The owner can message it; it can message the owner
  and other named agents, post updates to the owner, and address decisions and to-dos to the owner or to any other
  named agent (D84).
- **Sub-agent**: a short-lived worker a named agent starts for one task. It has a **role** or type (builder,
  analyst, reviewer, tester, researcher, or any other; the list is a suggestion) and a label, unique within its
  parent: `@em/ae15a2`. Prefer the harness's built-in sub-agents. A sub-agent has no inbox and can't be messaged; its
  work reaches others through its parent. What it may do comes from its type, set per instance in `team.toml`
  (D81): by default it reads and reports its own progress; a type may be granted replying, sending or posting, and
  then writes on its parent's behalf, always shown as "@em (via ae15a2, builder)". It never answers decisions,
  completes to-dos or consumes its parent's inbox. Its status comes from the harness where it reports sub-agents,
  otherwise from its parent. It uses its own restricted command, `aw-sub --as ae15a2 <command>`, not `aw` (D99).
  Claude Code enforces this through a hook that allows or denies its commands (D80); other harnesses through the
  prompt.
- **Team**: the set of named agents of one instance. The smallest team is EM + OM; both are mandatory. (Until
  slice 2 the team is the EM alone; the OM joins in slice 2.)

## Roles and prompts

- **Team prompt** (`team.md`): rules every named agent follows, for example principle 7 (state lives where it
  belongs), how to use `aw`, how to report sub-agent status, and that sub-agents use `aw-sub`.
- **Role prompt** (`roles/<name>.md`): what this agent is for, what it owns, how it works.
- The runner joins them into the agent's **system prompt**, per agent: no agent sees another agent's role. Roles never
  go in `CLAUDE.md` or `AGENTS.md`, which every agent in the directory would load.

## Items and threads

Everything the owner and the agents exchange is an **item**. Items of most kinds live in **threads**; a reply is an
item in the same thread.

| Kind | Threaded | From -> to | Consumed when | Extra |
|---|---|---|---|---|
| `message` | yes | owner or named agent -> named agent or owner | read, per recipient | |
| `update` | yes | named agent -> owner (FYI) | read | |
| `decision` | yes | named agent -> owner or named agent | decided, by its recipient | options to choose from, plus a free-text answer |
| `todo` | yes | named agent -> owner or named agent | done, by its recipient | |
| `event` | no | watcher (or `aw event emit`) -> named agent | handled by its target | source, type, payload |

- **Consumed** items leave the inbox and the owner's queues. They are kept, and pruned later by a retention policy.
- The **inbox** of an agent (or the owner) is everything addressed to it and not yet consumed by it.
- Consumption is tracked **per recipient** for every kind (D72). A message to two agents stays in the inbox of the
  one that has not read it yet; a decision has one recipient, usually the owner, and only that recipient's answer
  consumes it. `@em` may ask `@om` which metric gates releases; that decision is in `@om`'s inbox and in the
  thread, not in the owner's queue.
- Items can be marked **important**.

### Message format

Item bodies are **GitHub-flavoured Markdown** (D41): formatting, links (bare URLs become links), tables, task lists,
code blocks. Raw HTML is shown as text, never rendered, because bodies can carry outside text. No images for now.
References become links in the UI: `@em` (an agent), `thread:42` (a thread), `#123` (an issue or PR of the
instance's repo), commit SHAs. Short fields stay plain text: thread subjects, decision option labels, status lines.
A body has a size limit; longer content goes in a file or a PR, linked from the message.

## Instance

One running agent-works for one project: its service, its runners, its state, its process. One machine can run
several instances. An instance is found from **where you run `aw`** (the working directory), and the acting agent
from the **environment its runner set**: no tokens in an agent's context.

## Core and starters

- **Core**: shared, updated from upstream, kept backward compatible: the service and its modules, the `aw` CLI, the
  runner and its harness adapters, the watcher framework.
- **Starters**: copied into an instance and then owned by it: team prompt, role definitions, watchers, metric
  definitions, the UI, project-doc layouts. Upstream improvements to starters are offered, never applied
  automatically. Starters can be added at any time, not only at setup.

## Process and process repo

The **process** of an instance is its starters as they have been changed: team prompt, roles, watchers, metrics, UI,
configuration. It lives in the **process repo**: a separate git repo nested at `<project>/.agent-works/`, ignored by
the project repo, with its own history and remote. Checking out a branch of the project never changes the running
team. The process can be private while the project is public.

Every process change is a commit in the process repo plus a short entry in its **process log**: what changed, why,
the expected effect and on which metric, a date to review it, and later the outcome. The Operations Manager reviews
entries on their date. (OpenSpec for process changes may come later, if needed.)

## Modes and phase

- **Mode** (project or continuous) is chosen at setup and decides which starters an instance begins with. Core never
  branches on it.
- **Phase** is a small piece of state of its own (current phase and history), in both modes, for example
  `kickoff`, `build`, `stabilize`, `continuous`.

## Scheduled messages

A named agent keeps a commitment ("report back on Friday", "check CI again in an hour") by scheduling a **message to
itself**, or to another named agent. Until it is due it is not in anyone's inbox; at its time it is delivered like any
message and wakes the target. It can carry a link (an issue, a PR) and can repeat. The owner sees every pending
scheduled message in the UI and can cancel it. Recurring schedules of an agent (the OM's daily metrics review) are
scheduled messages too, so there is one way to wake an agent on time.

When it comes due, a scheduled message becomes an ordinary `message` item, marked with the schedule it came from, in
a thread (D40):

- scheduled with `--thread <id>`: in that thread, where the commitment was made, so it arrives with its context;
- otherwise the first delivery opens a new thread, and a repeating schedule posts every later delivery into that
  same thread, so the history of a routine builds up in one place.

Only the target gets it in its inbox; others in the thread see it in the history. Threads have no types: the kind
belongs to each item.

## Watchers and tools

- **Watcher** (inbound): a small rule, in Python, that turns something happening outside (a new issue, a failed CI
  run, a Jira change) into an `event` for a named agent, or wakes it. Watchers are starters.
- **Tool** (outbound): how an agent acts on the outside world. Usually an existing CLI (`gh`, a Jira CLI) that the
  role prompt explains; agent-works may ship some basic tools of its own and grow them.

## Memory

Principle 7: each piece of state has one home. Work status goes on the issue, decisions in ADRs or OpenSpec, code in
git. What has no other home (what an agent has learned about the owner and the work) is
the named agent's **memory**: persistent, surviving compaction and new sessions, and given back to the agent by the
runner. How memory is stored and used sits behind a small abstraction, a **memory provider**, so it can change as
models and tools change.

The first provider is our own, plain files (D38), in the same format as Claude Code's memory: a flat directory per
named agent, one memory per file with a short frontmatter (`name`, `description`, and a `type`: `user` for what it
knows about the owner, `feedback` for guidance and lessons, `project` for facts about the work, `reference` for
pointers), and `MEMORY.md` as an index of one line per memory. Memory links to canonical state and never copies it:
open conversations are `aw` threads, and commitments are scheduled messages (above), not memory. The harness's own
memory (Claude Code auto memory, Codex memories) is turned off, so memory behaves the same in every harness; using
the same format keeps the models on familiar ground and makes the built-in memory easy to test as a variant.
