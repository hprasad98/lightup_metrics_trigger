# Command line

```bash
python -m lightup_metrics_trigger --workspace <name> --metric <name> [options]
```

## Options

- `--workspace`, `-w` (required): Name of the workspace
- `--metric`, `-m` (required): Name of the metric to trigger
- `--lightup-url-base` (required unless `LIGHTUP_URL_BASE` is set): Lightup API URL
- `--lightup-refresh-token` (required unless `LIGHTUP_REFRESH_TOKEN` is set): Lightup API token. Prefer the env var.
- `--poll-interval`, `-p` (optional): Seconds between status checks (default: 10)
- `--timeout` (optional): Give up after this many seconds (default: wait indefinitely)
- `--credential-path`, `-c` (optional): Currently unused, kept for compatibility
- `--dry-run` (optional): Print configuration without executing

## Environment variables

| Variable | Used for |
|---|---|
| `LIGHTUP_REFRESH_TOKEN` | the Lightup refresh token (preferred over `--lightup-refresh-token`) |
| `LIGHTUP_URL_BASE` | the Lightup URL, for example `https://<your-instance>.lightup.ai` |

Avoid passing the token on the command line, where it can end up in shell history and process lists.

## Examples

### Dry run

```bash
python -m lightup_metrics_trigger \
  --workspace my_workspace \
  --metric my_metric \
  --lightup-url-base https://<your-instance>.lightup.ai \
  --dry-run
```

### Bash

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

## From Python

Call the same entry point with the same arguments as a list:

```python
from lightup_metrics_trigger import main

main(["--workspace", "my_workspace", "--metric", "my_metric"])
```

It reads `LIGHTUP_REFRESH_TOKEN` and `LIGHTUP_URL_BASE` from the environment like the command line does, and raises `SystemExit` with the exit code on failure.

For exit codes, see [How it works](how-it-works.md#exit-codes).
