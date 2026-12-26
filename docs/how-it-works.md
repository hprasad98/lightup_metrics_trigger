# How it works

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

## One entry point everywhere

There is one entry point, `main`, with the same arguments wherever it runs:

| Where | How to call it |
|---|---|
| Databricks | Python wheel task with Entry Point `main` and the arguments as parameters |
| Command line, cron, shell steps in Airflow and others | `python -m lightup_metrics_trigger --workspace ... --metric ...` |
| Snowflake procedure, Airflow `PythonOperator`, any Python code | `from lightup_metrics_trigger import main`, then `main(["--workspace", "...", "--metric", "..."])` |

All options are listed in [Command line](cli.md).

## Exit codes

| Code | When |
|---|---|
| `0` | the metric run completed (or `--dry-run`) |
| `1` | the workspace or metric was not found, the trigger failed, status checks failed, or `--timeout` passed |
| `2` | invalid options, or the token or URL is missing |

A non-zero exit code fails the orchestrator task, so downstream tasks do not run.

The trigger does not judge the data itself. Incidents found by the metric are reported in Lightup as usual.

## Credentials

- The refresh token and URL come from `LIGHTUP_REFRESH_TOKEN` and `LIGHTUP_URL_BASE`, or from the matching command-line options.
- They are passed to `lightctl` through a temporary credential file, readable only by the current user, that is deleted when the run ends, including when it fails. Every `lightctl` version reads this file.
- The token is never logged.
