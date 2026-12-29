# 0000. Record architecture decisions as ADRs

- Status: Accepted
- Date: 2026-12-29
- Authors: @dafrick
- Scope: `**`
- Change: add-repo-foundation
- Supersedes: none
- Overrides: none
- Enforced by: `adr-check`, review

## Summary

In the context of a service, a CLI and a runner built largely by agents, its own team included, facing decisions
that are easy to forget, re-argue or contradict, we decided to record each decision that outlives one change as a
numbered file in the repo that starts with its facts and a one-sentence summary, and not in design documents, chat
or a hand-kept index, to achieve one place where people and agents learn what was decided by reading only the top
of each file, accepting the cost of writing a record for each such decision.

## Context

agent-works is a message service, a CLI and a runner, and it will be built mostly by agents, its own team
included (principle 2). Some choices shape everything after them: how the pieces talk, what is core and what is a
starter, what a rule for the repo is. A choice made in one change is easy to lose once the change is archived.

Agents should be able to find the decisions that apply to a file without reading every record, and should be able
to tell a hard rule from a preference. Decisions belong in ADRs or OpenSpec (principle 7), so each needs one
clear home.

## Options considered

1. **Decisions inside each OpenSpec `design.md`**: close to the work, but archived with the change; decisions
   that span changes have no home.
2. **One file per decision (ADRs) in the repo**: a well-known format, reviewed in pull requests, keeps history by
   superseding; costs a little writing.
3. **A wiki or an external tool**: easy to edit, but drifts from the code and is not reviewed with it.
4. **A hand-kept index next to the records**: easy to read, but one more thing to keep in step, and it repeats
   what the files already say.

## Decision

ADRs MUST be kept in `docs/adrs/`, one file per decision. Anyone, person or agent, MAY propose one.

**What gets an ADR.** A decision gets an ADR when it outlives a single OpenSpec change: it shapes several
changes, sets a contract others build on, is a rule for the whole repo, or would be expensive to reverse.
Decisions inside one change SHOULD stay in that change's `design.md` and specs. When in doubt, start in
`design.md`, and promote the decision to an ADR when a second change depends on it. The records in this change
are about the repo only; product decisions come with slice 1.

**What stays out.** A record states the decision and the rules that follow from it. It MUST NOT carry what
belongs in OpenSpec: test cases, values that will be tuned, step-by-step procedures, or anything a spec already
says. It links to the spec instead.

**Format.** `template.md` defines the format, and the check enforces it. Every record MUST have, in this order:

1. The title `# NNNN. <Decision as a short phrase>`, with the number of its file.
2. The fact lines: **Status**; **Date** it was proposed; **Authors**, the GitHub handles of the people who made the
   decision, never an agent, even when an agent wrote the text; **Scope**, the path globs it applies to; **Change**,
   the OpenSpec change that brought it, or `none`; **Supersedes** and **Overrides**, links to other records, or
   `none`; **Enforced by**, the checks by name and `review` for judgment calls (ADR 0002).
3. **Summary**: one sentence: *In the context of …, facing …, we decided … and not …, to achieve …,
   accepting ….*
4. The sections **Context**, **Options considered**, **Decision**, **Consequences** and **Links**.

The top of a record, down to the summary, is enough to know what it decides, whether it still holds and whether
it matters for the work at hand. Readers read that much first and the rest only when they need it.

**Rule words.** Rules in the Decision section use the RFC 2119 words in capitals: MUST and MUST NOT allow no
exception without a new record; SHOULD and SHOULD NOT are the default, and a change that departs from them says
why; MAY is allowed, not required.

**Language.** Plain words, short sentences, no filler. Usually one to two pages. One decision per record.

**Status.** One of Proposed (under discussion in an open pull request), Accepted (in force), Rejected (turned
down, kept so the question is not raised again without new facts), Superseded by a newer record, or Deprecated
(no longer relevant, nothing replaces it). A Proposed record MUST NOT be merged: the check fails on it.

**Changing a decision.** Accepted records MUST NOT be rewritten. A new record lists the old one under
Supersedes, and the old one only gets its status changed to Superseded by the new one. Typos, broken links and
moved paths MAY be fixed at any time.

**Scope and overrides.** All records whose scope covers a file apply to it. A record MAY list another under
Overrides, and then says why in its Decision.

**No index.** The folder is the index. The tool prints the list from the files.

**Tooling.** A tool supports the records. Its exact commands are not part of this decision. It MUST:

- **create** a record from the template with the next free number, today's date and status Proposed (today:
  `just adr-new`);
- **list** the records with number, status and title, optionally only those whose scope covers a path, and with
  their summaries on request (today: `just adr-list`);
- **check** every record as part of the full check, so it runs on every pull request (today: `just adr-check`).

## Consequences

- Anyone can read why agent-works is built the way it is, and see what changed and when.
- An agent can list the records that cover a file before changing it and read only their summaries.
- Decisions are argued once, in the open, in the pull request that adds them.
- Writing a record adds a little time to changes that make real decisions; choices inside one change stay in
  its `design.md`, so the list stays short.
- `ls` alone does not show which records are in force; the list command does.
- The check is one more script to maintain.

## Links

- Michael Nygard, "Documenting Architecture Decisions" (2011).
- Olaf Zimmermann, "Y-Statements" (2012), the summary form.
- RFC 2119 and RFC 8174, the rule words.
- [ADR 0001](0001-plan-changes-with-openspec.md), [ADR 0002](0002-one-environment-and-blocking-checks.md),
  [template](template.md), the `adr-records` spec in `openspec/changes/add-repo-foundation/`.
