# AGENTS.md

Instructions for AI coding agents (Claude Code, Codex, Copilot and others) working in this repository.
Humans should start with [README.md](README.md), [docs/](docs/README.md) and [CONTRIBUTING.md](CONTRIBUTING.md); this file adds what agents need.

## Project

`lightup_metrics_trigger` is an unofficial Python wrapper that triggers a Lightup metric right after a data job finishes, as the next task in the same pipeline, and waits for the metric run to complete.
Its purpose is sequencing: the check runs on fresh data, and a failure fails the pipeline. Keep that contract when changing behaviour.
It is built as a wheel and run as a Databricks Python wheel task, from the command line, or (untested) as a Snowflake Python stored procedure in a task graph.
There is **one entry point, `main(argv=None)`, with the same arguments everywhere**: Databricks (Entry Point `main`), `python -m lightup_metrics_trigger`, and Python callers such as Snowflake (`main([...])`). Do not add other entry point names or console scripts. `trigger_metric()` stays a public function; keep both signatures backward compatible.
It talks to Lightup through the `lightctl` client from PyPI (1.2.0 or later).

## Layout

| Path | What lives there |
|---|---|
| `src/lightup_metrics_trigger/trigger.py` | all logic: `trigger_metric()`, `TriggerError` and the `main()` CLI entry point |
| `src/lightup_metrics_trigger/__main__.py` | thin launcher for `python -m lightup_metrics_trigger`; keep logic out of it |
| `src/lightup_metrics_trigger/__init__.py` | public exports |
| `tests/test_trigger.py` | tests; they stub `lightctl` and never call the real API |
| `docs/` | user guides: how it works, CLI, Databricks, Snowflake, development; `docs/README.md` is the index |
| `docs/images/` | screenshots used by the guides (redacted) |
| `pyproject.toml` | package metadata, dependencies, ruff and pytest config |
| `.pre-commit-config.yaml` | local hooks |
| `SECURITY.md`, `CONTRIBUTING.md` | vulnerability reporting, and setup and rules for human contributors |
| `.github/dependabot.yml` | weekly grouped update pull requests for `uv` and `pre-commit` |

## Commands

Use [uv](https://docs.astral.sh/uv/) for everything.

| Task | Command |
|---|---|
| Test | `uv run --no-project --with pytest pytest` |
| Lint and format | `uvx ruff check --fix .` and `uvx ruff format .` |
| All hooks | `pre-commit run --all-files` |
| Build the wheel | `uv build` |
| Dry run | `uv run python -m lightup_metrics_trigger -w <workspace> -m <metric> --dry-run` |

Run the tests and the hooks before saying a change is done. Report failures with their output.

## Code rules

- Python 3.10+, type hints on all functions, small functions.
- Failures raise `TriggerError` (or `ValueError` for bad input); `main()` turns them into exit code 1 so a Databricks job fails visibly. Do not log and swallow errors.
- Never log the refresh token, not even part of it. Do not log full API responses.
- Credentials reach `lightctl` through a private temp credential file that `_configure_lightctl()` writes and `trigger_metric()` deletes in a `finally`. Every lightctl version reads that file; keep it that way rather than relying on version-specific settings.
- Call `_configure_lightctl()` before importing `lightctl.lightup_client`; lightctl reads its config at import time.
- Tests must stay hermetic: stub `lightctl`, no network, no real credentials.

## Security

- Never commit tokens, credential files (`lightup-api-credential.json`, `.env`), real Lightup hostnames, workspace or metric names, Databricks workspace URLs or IDs, or employer and customer names.
- Use placeholders: `https://<your-instance>.lightup.ai`, `my_workspace`, `my_metric`, `test-token-not-real`.
- Screenshots must have all identifying values covered with solid boxes, and no metadata.
- gitleaks runs on every commit. If it flags something, remove the secret; do not add an allowlist entry without asking.

## Commits and pull requests

- Conventional Commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `ci:`, `chore:`. The commit-msg hook enforces this.
- Never use `--no-verify`, force-push or rewrite history unless the owner asks.
- Do not commit, push or open pull requests unless the owner asks.

## Keep docs up to date

Keep the README short: what, why, quick start and links. Details go in `docs/`.
Update docs in the same change as the code:

| When you change | Also update |
|---|---|
| CLI options or exit codes | `docs/cli.md`, `docs/how-it-works.md` |
| Behaviour users notice | the relevant guide in `docs/`; README only if the summary changes |
| A new guide | `docs/README.md` index and the README "Documentation" table |
| Files or folders at the top level | this file's Layout table |
| Tooling, hooks or the release steps | `docs/development.md`, `CONTRIBUTING.md`, the Commands table above |
| Dependencies | `pyproject.toml`, `uv.lock` (`uv lock`), README "Quick start" |

All repository docs are public: no personal details, employer or customer names, hostnames, IDs or credentials.

## Gotchas

- Windows: `.gitattributes` keeps LF line endings.
- `lightctl` on PyPI is 1.2.0. It reads credentials only from a file; newer builds also read `LIGHTUP_REFRESH_TOKEN` and `LIGHTUP_URL_BASE` settings, which `_configure_lightctl()` also sets.
- `uv.lock` is committed; run `uv lock` after changing dependencies.
- The tests do not need `lightctl` installed; do not add it as a test dependency.
