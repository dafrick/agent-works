# agent-works

agent-works lets a human owner run a team of named AI agents on a codebase from one web page. The owner sees
messages and threads with the agents, decisions to make, to-dos, each agent's status, and metrics. A team works
either continuously or on one project at a time.

It has three parts: a service, one CLI (`aw`) that agents use, and a runner that starts and resumes them. It does not
depend on one LLM harness: Claude Code, Codex and others work through the same CLI.

## Status

Early: the repo foundation is in place; nothing usable yet.

## Learn more

- [principles.md](principles.md): the principles behind every design decision.
- [`openspec/`](openspec/): planned changes (`openspec/changes/`) and current behaviour (`openspec/specs/`).
- [`docs/adrs/`](docs/adrs/): architecture decision records.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). To report a vulnerability, see [SECURITY.md](SECURITY.md).

## License

[Apache-2.0](LICENSE).
