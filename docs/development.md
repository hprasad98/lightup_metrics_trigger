# Development

This project uses [uv](https://docs.astral.sh/uv/) and [pre-commit](https://pre-commit.com).

```bash
uv tool install pre-commit
pre-commit install                            # hooks run on commit, commit message and push
uv run --no-project --with pytest pytest      # run the tests (lightctl is stubbed)
pre-commit run --all-files                    # run every hook
uv build                                      # build the wheel into dist/
```

Hooks: file hygiene, gitleaks (secrets), ruff (lint and format), markdownlint, Conventional Commits for commit messages, and pytest before push.

## Releasing

1. Bump `version` in `pyproject.toml`, then run `uv lock`.
2. Update version numbers in the docs (`docs/databricks.md`, `docs/snowflake.md`).
3. Commit as `chore: release vX.Y.Z`, tag `vX.Y.Z` and push the tag.
4. `uv build`, then create a GitHub release for the tag with the wheel attached.
