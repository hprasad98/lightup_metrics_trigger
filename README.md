# Lightup Metrics Trigger

Trigger and monitor Lightup metrics programmatically.

> **Unofficial project.** Not affiliated with or endorsed by Lightup or Databricks. It uses the Lightup API through the `lightctl` client.

## Installation

Requires Python 3.10+ and `lightctl` 1.2.1 or later.

```bash
pip install .          # regular install
pip install -e .       # editable install for development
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

1. Build the wheel files:
```bash
uv build
```

2. Upload both wheels to Databricks:
   - `dist/lightup_metrics_trigger-0.1.0-py3-none-any.whl`
   - `lightctl-1.2.1-py3-none-any.whl`

3. Configure job task:
   - **Type**: Python wheel
   - **Package**: Upload both .whl files
   - **Entry Point**: `lightup_metrics_trigger`
   - **Parameters**:
     ```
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
     ```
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

## Testing

```bash
pip install pytest
pytest
```

## License

MIT. See [LICENSE](LICENSE).
