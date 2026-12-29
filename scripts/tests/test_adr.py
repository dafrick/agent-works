"""Tests for scripts/adr.py, one or more per scenario of the adr-records spec."""

from __future__ import annotations

import datetime
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import adr

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "adr.py"
TEMPLATE = REPO / "docs" / "adrs" / "template.md"


def record(
    number: str,
    title: str = "Foo",
    *,
    status: str = "Accepted",
    title_number: str | None = None,
    authors: str = "@dafrick",
    scope: str = "`**`",
    supersedes: str = "none",
    overrides: str = "none",
    summary: str = "In the context of tests, we decided to test, to achieve confidence.",
    drop_fact: str | None = None,
    drop_section: str | None = None,
) -> str:
    facts = {
        "Status": status,
        "Date": "2026-12-29",
        "Authors": authors,
        "Scope": scope,
        "Change": "add-repo-foundation",
        "Supersedes": supersedes,
        "Overrides": overrides,
        "Enforced by": "`adr-check`, review",
    }
    lines = [f"# {title_number or number}. {title}", ""]
    lines += [f"- {k}:{' ' + v if v else ''}" for k, v in facts.items() if k != drop_fact]
    lines += ["", "## Summary", "", summary, ""]
    for section in adr.SECTIONS:
        if section != drop_section:
            lines += [f"## {section}", "", "Text.", ""]
    return "\n".join(lines)


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A git repo with the real template, one tracked source file and no records."""
    git(tmp_path, "init", "-q")
    (tmp_path / "docs" / "adrs").mkdir(parents=True)
    shutil.copy(TEMPLATE, tmp_path / "docs" / "adrs" / "template.md")
    (tmp_path / "src" / "agent_works").mkdir(parents=True)
    (tmp_path / "src" / "agent_works" / "cli.py").write_text("")
    git(tmp_path, "add", ".")
    return tmp_path


def write(root: Path, name: str, text: str) -> None:
    (root / "docs" / "adrs" / name).write_text(text)


def run(root: Path, *argv: str) -> int:
    return adr.main(list(argv), root=root)


# --- The real records -------------------------------------------------------------------------


def test_real_records_pass() -> None:
    assert adr.check(REPO) == []


def test_template_is_not_a_record(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(repo, "check") == 0
    assert run(repo, "list") == 0
    assert capsys.readouterr().out == ""


def test_valid_record_passes(repo: Path) -> None:
    write(repo, "0000-foo.md", record("0000"))
    assert adr.check(repo) == []


# --- One record per decision ------------------------------------------------------------------


def test_duplicate_number_names_both_files(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write(repo, "0003-foo.md", record("0003"))
    write(repo, "0003-bar.md", record("0003", "Bar"))
    assert run(repo, "check") == 1
    err = capsys.readouterr().err
    assert "docs/adrs/0003-foo.md" in err
    assert "docs/adrs/0003-bar.md" in err
    lines = err.splitlines()
    assert lines
    assert all(re.match(r"^docs/adrs/\S+\.md: ", line) for line in lines)


@pytest.mark.parametrize("name", ["3-foo.md", "0003_foo.md", "0003-Foo.md", "0003-.md"])
def test_bad_file_name_fails(repo: Path, name: str) -> None:
    write(repo, name, record("0003"))
    assert any(p.startswith(f"docs/adrs/{name}: the file name") for p in adr.check(repo))


# --- Record header ----------------------------------------------------------------------------


def test_missing_fact_line_names_record_and_line(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(repo, "0000-foo.md", record("0000", drop_fact="Scope"))
    assert run(repo, "check") == 1
    assert "docs/adrs/0000-foo.md: missing fact line `Scope`" in capsys.readouterr().err


def test_fact_lines_out_of_order_fail(repo: Path) -> None:
    text = record("0000").replace("- Change: add-repo-foundation\n", "")
    text = text.replace(
        "- Status: Accepted\n", "- Change: add-repo-foundation\n- Status: Accepted\n"
    )
    write(repo, "0000-foo.md", text)
    assert any("fact lines must be in this order" in p for p in adr.check(repo))


def test_title_number_differs_from_file_number(repo: Path) -> None:
    write(repo, "0003-foo.md", record("0003", title_number="0004"))
    problems = adr.check(repo)
    assert problems == [
        "docs/adrs/0003-foo.md: the title number 0004 differs from the file number 0003"
    ]


def test_missing_title_fails(repo: Path) -> None:
    write(repo, "0000-foo.md", record("0000").replace("# 0000. Foo", "Foo"))
    assert any("the first line must be" in p for p in adr.check(repo))


@pytest.mark.parametrize(
    "summary", ["", "One sentence. And another one.", "No sentence end at all"]
)
def test_summary_must_be_one_sentence(repo: Path, summary: str) -> None:
    write(repo, "0000-foo.md", record("0000", summary=summary))
    assert "docs/adrs/0000-foo.md: the summary must be one sentence" in adr.check(repo)


def test_bad_date_fails(repo: Path) -> None:
    write(repo, "0000-foo.md", record("0000").replace("2026-12-29", "2026-02-30"))
    assert any("must be a real date" in p for p in adr.check(repo))


# --- Record body ------------------------------------------------------------------------------


@pytest.mark.parametrize("section", adr.SECTIONS)
def test_missing_section_names_record_and_section(
    repo: Path, capsys: pytest.CaptureFixture[str], section: str
) -> None:
    write(repo, "0000-foo.md", record("0000", drop_section=section))
    assert run(repo, "check") == 1
    assert f"docs/adrs/0000-foo.md: missing section `## {section}`" in capsys.readouterr().err


def test_missing_summary_section(repo: Path) -> None:
    text = record("0000").replace("## Summary\n", "")
    write(repo, "0000-foo.md", text)
    assert "docs/adrs/0000-foo.md: missing section `## Summary`" in adr.check(repo)


def test_sections_out_of_order_fail(repo: Path) -> None:
    text = record("0000").replace("## Decision", "## TMP").replace("## Context", "## Decision")
    write(repo, "0000-foo.md", text.replace("## TMP", "## Context"))
    assert any("sections must be in this order" in p for p in adr.check(repo))


# --- Status values ----------------------------------------------------------------------------


def test_proposed_record_fails_with_message(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write(repo, "0000-foo.md", record("0000", status="Proposed"))
    assert run(repo, "check") == 1
    err = capsys.readouterr().err
    assert "docs/adrs/0000-foo.md: " in err
    assert "must be Accepted or Rejected before merge" in err


def test_unknown_status_fails(repo: Path) -> None:
    write(repo, "0000-foo.md", record("0000", status="Draft"))
    assert any("unknown status 'Draft'" in p for p in adr.check(repo))


@pytest.mark.parametrize("status", ["Accepted", "Rejected", "Deprecated"])
def test_final_statuses_pass(repo: Path, status: str) -> None:
    write(repo, "0000-foo.md", record("0000", status=status))
    assert adr.check(repo) == []


# --- Links between records --------------------------------------------------------------------


def test_two_sided_supersede_passes(repo: Path) -> None:
    write(repo, "0002-old.md", record("0002", "Old", status="Superseded by [0005](0005-new.md)"))
    write(repo, "0005-new.md", record("0005", "New", supersedes="[0002](0002-old.md)"))
    assert adr.check(repo) == []


def test_one_sided_supersede_names_both(repo: Path) -> None:
    write(repo, "0002-old.md", record("0002", "Old"))
    write(repo, "0005-new.md", record("0005", "New", supersedes="[0002](0002-old.md)"))
    problems = adr.check(repo)
    assert len(problems) == 1
    assert "docs/adrs/0005-new.md" in problems[0]
    assert "docs/adrs/0002-old.md" in problems[0]


def test_superseded_by_without_supersedes_names_both(repo: Path) -> None:
    write(repo, "0002-old.md", record("0002", "Old", status="Superseded by [0005](0005-new.md)"))
    write(repo, "0005-new.md", record("0005", "New"))
    problems = adr.check(repo)
    assert len(problems) == 1
    assert "docs/adrs/0002-old.md" in problems[0]
    assert "docs/adrs/0005-new.md" in problems[0]


def test_broken_overrides_link_fails(repo: Path) -> None:
    write(repo, "0003-foo.md", record("0003", overrides="[0001](0001-gone.md)"))
    assert adr.check(repo) == [
        "docs/adrs/0003-foo.md: Overrides links to 0001-gone.md, which does not exist"
    ]


def test_broken_supersedes_link_fails(repo: Path) -> None:
    write(repo, "0003-foo.md", record("0003", supersedes="[0001](0001-gone.md)"))
    assert any("Supersedes links to 0001-gone.md" in p for p in adr.check(repo))


def test_broken_superseded_by_link_fails(repo: Path) -> None:
    write(repo, "0003-foo.md", record("0003", status="Superseded by [0009](0009-gone.md)"))
    assert any("Status links to 0009-gone.md" in p for p in adr.check(repo))


def test_existing_overrides_link_passes(repo: Path) -> None:
    write(repo, "0001-wide.md", record("0001", "Wide"))
    write(repo, "0003-narrow.md", record("0003", "Narrow", overrides="[0001](0001-wide.md)"))
    assert adr.check(repo) == []


def test_malformed_overrides_fails(repo: Path) -> None:
    write(repo, "0003-foo.md", record("0003", overrides="ADR 1"))
    assert any("Overrides must be `none` or links" in p for p in adr.check(repo))


# --- Authors ----------------------------------------------------------------------------------


@pytest.mark.parametrize("authors", ["", "dafrick", "@", "@da frick", "@-bad"])
def test_bad_authors_fail(repo: Path, authors: str) -> None:
    write(repo, "0000-foo.md", record("0000", authors=authors))
    assert any("Authors must be one or more GitHub handles" in p for p in adr.check(repo))


def test_several_authors_pass(repo: Path) -> None:
    write(repo, "0000-foo.md", record("0000", authors="@dafrick, @some-one"))
    assert adr.check(repo) == []


# --- Scope ------------------------------------------------------------------------------------


def test_glob_that_matches_nothing_is_named(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write(repo, "0000-foo.md", record("0000", scope="`src/**`, `old-dir/**`"))
    assert run(repo, "check") == 1
    err = capsys.readouterr().err
    assert err == "docs/adrs/0000-foo.md: scope glob `old-dir/**` matches no tracked file\n"


def test_untracked_file_does_not_count(repo: Path) -> None:
    (repo / "old-dir").mkdir()
    (repo / "old-dir" / "x.py").write_text("")
    write(repo, "0000-foo.md", record("0000", scope="`old-dir/**`"))
    assert any("`old-dir/**` matches no tracked file" in p for p in adr.check(repo))


def test_malformed_scope_fails(repo: Path) -> None:
    write(repo, "0000-foo.md", record("0000", scope="src/**"))
    assert any("Scope must be backticked path globs" in p for p in adr.check(repo))


@pytest.mark.parametrize(
    ("glob", "path", "matches"),
    [
        ("**", "a/b/c.py", True),
        ("src/**", "src/agent_works/cli.py", True),
        ("src/**", "src", False),
        ("src/**", "srcx/a.py", False),
        ("**/cli.py", "cli.py", True),
        ("**/cli.py", "src/agent_works/cli.py", True),
        ("src/**/cli.py", "src/cli.py", True),
        ("src/**/cli.py", "src/a/b/cli.py", True),
        ("src/*.py", "src/a.py", True),
        ("src/*.py", "src/a/b.py", False),
        ("src/?.py", "src/a.py", True),
        ("a.b", "axb", False),
    ],
)
def test_glob_matching(glob: str, path: str, matches: bool) -> None:
    assert adr.glob_matches(glob, path) is matches


# --- Create a record --------------------------------------------------------------------------


def test_new_record(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    for n in ("0000", "0001", "0002"):
        write(repo, f"{n}-foo.md", record(n))
    assert run(repo, "new", "Use SQLite") == 0
    assert capsys.readouterr().out == "docs/adrs/0003-use-sqlite.md\n"
    text = (repo / "docs" / "adrs" / "0003-use-sqlite.md").read_text()
    lines = text.splitlines()
    assert lines[0] == "# 0003. Use SQLite"
    assert "- Status: Proposed" in lines
    assert f"- Date: {datetime.date.today().isoformat()}" in lines
    template = TEMPLATE.read_text().splitlines()
    assert lines[4:] == template[4:]
    problems = adr.check(repo)
    expected = "status is Proposed; it must be Accepted or Rejected before merge"
    assert f"docs/adrs/0003-use-sqlite.md: {expected}" in problems


def test_new_first_record_is_0000(repo: Path) -> None:
    path = adr.new(repo, "  Record decisions!  ", datetime.date(2026, 1, 2))
    assert path == "docs/adrs/0000-record-decisions.md"
    assert "- Date: 2026-01-02" in (repo / path).read_text()


def test_new_uses_next_free_number_after_gaps(repo: Path) -> None:
    write(repo, "0000-foo.md", record("0000"))
    write(repo, "0007-bar.md", record("0007"))
    assert adr.new(repo, "Next") == "docs/adrs/0008-next.md"


def test_new_title_with_regex_characters(repo: Path) -> None:
    path = adr.new(repo, r"Use \1 and C++")
    assert path == "docs/adrs/0000-use-1-and-c.md"
    assert (repo / path).read_text().startswith("# 0000. Use \\1 and C++\n")


def test_new_needs_a_title(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(repo, "new", "!!!") == 2
    assert "needs a title" in capsys.readouterr().err


# --- List records -----------------------------------------------------------------------------


@pytest.fixture
def listed(repo: Path) -> Path:
    (repo / "docs" / "x.md").write_text("")
    git(repo, "add", ".")
    write(repo, "0000-all.md", record("0000", "All", summary="Everything applies."))
    write(repo, "0001-src.md", record("0001", "Src", scope="`src/**`", summary="Source only."))
    write(repo, "0002-docs.md", record("0002", "Docs", scope="`docs/**`", status="Rejected"))
    return repo


def test_list_all(listed: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(listed, "list") == 0
    assert capsys.readouterr().out == (
        "0000  Accepted  All\n0001  Accepted  Src\n0002  Rejected  Docs\n"
    )


def test_list_for_a_path(
    listed: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(listed)
    assert run(listed, "list", "src/agent_works/cli.py") == 0
    assert capsys.readouterr().out == "0000  Accepted  All\n0001  Accepted  Src\n"


def test_list_for_a_folder_and_from_a_subfolder(
    listed: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(listed / "src")
    assert run(listed, "list", "agent_works") == 0
    assert capsys.readouterr().out == "0000  Accepted  All\n0001  Accepted  Src\n"


def test_list_outside_repo_fails(
    listed: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(listed)
    assert run(listed, "list", "../elsewhere") == 2
    assert "outside the repo" in capsys.readouterr().err


def test_list_verbose_shows_summaries(listed: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(listed, "list", "--verbose") == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == "0000  Accepted  All"
    assert out[1].strip() == "Everything applies."
    assert out[2] == "0001  Accepted  Src"
    assert out[3].strip() == "Source only."
    assert len(out) == 6


def test_list_shows_superseded_status_plainly(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(repo, "0002-old.md", record("0002", "Old", status="Superseded by [0005](0005-new.md)"))
    write(repo, "0005-new.md", record("0005", "New", supersedes="[0002](0002-old.md)"))
    assert run(repo, "list") == 0
    assert capsys.readouterr().out.splitlines()[0] == "0002  Superseded by 0005  Old"


# --- The command line -------------------------------------------------------------------------


def cli(root: Path, *argv: str) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k != "ADR_ROOT"}
    return subprocess.run(
        [sys.executable, str(SCRIPT), *argv], cwd=root, env=env, capture_output=True, text=True
    )


def test_cli_finds_root_with_git(repo: Path) -> None:
    write(repo, "0000-foo.md", record("0000", status="Proposed"))
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "check"],
        cwd=repo / "src",
        env={k: v for k, v in os.environ.items() if k != "ADR_ROOT"},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert result.stderr.startswith("docs/adrs/0000-foo.md: status is Proposed")


def test_cli_root_from_env(repo: Path, tmp_path_factory: pytest.TempPathFactory) -> None:
    elsewhere = tmp_path_factory.mktemp("elsewhere")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "check"],
        cwd=elsewhere,
        env={**os.environ, "ADR_ROOT": str(repo)},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_cli_check_passes_on_real_repo() -> None:
    result = cli(REPO, "check")
    assert result.returncode == 0, result.stderr
    listing = cli(REPO, "list", "--verbose").stdout
    for n in ("0000", "0001", "0002"):
        assert re.search(rf"^{n}  Accepted  ", listing, re.M)


def test_cli_without_command_fails(repo: Path) -> None:
    assert cli(repo).returncode == 2
