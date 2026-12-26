import argparse
import json
import logging
import os
import sys
import tempfile
import time

import lightctl.config

logger = logging.getLogger(__name__)


class TriggerError(RuntimeError):
    """Raised when a metric cannot be found, triggered or monitored."""


def _configure_lightctl(refresh_token: str, url_base: str) -> str:
    """Point lightctl at the given credentials; return a temp file to delete.

    Every lightctl version reads a credential file, so one is written to a
    private temp file for this run. lightctl reads its config when its client
    module is imported, so this must run before importing
    lightctl.lightup_client.
    """
    fd, path = tempfile.mkstemp(prefix="lightup-cred-", suffix=".json")
    with os.fdopen(fd, "w") as f:
        json.dump({"data": {"refresh": refresh_token, "server": url_base}}, f)
    os.chmod(path, 0o600)
    lightctl.config.CREDENTIAL_FILE_PATH = path  # lightctl 1.2.0 (PyPI)
    lightctl.config.LIGHTCTL_CREDENTIAL_PATH = path  # later versions
    # Versions that also read these settings take them over the file.
    lightctl.config.LIGHTUP_REFRESH_TOKEN = refresh_token
    lightctl.config.LIGHTUP_URL_BASE = url_base
    return path


def trigger_metric(
    workspace_name: str,
    metric_name: str,
    credential_path: str = "lightup-api-credential.json",
    poll_interval: int = 10,
    lightup_refresh_token: str | None = None,
    lightup_url_base: str | None = None,
    dry_run: bool = False,
    timeout: int | None = None,
) -> None:
    """Trigger a Lightup metric and wait until its run completes.

    Raises ValueError if the token or URL is missing, and TriggerError if the
    workspace or metric is not found, the trigger fails, or the timeout passes.
    """
    if not lightup_refresh_token:
        raise ValueError(
            "Lightup refresh token is required "
            "(--lightup-refresh-token or LIGHTUP_REFRESH_TOKEN)"
        )
    if not lightup_url_base:
        raise ValueError(
            "Lightup URL base is required (--lightup-url-base or LIGHTUP_URL_BASE)"
        )

    lightup_refresh_token = lightup_refresh_token.strip('"')
    lightup_url_base = lightup_url_base.strip('"')
    logger.info("Config set - Token: set, URL: %s", lightup_url_base)
    logger.info(
        "Starting metric trigger for workspace: %s, metric: %s",
        workspace_name,
        metric_name,
    )

    if dry_run:
        logger.info(
            "DRY RUN: Would trigger metric '%s' in workspace '%s'",
            metric_name,
            workspace_name,
        )
        logger.info("DRY RUN: Credential path: %s", credential_path)
        logger.info("DRY RUN: Poll interval: %s seconds", poll_interval)
        logger.info("DRY RUN: Timeout: %s", f"{timeout} seconds" if timeout else "none")
        logger.info("DRY RUN: URL base: %s", lightup_url_base)
        return

    cred_path = _configure_lightctl(lightup_refresh_token, lightup_url_base)
    try:
        _run(workspace_name, metric_name, poll_interval, timeout)
    finally:
        os.remove(cred_path)


def _run(
    workspace_name: str, metric_name: str, poll_interval: int, timeout: int | None
) -> None:
    from lightctl.lightup_client import MetricClient, SourceClient, WorkspaceClient

    workspaces = WorkspaceClient().get_workspaces_by_name(workspace_name)
    if not workspaces or not workspaces[0].get("uuid"):
        raise TriggerError(f"Workspace '{workspace_name}' not found")
    workspace_id = workspaces[0]["uuid"]
    logger.info("Workspace ID: %s", workspace_id)

    metric_client = MetricClient()
    source_client = SourceClient()

    metrics = metric_client.get_metric_by_name(workspace_id, metric_name)
    metric_uuid = metrics[0].get("metadata", {}).get("uuid") if metrics else None
    if not metric_uuid:
        raise TriggerError(f"Metric '{metric_name}' not found")
    logger.info("Metric UUID: %s", metric_uuid)

    try:
        source_client.trigger_source(
            workspace_id, metric_uuid, {"metricUuids": [metric_uuid]}
        )
    except Exception as e:
        raise TriggerError(f"Error triggering metric: {e}") from e
    logger.info("Trigger request accepted")

    deadline = time.monotonic() + timeout if timeout else None
    while True:
        try:
            response = metric_client.get_metric(workspace_id, metric_uuid)
            trigger_status = response["status"]["triggered"]["triggerRunStatus"]
        except Exception as e:
            raise TriggerError(f"Error monitoring metric: {e}") from e
        logger.info("Trigger status: %s", trigger_status)
        if trigger_status == "completed":
            break
        if deadline is not None and time.monotonic() >= deadline:
            raise TriggerError(
                f"Timed out after {timeout} seconds (last status: {trigger_status})"
            )
        logger.info("Waiting %s seconds...", poll_interval)
        time.sleep(poll_interval)
    logger.info("Metric triggered successfully!")


def main(argv: list[str] | None = None) -> None:
    """The single entry point, with the same arguments everywhere.

    Databricks (Entry Point "main") and `python -m lightup_metrics_trigger`
    pass command-line arguments; Python callers such as a Snowflake procedure
    pass them as a list: main(["--workspace", "w", "--metric", "m"]).
    Exits with code 1 on failure and 2 on invalid arguments.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    parser = argparse.ArgumentParser(description="Trigger and monitor Lightup metrics")
    parser.add_argument(
        "--workspace", "-w", required=True, help="Lightup Workspace name"
    )
    parser.add_argument("--metric", "-m", required=True, help="Lightup Metric name")
    parser.add_argument(
        "--credential-path",
        "-c",
        default="lightup-api-credential.json",
        help="Path to credentials file (currently unused; kept for compatibility)",
    )
    parser.add_argument(
        "--poll-interval",
        "-p",
        type=int,
        default=10,
        help="Seconds between status checks",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=None,
        help="Give up after this many seconds (default: wait indefinitely)",
    )
    parser.add_argument(
        "--lightup-refresh-token",
        default=os.getenv("LIGHTUP_REFRESH_TOKEN"),
        help="Lightup API refresh token (prefer the LIGHTUP_REFRESH_TOKEN env var)",
    )
    parser.add_argument(
        "--lightup-url-base",
        default=os.getenv("LIGHTUP_URL_BASE"),
        help="Lightup API url base",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be executed without running",
    )

    args = parser.parse_args(argv)
    if not args.lightup_refresh_token:
        parser.error("--lightup-refresh-token or LIGHTUP_REFRESH_TOKEN is required")
    if not args.lightup_url_base:
        parser.error("--lightup-url-base or LIGHTUP_URL_BASE is required")

    try:
        trigger_metric(
            workspace_name=args.workspace,
            metric_name=args.metric,
            credential_path=args.credential_path,
            poll_interval=args.poll_interval,
            lightup_refresh_token=args.lightup_refresh_token,
            lightup_url_base=args.lightup_url_base,
            dry_run=args.dry_run,
            timeout=args.timeout,
        )
    except (TriggerError, ValueError) as e:
        logger.error("%s", e)
        sys.exit(1)
