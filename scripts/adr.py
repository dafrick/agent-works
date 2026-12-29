"""The ADR tool (ADR 0000): create, list and check the records in docs/adrs/.

Usage, from anywhere in the repo:

    python3 scripts/adr.py new "<title>"
    python3 scripts/adr.py list [path] [--verbose]
    python3 scripts/adr.py check

The repo root comes from `git rev-parse --show-toplevel`, or from the ADR_ROOT environment variable.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ADR_DIR = "docs/adrs"
TEMPLATE = "template.md"
FACT_KEYS = (
    "Status",
    "Date",
    "Authors",
    "Scope",
    "Change",
    "Supersedes",
    "Overrides",
    "Enforced by",
)
SECTIONS = ("Context", "Options considered", "Decision", "Consequences", "Links")
STATUSES = ("Proposed", "Accepted", "Rejected", "Deprecated")

FILE_RE = re.compile(r"^(\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
TITLE_RE = re.compile(r"^# (\d{4})\. (\S.*)$")
FACT_RE = re.compile(r"^- ([A-Za-z ]+):(.*)$")
HEADING_RE = re.compile(r"^## (.+?)\s*$")
LINK_RE = re.compile(r"^\[(\d{4})\]\(([^)\s]+\.md)\)$")
SUPERSEDED_RE = re.compile(r"^Superseded by (\[\d{4}\]\([^)\s]+\.md\))$")
HANDLE_RE = re.compile(r"^@[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")
GLOB_RE = re.compile(r"^`([^`]+)`$")
SENTENCE_END_RE = re.compile(r"[.!?](?=\s|$)")


class UsageError(Exception):
    """A mistake in how the tool was called."""


@dataclass
class Record:
    """One record, parsed from the top of its file and its section headings."""

    file: str
    text: str
    number: str | None = None
    title_number: str | None = None
    title: str = ""
    facts: dict[str, str] = field(default_factory=dict[str, str])
    fact_order: list[str] = field(default_factory=list[str])
    headings: list[str] = field(default_factory=list[str])
    summary: str = ""

    @property
    def path(self) -> str:
        return f"{ADR_DIR}/{self.file}"


def parse(file: str, text: str) -> Record:
    """Parses a record; `file` is its name inside docs/adrs/."""
    record = Record(file=file, text=text)
    if match := FILE_RE.match(file):
        record.number = match.group(1)
    lines = text.splitlines()
    if lines and (match := TITLE_RE.match(lines[0])):
        record.title_number, record.title = match.group(1), match.group(2).strip()
    current: str | None = None
    summary: list[str] = []
    for line in lines[1:]:
        if heading := HEADING_RE.match(line):
            name = heading.group(1)
            current = name
            record.headings.append(name)
        elif current is None:
            fact = FACT_RE.match(line)
            if fact and fact.group(1) in FACT_KEYS:
                record.facts[fact.group(1)] = fact.group(2).strip()
                record.fact_order.append(fact.group(1))
        elif current == "Summary" and line.strip():
            summary.append(line.strip())
    record.summary = " ".join(summary)
    return record


def repo_root(root: Path | None = None) -> Path:
    """The repo root: `root` if given, else $ADR_ROOT, else the git top level."""
    if root is not None:
        return root
    if env := os.environ.get("ADR_ROOT"):
        return Path(env)
    out = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True
    )
    return Path(out.stdout.strip())


def tracked_files(root: Path) -> list[str]:
    """Every file git tracks under `root`, relative to it."""
    out = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, capture_output=True, text=True, check=True
    )
    return [f for f in out.stdout.split("\0") if f]


def load(root: Path) -> list[Record]:
    """Every record in docs/adrs/ (every `.md` file but the template), sorted by file name."""
    folder = root / ADR_DIR
    if not folder.is_dir():
        return []
    files = sorted(p.name for p in folder.iterdir() if p.suffix == ".md" and p.name != TEMPLATE)
    return [parse(f, (folder / f).read_text(encoding="utf-8")) for f in files]


def glob_regex(glob: str) -> re.Pattern[str]:
    """A regex for a path glob: `**` is any number of segments, `*` and `?` stay in one segment."""
    out = ""
    i = 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out += "(?:[^/]+/)*"
            i += 3
        elif glob.startswith("**", i):
            out += ".*"
            i += 2
        elif glob[i] == "*":
            out += "[^/]*"
            i += 1
        elif glob[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(glob[i])
            i += 1
    return re.compile(f"^{out}$")


def glob_matches(glob: str, path: str) -> bool:
    return glob_regex(glob).match(path) is not None


def scope_globs(value: str) -> list[str] | None:
    """The backticked, comma-separated globs of a Scope line, or None when it is malformed."""
    globs: list[str] = []
    for item in value.split(","):
        match = GLOB_RE.match(item.strip())
        if not match:
            return None
        globs.append(match.group(1))
    return globs


def links(value: str) -> list[tuple[str, str]] | None:
    """The (number, target) links of a Supersedes or Overrides line; None when it is malformed."""
    if value == "none":
        return []
    out: list[tuple[str, str]] = []
    for item in value.split(","):
        match = LINK_RE.match(item.strip())
        if not match:
            return None
        out.append((match.group(1), match.group(2)))
    return out


def superseded_by(status: str) -> tuple[str, str] | None:
    """The (number, target) link of a `Superseded by [NNNN](…)` status, else None."""
    match = SUPERSEDED_RE.match(status)
    if not match:
        return None
    link = links(match.group(1))
    return link[0] if link else None


def check_record(record: Record, files: list[str], root: Path) -> list[str]:
    """Problems inside one record."""
    problems: list[str] = []

    if record.number is None:
        problems.append("the file name must be NNNN-lower-case-hyphenated-title.md")
    if record.title_number is None:
        problems.append("the first line must be `# NNNN. <title>`")
    elif record.number is not None and record.title_number != record.number:
        problems.append(
            f"the title number {record.title_number} differs from the file number {record.number}"
        )

    missing = [k for k in FACT_KEYS if k not in record.facts]
    problems.extend(f"missing fact line `{k}`" for k in missing)
    doubled = sorted({k for k in record.fact_order if record.fact_order.count(k) > 1})
    problems.extend(f"fact line `{k}` appears more than once" for k in doubled)
    if not missing and not doubled and tuple(record.fact_order) != FACT_KEYS:
        problems.append(f"fact lines must be in this order: {', '.join(FACT_KEYS)}")

    if "Summary" not in record.headings:
        problems.append("missing section `## Summary`")
    else:
        sentences = len(SENTENCE_END_RE.findall(record.summary))
        if not record.summary or sentences != 1:
            problems.append("the summary must be one sentence")
    problems.extend(f"missing section `## {s}`" for s in SECTIONS if s not in record.headings)
    expected = ("Summary", *SECTIONS)
    present = [h for h in record.headings if h in expected]
    if len(present) == len(set(present)) and set(present) == set(expected):
        if tuple(present) != expected:
            problems.append(f"sections must be in this order: {', '.join(expected)}")
    elif len(present) != len(set(present)):
        problems.append("a section appears more than once")

    status = record.facts.get("Status")
    if status is not None:
        if status == "Proposed":
            problems.append("status is Proposed; it must be Accepted or Rejected before merge")
        elif status not in STATUSES and superseded_by(status) is None:
            problems.append(
                f"unknown status {status!r}; use Proposed, Accepted, Rejected, Deprecated "
                "or Superseded by [NNNN](NNNN-title.md)"
            )

    date = record.facts.get("Date")
    if date is not None:
        try:
            ok = datetime.date.fromisoformat(date).isoformat() == date
        except ValueError:
            ok = False
        if not ok:
            problems.append(f"date {date!r} must be a real date, YYYY-MM-DD")

    authors = record.facts.get("Authors")
    if authors is not None:
        handles = [h.strip() for h in authors.split(",")]
        if not authors or any(not HANDLE_RE.match(h) for h in handles):
            problems.append("Authors must be one or more GitHub handles, such as @dafrick")

    scope = record.facts.get("Scope")
    if scope is not None:
        globs = scope_globs(scope)
        if globs is None:
            problems.append(
                "Scope must be backticked path globs, comma-separated, such as `src/**`"
            )
        else:
            problems.extend(
                f"scope glob `{g}` matches no tracked file"
                for g in globs
                if not any(glob_matches(g, f) for f in files)
            )

    for key in ("Change", "Enforced by"):
        if record.facts.get(key) == "":
            problems.append(f"`{key}` must not be empty")

    for key in ("Supersedes", "Overrides"):
        value = record.facts.get(key)
        if value is None:
            continue
        parsed = links(value)
        if parsed is None:
            problems.append(f"{key} must be `none` or links such as [0003](0003-title.md)")
            continue
        problems.extend(
            f"{key} links to {target}, which does not exist"
            for _, target in parsed
            if not (root / ADR_DIR / target).is_file()
        )
    link = superseded_by(status) if status is not None else None
    if link is not None and not (root / ADR_DIR / link[1]).is_file():
        problems.append(f"Status links to {link[1]}, which does not exist")

    return [f"{record.path}: {p}" for p in problems]


def check_relations(records: list[Record]) -> list[str]:
    """Problems between records: duplicate numbers and one-sided supersedes."""
    problems: list[str] = []
    by_number: dict[str, list[Record]] = {}
    for r in records:
        if r.number is not None:
            by_number.setdefault(r.number, []).append(r)
    for number, same in sorted(by_number.items()):
        if len(same) > 1:
            names = ", ".join(r.path for r in same)
            problems.extend(f"{r.path}: number {number} is used by {names}" for r in same)

    def one(number: str) -> Record | None:
        same = by_number.get(number, [])
        return same[0] if len(same) == 1 else None

    for r in records:
        for number, _ in links(r.facts.get("Supersedes", "none")) or []:
            old = one(number)
            if old is None:
                continue
            link = superseded_by(old.facts.get("Status", ""))
            if link is None or link[0] != r.number:
                problems.append(
                    f"{r.path}: supersedes {old.path}, but {old.path} is not "
                    f"Superseded by [{r.number}]({r.file})"
                )
        link = superseded_by(r.facts.get("Status", ""))
        if link is not None and (new := one(link[0])) is not None:
            listed = [n for n, _ in links(new.facts.get("Supersedes", "none")) or []]
            if r.number not in listed:
                problems.append(
                    f"{r.path}: is superseded by {new.path}, but {new.path} does not list it "
                    "under Supersedes"
                )
    return problems


def check(root: Path) -> list[str]:
    """Every problem with the records under `root`, one line each."""
    records = load(root)
    files = tracked_files(root)
    problems = [p for r in records for p in check_record(r, files, root)]
    return problems + check_relations(records)


def slugify(title: str) -> str:
    """A file-name slug: lower case, words joined by hyphens."""
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def new(root: Path, title: str, today: datetime.date | None = None) -> str:
    """Creates the next record from the template; returns its path relative to `root`."""
    title = title.strip()
    slug = slugify(title)
    if not slug:
        raise UsageError('new needs a title, such as "Use SQLite"')
    folder = root / ADR_DIR
    template = folder / TEMPLATE
    if not template.is_file():
        raise UsageError(f"{ADR_DIR}/{TEMPLATE} does not exist")
    numbers = [int(m.group(1)) for p in folder.iterdir() if (m := re.match(r"^(\d{4})-", p.name))]
    number = f"{max(numbers, default=-1) + 1:04d}"
    path = f"{ADR_DIR}/{number}-{slug}.md"
    if (root / path).exists():
        raise UsageError(f"{path} already exists")
    date = (today or datetime.date.today()).isoformat()
    text = template.read_text(encoding="utf-8")
    text = re.sub(r"^# NNNN\. .*$", lambda _: f"# {number}. {title}", text, count=1, flags=re.M)
    text = re.sub(r"^- Status: .*$", "- Status: Proposed", text, count=1, flags=re.M)
    text = re.sub(r"^- Date: .*$", f"- Date: {date}", text, count=1, flags=re.M)
    (root / path).write_text(text, encoding="utf-8")
    return path


def plain(value: str) -> str:
    """A fact value without Markdown code and link markup."""
    value = re.sub(r"`([^`]*)`", r"\1", value)
    return re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", value)


def repo_relative(root: Path, path: str) -> str:
    """`path` (relative to the current folder, or absolute) as a path from the repo root."""
    resolved = (Path.cwd() / path).resolve()
    try:
        rel = resolved.relative_to(root.resolve()).as_posix()
    except ValueError:
        raise UsageError(f"{path} is outside the repo") from None
    return "" if rel == "." else rel


def covers(record: Record, path: str, folder: bool) -> bool:
    """True when the record's scope matches `path`, or something inside it when it is a folder."""
    if path == "":
        return True
    globs = scope_globs(record.facts.get("Scope", "")) or []
    return any(glob_matches(g, path) or (folder and glob_matches(g, f"{path}/_")) for g in globs)


def list_records(root: Path, path: str | None = None, verbose: bool = False) -> list[str]:
    """The lines `list` prints: `NNNN  <Status>  <Title>`, and the summary when verbose."""
    records = load(root)
    if path is not None:
        rel = repo_relative(root, path)
        folder = path.endswith("/") or (root / rel).is_dir()
        records = [r for r in records if covers(r, rel.rstrip("/"), folder)]
    lines: list[str] = []
    for r in records:
        number = r.number or r.title_number or "????"
        lines.append(f"{number}  {plain(r.facts.get('Status', '?'))}  {r.title}")
        if verbose:
            lines.append(f"      {r.summary}")
    return lines


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    parser = argparse.ArgumentParser(prog="adr.py", description="Create, list and check ADRs.")
    sub = parser.add_subparsers(dest="command", required=True)
    p_new = sub.add_parser("new", help="create a record from the template")
    p_new.add_argument("title")
    p_list = sub.add_parser("list", help="list records, optionally only those covering a path")
    p_list.add_argument("path", nargs="?")
    p_list.add_argument("--verbose", "-v", action="store_true", help="also show each summary")
    sub.add_parser("check", help="check every record")
    args = parser.parse_args(argv)
    base = repo_root(root)
    try:
        if args.command == "new":
            print(new(base, args.title))
        elif args.command == "list":
            for line in list_records(base, args.path, args.verbose):
                print(line)
        else:
            problems = check(base)
            for problem in problems:
                print(problem, file=sys.stderr)
            return 1 if problems else 0
    except UsageError as e:
        print(f"adr.py: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
