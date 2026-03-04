# Lightup Metrics Trigger

Trigger and monitor Lightup metrics programmatically.

## Installation

```bash
pip install -e .
```

## Usage

### Command Line

```bash
python -m lightup_metrics_trigger \
  --workspace prod_db \
  --metric workflow_test \
  --lightup-url-base https://app.lightup.ai \
  --lightup-refresh-token <your_token>
```

### In Databricks Job Task

![Databricks Integration](images/databricks_job_task.png)

1. Build the wheel files:
```bash
uv build
```

2. Upload both wheels to Databricks:
   - `dist/lightup_metrics_trigger-0.1.0-py3-none-any.whl`
   - `lightctl-1.2.0-py3-none-any.whl`

3. Configure job task:
   - **Type**: Python wheel
   - **Package**: Upload both .whl files
   - **Entry Point**: `lightup_metrics_trigger`
   - **Parameters**: 
     ```
     --workspace prod_db 
     --metric workflow_test 
     --lightup-url-base https://app.lightup.ai 
     --lightup-refresh-token <token>
     ```

4. **Alternative: Use Environment Variables**
   - In Job Cluster Configuration → Advanced options → Environment variables:
     ```
     LIGHTUP_REFRESH_TOKEN=<your_token>
     LIGHTUP_URL_BASE=https://app.lightup.ai
     ```
   - Then parameters can be simplified:
     ```
     --workspace prod_db --metric workflow_test
     ```

5. **Recommended: Use Databricks Secrets**
   ```bash
   databricks secrets create-scope --scope lightup
   databricks secrets put --scope lightup --key refresh-token
   databricks secrets put --scope lightup --key url-base
   ```
   - In environment variables:
     ```
     LIGHTUP_REFRESH_TOKEN={{secrets/lightup/refresh-token}}
     LIGHTUP_URL_BASE={{secrets/lightup/url-base}}
     ```

## Parameters

- `--workspace`, `-w` (required): Name of the workspace
- `--metric`, `-m` (required): Name of the metric to trigger
- `--lightup-url-base` (optional): Lightup API URL (default: from env `LIGHTUP_URL_BASE`)
- `--lightup-refresh-token` (optional): Lightup API token (default: from env `LIGHTUP_REFRESH_TOKEN`)
- `--credential-path`, `-c` (optional): Path to credentials file (default: "lightup-api-credential.json")
- `--poll-interval`, `-p` (optional): Seconds between status checks (default: 10)
- `--dry-run` (optional): Print configuration without executing

## Examples

### Dry Run
```bash
python -m lightup_metrics_trigger \
  --workspace prod_db \
  --metric workflow_test \
  --lightup-url-base https://app.lightup.ai \
  --lightup-refresh-token <token> \
  --dry-run
```

### With Environment Variables
```bash
export LIGHTUP_REFRESH_TOKEN=<your_token>
export LIGHTUP_URL_BASE=https://app.lightup.ai
python -m lightup_metrics_trigger --workspace prod_db --metric workflow_test
```

### PowerShell
```powershell
$env:LIGHTUP_REFRESH_TOKEN="<your_token>"
$env:LIGHTUP_URL_BASE="https://app.lightup.ai"
python -m lightup_metrics_trigger --workspace prod_db --metric workflow_test
```

## Testing

```bash
pytest tests/
```
