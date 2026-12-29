# The single entry point for every repo task (design 3 of add-repo-foundation). Run `just` or `just help` to
# list the recipes. Recipes run from the repo root and assume the devShell: `nix develop -c just <recipe>`.

# List every recipe with its group and description (the default)
[group('help')]
help:
    @{{quote(just_executable())}} --justfile {{quote(justfile())}} --list --unsorted

# Install the locked Python and npm dependencies and the git hooks; safe to run again
[group('dev')]
setup:
    uv sync --locked
    npm ci --no-audit --no-fund
    lefthook install

# Format the Python code in place (ruff format)
[group('dev')]
fmt:
    ruff format

# Check that the Python code is formatted (ruff format --check); `just fmt` fixes it
[group('check')]
fmt-check:
    ruff format --check

# Lint the Python code (ruff check)
[group('check')]
lint:
    ruff check

# Type-check the Python code (basedpyright, against the uv virtualenv)
[group('check')]
type-check:
    basedpyright

# Run the tests in tests/ and scripts/tests/ (pytest)
[group('check')]
test:
    uv run --locked pytest

# Validate every OpenSpec spec and change in strict mode
[group('check')]
spec-check:
    node_modules/.bin/openspec validate --all --strict

# Start a new ADR from docs/adrs/template.md with the next number
[group('adr')]
adr-new title:
    python3 scripts/adr.py new {{quote(title)}}

# List ADRs; give a path to list only those that cover it; --verbose for their summaries
[group('adr')]
[positional-arguments]
adr-list *args:
    python3 scripts/adr.py list "$@"

# Check every ADR against ADR 0000
[group('adr')]
[group('check')]
adr-check:
    python3 scripts/adr.py check

# Scan the whole git history for secrets (gitleaks); a secret that was committed must be revoked
[group('check')]
secrets-check:
    gitleaks git --no-banner --redact .

# Scan the staged changes for secrets (gitleaks; the pre-commit hook)
[group('check')]
secrets-check-staged:
    gitleaks git --pre-commit --staged --no-banner --redact .

# Lint the GitHub workflows (actionlint)
[group('check')]
actions-check:
    actionlint

# The steps `just check` runs, in this order.
check_steps := "fmt-check lint type-check test spec-check adr-check secrets-check actions-check"

# Run every check in order; stop at the first failure and name it
[group('check')]
check:
    #!/usr/bin/env bash
    set -uo pipefail
    for step in {{check_steps}}; do
        echo "==> $step"
        if ! {{quote(just_executable())}} --justfile {{quote(justfile())}} "$step"; then
            echo "check failed: $step" >&2
            exit 1
        fi
    done
    echo "check: all passed"
