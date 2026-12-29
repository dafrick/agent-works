# AGENTS.md

- Start here: [docs/project/status.md](docs/project/status.md) says where the work stands and what to do
  next; [docs/project/README.md](docs/project/README.md) lists the rest of the project docs.
- What this is: [README.md](README.md). Why it is built the way it is: [principles.md](principles.md).
- How to work here (changes, environment, commands, conventions): [CONTRIBUTING.md](CONTRIBUTING.md). It applies to
  agents as much as to people.
- Commands: run `just help` first. Run `just check` and see it pass before every push (the pre-push hook enforces
  it); never push to find out whether CI passes.
- Decisions: before changing a file, run `just adr-list <path>` and read the summaries of the records that apply
  ([`docs/adrs/`](docs/adrs/)). Read the rest of a record only when you need it.
- Planned work: [`openspec/changes/`](openspec/changes/); current behaviour: [`openspec/specs/`](openspec/specs/).
- Finishing a change: tick its tasks in the pull requests that do them, except the last: a pull request of its own
  ticks that one and runs `openspec archive <change> --yes` (see "How a change is made" in CONTRIBUTING).
- Commits and pull requests: no AI attribution lines (no `Co-Authored-By` for an agent, no "Generated with"
  footer, no session links).
