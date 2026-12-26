# Lightup Metrics Trigger

A small wrapper that runs a Lightup data quality check **right after your data job finishes**, as the next step in the same pipeline.

> **Unofficial project.** Not affiliated with or endorsed by Lightup, Databricks or Snowflake. It uses the Lightup API through the [`lightctl`](https://pypi.org/project/lightctl/) client.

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

## Quick start

Requires Python 3.10+.

```bash
pip install git+https://github.com/hprasad98/lightup_metrics_trigger.git
export LIGHTUP_REFRESH_TOKEN=<your_token>
python -m lightup_metrics_trigger \
  --workspace my_workspace \
  --metric my_metric \
  --lightup-url-base https://<your-instance>.lightup.ai
```

## Documentation

| Guide | What it covers |
|---|---|
| [How it works](docs/how-it-works.md) | the step-by-step flow, exit codes and credential handling |
| [Command line](docs/cli.md) | all options, environment variables and examples |
| [Databricks](docs/databricks.md) | run it as a Python wheel task after your data job |
| [Snowflake](docs/snowflake.md) | run it from a task graph (untested) |
| [Development](docs/development.md) | uv, pre-commit, tests and releases |

## Contributing and security

- [CONTRIBUTING.md](CONTRIBUTING.md): setup, checks and how to open a pull request.
- [SECURITY.md](SECURITY.md): report vulnerabilities privately, not in a public issue.

## License

MIT. See [LICENSE](LICENSE).
