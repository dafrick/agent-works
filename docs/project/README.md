# Project: building agent-works

This folder describes the project of building agent-works: what it is for, how it is built, what has been decided,
what is still open, and where the work stands. It is the starting point for anyone, person or agent, who picks up
the work.

- Mode: **project** (kickoff to first usable version). When the roadmap is done, the team's Operations Manager moves
  the instance to continuous mode.
- Current phase: see [status.md](status.md).

## Read in this order

1. [status.md](status.md): where the work stands and what to do next. Short; read it first, every time.
2. [vision.md](vision.md): what agent-works is for, who uses it, what is out of scope.
3. [concepts.md](concepts.md): the model: owner, named agents, sub-agents, items, modes, starters.
4. [architecture.md](architecture.md): how it is built: components, data model, identity, runner, layout.
5. [roadmap.md](roadmap.md): the slices, and when each is done.
6. [decisions.md](decisions.md): what was decided while exploring, and why.
7. [open.md](open.md): questions still open, and where each gets answered.
8. [cli.md](cli.md): the `aw` CLI: design rules, discoverability, every command, how it is checked.
9. [api.md](api.md): the service's HTTP API that `aw` and the UI share: transports, identity, endpoints, stream.

[principles.md](../../principles.md) sits above all of these: when a document here disagrees with a principle,
the principle wins until someone changes it on purpose.

## How these documents relate to specs and ADRs

These documents are the baseline the first changes are planned from. They are not the source of truth for
behaviour or for architecture decisions:

- Behaviour lives in OpenSpec specs (`openspec/specs/`), written change by change (ADR 0001).
- Architecture decisions that outlive one change live in ADRs (`docs/adrs/`, ADR 0000).

When a change turns something here into a spec or an ADR, the entry in [decisions.md](decisions.md) becomes a link,
and the text here is cut to a pointer if it would otherwise repeat the spec. Over time this folder shrinks to vision,
roadmap, status and open questions.

## This layout is also a starter

This is the first example of how a project in project mode can be documented. agent-works will offer it as a
starter (principle 1); other instances may describe their project in Jira, in issues or in a different layout.
