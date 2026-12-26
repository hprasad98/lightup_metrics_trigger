# Contributing Guide

Thanks for helping. This is a small project, so changes are easiest to review when they are small and focused.

## Development setup

Requirements: [uv](https://docs.astral.sh/uv/), which installs Python 3.10+ if needed. pre-commit downloads the hook tools itself.

```bash
git clone https://github.com/hprasad98/lightup_metrics_trigger
cd lightup_metrics_trigger
uv sync                     # local environment from uv.lock
uv tool install pre-commit
pre-commit install          # installs pre-commit, commit-msg and pre-push hooks
```

No Lightup account is needed: the tests stub `lightctl` and never call the real API.

## Checks

| Command | What it does |
|---|---|
| `pre-commit run --all-files` | runs every hook on all files |
| `uv run --no-project --with pytest pytest` | runs the tests |
| `uvx ruff check --fix .` and `uvx ruff format .` | lint and format |
| `uv build` | builds the wheel into `dist/` |

The hooks run automatically: on commit (file hygiene, gitleaks, ruff, markdownlint), on the commit message (Conventional Commits) and on push (tests).

## Dependency updates

Dependabot opens one grouped pull request a week for Python dependencies (`uv.lock`) and one for pre-commit hooks. Run the checks on the branch before merging.

## Security

Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md), not in a public issue.

## Code standards

- Python 3.10+, type hints on all functions, small functions.
- Keep **one entry point, `main(argv=None)`**, with the same arguments everywhere. Do not add other entry point names or console scripts.
- Failures raise `TriggerError` or `ValueError`; `main()` turns them into exit code 1. Do not log and swallow errors.
- Never log the refresh token or full API responses.
- Add or update tests for every change. Tests stay hermetic: stub `lightctl`, no network, no real credentials.
- Never commit tokens, credential files, real hostnames, workspace or metric names, or IDs. Use placeholders such as `https://<your-instance>.lightup.ai`, `my_workspace` and `my_metric`.
- Update docs in the same change. [AGENTS.md](AGENTS.md#keep-docs-up-to-date) lists which file to update for each kind of change.

## Commit messages

Use [Conventional Commits](https://www.conventionalcommits.org): `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`. Mark breaking changes with `!` (for example `feat!:`). The commit-msg hook checks this.

## Pull request process

1. Fork the repository and create a branch from `main`.
2. Make the change with tests and docs.
3. Run `pre-commit run --all-files` and the tests.
4. Open a pull request that says what changed and why.
