# Spec Delta

## Purpose

Defines how architecture decision records are written, found and checked, so people and agents can learn what was
decided, and which decisions apply to a file, by reading only the top of each record.

## ADDED Requirements

### Requirement: One record per decision
Each architecture decision SHALL be one file `docs/adrs/NNNN-<slug>.md`, where `NNNN` is a four-digit number unique
in the folder and `<slug>` is the lower-case, hyphenated title. `docs/adrs/template.md` SHALL define the format.

#### Scenario: Duplicate number
- **WHEN** two files in `docs/adrs/` start with the same number
- **THEN** the ADR check fails and names both files

### Requirement: Record header
Every record SHALL start with a title line `# NNNN. <title>` matching its file number, then the fact lines Status,
Date, Authors, Scope, Change, Supersedes, Overrides and Enforced by, in that order, then a `## Summary` section of
one sentence.

#### Scenario: Missing fact line
- **WHEN** a record has no `Scope` line
- **THEN** the ADR check fails and names the record and the missing line

#### Scenario: Title number differs from file number
- **WHEN** `0003-foo.md` has the title `# 0004. Foo`
- **THEN** the ADR check fails

### Requirement: Record body
After the summary, every record SHALL have the sections Context, Options considered, Decision, Consequences and
Links, in that order.

#### Scenario: Missing section
- **WHEN** a record has no `## Consequences` section
- **THEN** the ADR check fails and names the record and the section

### Requirement: Status values
Status SHALL be one of Proposed, Accepted, Rejected, Deprecated, or Superseded by a link to another record. The ADR
check SHALL fail while any record is Proposed, so a record cannot be merged undecided.

#### Scenario: Proposed record
- **WHEN** a record has status Proposed
- **THEN** the ADR check fails and says the record must be Accepted or Rejected before merge

#### Scenario: Unknown status
- **WHEN** a record has status Draft
- **THEN** the ADR check fails

### Requirement: Links between records stay consistent
Every record linked from Supersedes, Overrides or a Superseded-by status SHALL exist. A record that lists another
under Supersedes SHALL be named in that record's Superseded-by status, and the reverse.

#### Scenario: One-sided supersede
- **WHEN** 0005 lists 0002 under Supersedes but 0002 is still Accepted
- **THEN** the ADR check fails and names both records

#### Scenario: Broken link
- **WHEN** a record's Overrides line links to a file that does not exist
- **THEN** the ADR check fails

### Requirement: Authors are people
The Authors line SHALL list one or more GitHub handles and SHALL NOT be empty.

#### Scenario: Empty authors
- **WHEN** a record's Authors line is empty
- **THEN** the ADR check fails

### Requirement: Scope
The Scope line SHALL list one or more path globs relative to the repo root, where `**` matches any number of path
segments, and each glob SHALL match at least one tracked file.

#### Scenario: Glob that matches nothing
- **WHEN** a record's scope is `old-dir/**` and no tracked file is under `old-dir/`
- **THEN** the ADR check fails and names the glob

### Requirement: Create a record
The ADR tool SHALL create a new record from the template, with the next free number, a file name from the title,
today's date and status Proposed, and print its path.

#### Scenario: New record
- **WHEN** records 0000 to 0002 exist and a contributor runs `just adr-new "Use SQLite"`
- **THEN** `docs/adrs/0003-use-sqlite.md` is created from the template with title `# 0003. Use SQLite`, today's
  date and status Proposed

### Requirement: List records
The ADR tool SHALL list records with number, status and title, and SHALL be able to list only the records whose
scope covers a given path, and to include each record's summary.

#### Scenario: List for a path
- **WHEN** a contributor runs `just adr-list src/agent_works/cli.py`
- **THEN** only records whose scope matches that path are listed

#### Scenario: Verbose list
- **WHEN** a contributor runs `just adr-list --verbose`
- **THEN** each listed record also shows its summary
