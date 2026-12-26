# Lightup Metrics Trigger

A small wrapper that runs a Lightup data quality check **right after your data job finishes**, as the next step in the same pipeline.

## Why this exists

Lightup metrics usually run on a schedule. When a data job finishes at a different time each day, a scheduled check can run too early, against data that is not loaded yet, or too late, after bad data has already reached downstream users.

This package lets the pipeline trigger the check itself:

```text
data job (load / transform)  ──▶  lightup_metrics_trigger  ──▶  downstream tasks
                                   triggers the metric,
                                   waits for its run to finish
```

- **Runs in sequence:** add it as a task that depends on your data job, so the metric runs on fresh data every time.
- **Waits for the run:** it polls until the Lightup metric run completes, so downstream tasks start only after the check has run.
- **Fails the pipeline on errors:** it exits with code 1 if the workspace or metric is not found, the trigger fails, or the optional timeout passes, so the job shows as failed instead of silently green. It does not judge the data itself: incidents found by the metric are reported in Lightup as usual.
- **Works anywhere Python runs:** built for Databricks Workflows (Python wheel task), and also usable from the command line or any orchestrator that can run a Python command.

> **Unofficial project.** Not affiliated with or endorsed by Lightup or Databricks. It uses the Lightup API through the `lightctl` client.

## Installation

Requires Python 3.10+. Dependencies, including [`lightctl`](https://pypi.org/project/lightctl/), install from PyPI.

```bash
uv sync                # set up a local environment from uv.lock
# or
pip install .
```

## Usage

### Command Line

```bash
python -m lightup_metrics_trigger \
  --workspace my_workspace \
  --metric my_metric \
  --lightup-url-base https://<your-instance>.lightup.ai
```

The refresh token is read from the `LIGHTUP_REFRESH_TOKEN` environment variable. Avoid passing it on the command line, where it can end up in shell history and process lists.

### In Databricks Job Task

![Databricks Integration](images/databricks_job_task.png)

1. Build the wheel:

   ```bash
   uv build
   ```

2. Upload `dist/lightup_metrics_trigger-0.1.0-py3-none-any.whl` to Databricks. Its `lightctl` dependency installs from PyPI; if your cluster has no internet access, also add `lightctl` as a library from a mirror you trust.

3. Configure job task:
   - **Type**: Python wheel
   - **Package**: the uploaded .whl file
   - **Entry Point**: `lightup_metrics_trigger`
   - **Parameters**:

     ```text
     --workspace my_workspace
     --metric my_metric
     ```

4. **Supply credentials with Databricks Secrets (recommended)**

   ```bash
   databricks secrets create-scope lightup
   databricks secrets put-secret lightup refresh-token
   databricks secrets put-secret lightup url-base
   ```

   - In Job Cluster Configuration → Advanced options → Environment variables:

     ```text
     LIGHTUP_REFRESH_TOKEN={{secrets/lightup/refresh-token}}
     LIGHTUP_URL_BASE={{secrets/lightup/url-base}}
     ```

5. **Not recommended:** passing `--lightup-refresh-token <token>` as a job parameter stores the token in plain text in the job configuration.

## Parameters

- `--workspace`, `-w` (required): Name of the workspace
- `--metric`, `-m` (required): Name of the metric to trigger
- `--lightup-url-base` (required unless `LIGHTUP_URL_BASE` is set): Lightup API URL
- `--lightup-refresh-token` (required unless `LIGHTUP_REFRESH_TOKEN` is set): Lightup API token. Prefer the env var.
- `--poll-interval`, `-p` (optional): Seconds between status checks (default: 10)
- `--timeout` (optional): Give up after this many seconds (default: wait indefinitely)
- `--credential-path`, `-c` (optional): Currently unused, kept for compatibility
- `--dry-run` (optional): Print configuration without executing

The command exits with code 1 if the workspace or metric is not found, the trigger fails, or the timeout passes, so a Databricks job shows as failed.

## Examples

### Dry Run

```bash
python -m lightup_metrics_trigger \
  --workspace my_workspace \
  --metric my_metric \
  --lightup-url-base https://<your-instance>.lightup.ai \
  --dry-run
```

### With Environment Variables

```bash
export LIGHTUP_REFRESH_TOKEN=<your_token>
export LIGHTUP_URL_BASE=https://<your-instance>.lightup.ai
python -m lightup_metrics_trigger --workspace my_workspace --metric my_metric
```

### PowerShell

```powershell
$env:LIGHTUP_REFRESH_TOKEN="<your_token>"
$env:LIGHTUP_URL_BASE="https://<your-instance>.lightup.ai"
python -m lightup_metrics_trigger --workspace my_workspace --metric my_metric
```

## Development

This project uses [uv](https://docs.astral.sh/uv/) and [pre-commit](https://pre-commit.com).

```bash
uv tool install pre-commit
pre-commit install                            # hooks run on commit, commit message and push
uv run --no-project --with pytest pytest      # run the tests (lightctl is stubbed)
pre-commit run --all-files                    # run every hook
uv build                                      # build the wheel into dist/
```

Hooks: file hygiene, gitleaks (secrets), ruff (lint and format), markdownlint, Conventional Commits for commit messages, and pytest before push.

## License

MIT. See [LICENSE](LICENSE).
