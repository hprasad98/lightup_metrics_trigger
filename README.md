# Lightup Metrics Trigger

A small wrapper that runs a Lightup data quality check **right after your data job finishes**, as the next step in the same pipeline.

## Why this exists

Lightup metrics usually run on a schedule. When a data job finishes at a different time each day, a scheduled check can run too early, against data that is not loaded yet, or too late, after bad data has already reached downstream users.

This package lets the pipeline trigger the check itself, as the next step after the data job:

```mermaid
flowchart LR
    subgraph ORCH["Your orchestrator: Databricks Workflows, Snowflake task graph, Airflow, cron"]
        direction LR
        A["Data job<br/>load / transform"] --> B["lightup_metrics_trigger<br/>trigger metric, wait for run"]
        B -->|"run completed"| C["Downstream tasks<br/>reports, ML, exports"]
        B -->|"error or timeout<br/>exit code 1"| F["Pipeline fails<br/>downstream tasks skipped"]
    end
    B <-->|"Lightup API"| L[("Lightup")]
    L --> I["Incidents and results<br/>in Lightup as usual"]
```

- **Runs in sequence:** add it as a task that depends on your data job, so the metric runs on fresh data every time.
- **Waits for the run:** it polls until the Lightup metric run completes, so downstream tasks start only after the check has run.
- **Fails the pipeline on errors:** it exits with code 1 if the workspace or metric is not found, the trigger fails, or the optional timeout passes, so the job shows as failed instead of silently green. It does not judge the data itself: incidents found by the metric are reported in Lightup as usual.
- **Works anywhere Python runs:** built for Databricks Workflows (Python wheel task); also usable from a Snowflake task graph (Python stored procedure), the command line, or any orchestrator that can run Python.

### How it works

```mermaid
sequenceDiagram
    autonumber
    participant P as Orchestrator
    participant T as lightup_metrics_trigger
    participant L as Lightup API
    P->>T: start task after data job succeeds
    T->>L: find workspace and metric by name
    L-->>T: workspace and metric IDs
    T->>L: trigger the metric
    loop every poll interval, until done or timeout
        T->>L: get metric run status
        L-->>T: pending, running or completed
    end
    alt run completed
        T-->>P: exit 0, downstream tasks start
    else not found, trigger failed or timeout
        T-->>P: exit 1, pipeline fails
    end
```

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

### In Snowflake (untested)

> This setup has not been tested yet. It is based on the Snowflake docs; please open an issue if you try it.

A Snowflake task runs SQL, so Python runs in a task through a stored procedure. Run the trigger as a Python stored procedure, called by a task that runs `AFTER` your load task:

1. **Allow calls to Lightup** with a network rule and an [external access integration](https://docs.snowflake.com/en/developer-guide/external-network-access/external-network-access-overview), and store the refresh token in a Snowflake secret.
2. **Get the package and `lightctl`** from PyPI with [Artifact Repository](https://docs.snowflake.com/en/developer-guide/udf/python/udf-python-packages), or upload the wheels to a stage and use `IMPORTS`.
3. **Call `trigger_metric()`** from the procedure handler, reading the token from the secret.
4. **Chain it** in a [task graph](https://docs.snowflake.com/en/user-guide/tasks-graphs) with `CREATE TASK ... AFTER <your_load_task>`.

Sketch (adjust names; not tested):

```sql
CREATE NETWORK RULE lightup_egress
  MODE = EGRESS TYPE = HOST_PORT VALUE_LIST = ('<your-instance>.lightup.ai');

CREATE SECRET lightup_refresh_token
  TYPE = GENERIC_STRING SECRET_STRING = '<token>';

CREATE EXTERNAL ACCESS INTEGRATION lightup_access
  ALLOWED_NETWORK_RULES = (lightup_egress)
  ALLOWED_AUTHENTICATION_SECRETS = (lightup_refresh_token)
  ENABLED = TRUE;

CREATE PROCEDURE trigger_lightup(workspace STRING, metric STRING)
  RETURNS STRING
  LANGUAGE PYTHON
  RUNTIME_VERSION = '3.11'
  ARTIFACT_REPOSITORY = snowflake.snowpark.pypi_shared_repository
  PACKAGES = ('snowflake-snowpark-python', 'lightup-metrics-trigger==0.1.0')
  EXTERNAL_ACCESS_INTEGRATIONS = (lightup_access)
  SECRETS = ('token' = lightup_refresh_token)
  HANDLER = 'run'
AS $$
import _snowflake
from lightup_metrics_trigger import trigger_metric

def run(session, workspace, metric):
    trigger_metric(
        workspace_name=workspace,
        metric_name=metric,
        lightup_refresh_token=_snowflake.get_generic_secret_string("token"),
        lightup_url_base="https://<your-instance>.lightup.ai",
        timeout=1800,
    )
    return "ok"
$$;

CREATE TASK check_after_load
  WAREHOUSE = <your_warehouse>
  AFTER <your_load_task>
AS CALL trigger_lightup('my_workspace', 'my_metric');
```

Prefer Python over SQL for the task graph? The [Snowflake Python API](https://docs.snowflake.com/en/developer-guide/snowflake-python-api/snowflake-python-managing-tasks) can deploy the same graph: a `DAGTask` with a `StoredProcedureCall` of the permanent `trigger_lightup` procedure, placed after your load task with `load_task >> trigger_task`. Create the procedure itself with SQL as above, because it needs the external access integration and secret.

Things to check when you try it:

- The package passes credentials to `lightctl` through a temporary file, so the procedure needs a writable temp directory.
- `lightup-metrics-trigger` is not on PyPI yet; until it is, upload the wheel to a stage and use `IMPORTS` instead of listing it in `PACKAGES`.
- A failure raises an error, which fails the task, so later tasks in the graph do not run.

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
