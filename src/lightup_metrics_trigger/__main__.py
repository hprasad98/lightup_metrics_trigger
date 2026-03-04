import os
import time
import argparse
import logging
import lightctl.config

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)


def trigger_metric(
    workspace_name,
    metric_name,
    credential_path="lightup-api-credential.json",
    poll_interval=10,
    lightup_refresh_token=None,
    lightup_url_base=None,
    dry_run=False,
):
    # os.environ["LIGHTUP_REFRESH_TOKEN"] = lightup_refresh_token or ""
    # os.environ["LIGHTUP_URL_BASE"] = lightup_url_base or ""
    lightctl.config.LIGHTUP_REFRESH_TOKEN = lightup_refresh_token.strip('"')
    lightctl.config.LIGHTUP_URL_BASE = lightup_url_base.strip('"')
    
    from lightctl.lightup_client import WorkspaceClient, MetricClient, SourceClient
    
    token_len = int(len(lightctl.config.LIGHTUP_REFRESH_TOKEN)/10)
    token_display = lightctl.config.LIGHTUP_REFRESH_TOKEN[:token_len] + "..." if lightctl.config.LIGHTUP_REFRESH_TOKEN else None
    logger.info(f"Config set - Token: {token_display}, URL: {lightctl.config.LIGHTUP_URL_BASE}")
    

    logger.info(
        f"Starting metric trigger for workspace: {workspace_name}, metric: {metric_name}"
    )

    if dry_run:
        logger.info(
            "DRY RUN: Would trigger metric '%s' in workspace '%s'",
            metric_name,
            workspace_name,
        )
        logger.info("DRY RUN: Credential path: %s", credential_path)
        logger.info("DRY RUN: Poll interval: %s seconds", poll_interval)
        logger.info("DRY RUN: Refresh token: %s", lightup_refresh_token)
        logger.info("DRY RUN: URL base: %s", lightup_url_base)
        return

    workspace_client = WorkspaceClient()
    workspace_id = workspace_client.get_workspaces_by_name(workspace_name)[0].get(
        "uuid", None
    )
    logger.info(f"Workspace ID: {workspace_id}")

    metric_client = MetricClient()
    source_client = SourceClient()

    # Get metric UUID by name
    metrics = metric_client.get_metric_by_name(workspace_id, metric_name)
    metric_uuid = metrics[0]["metadata"].get("uuid", None)
    logger.info(f"Metric UUID: {metric_uuid}")

    if not metric_uuid:
        logger.error(f"Metric '{metric_name}' not found")
        return

    data = {"metricUuids": [metric_uuid]}
    try:
        response = source_client.trigger_source(workspace_id, metric_uuid, data)
        logger.info(f"Trigger successful: {response}")
    except Exception as e:
        logger.error(f"Error triggering metric: {e}")
        return

    try:
        trigger_status = "pending"
        while trigger_status != "completed":
            response = metric_client.get_metric(workspace_id, metric_uuid)
            trigger_status = response["status"]["triggered"]["triggerRunStatus"]
            logger.info(f"Trigger status: {trigger_status}")
            if trigger_status == "completed":
                break
            logger.info(f"Waiting {poll_interval} seconds...")
            time.sleep(poll_interval)
        logger.info("Metric triggered successfully!")
    except Exception as e:
        logger.error(f"Error monitoring metric: {e}")


def main():
    """Entry point for Databricks job tasks"""
    parser = argparse.ArgumentParser(description="Trigger and monitor Lightup metrics")
    parser.add_argument(
        "--workspace", "-w", required=True, help="Lightup Workspace name"
    )
    parser.add_argument("--metric", "-m", required=True, help="Lightup Metric name")
    parser.add_argument(
        "--credential-path",
        "-c",
        default="lightup-api-credential.json",
        help="Path to credentials file",
    )
    parser.add_argument(
        "--poll-interval",
        "-p",
        type=int,
        default=10,
        help="Seconds between status checks",
    )
    parser.add_argument(
        "--lightup-refresh-token",
        default=os.getenv("LIGHTUP_REFRESH_TOKEN"),
        help="Lightup API refresh token",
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

    args = parser.parse_args()

    trigger_metric(
        workspace_name=args.workspace,
        metric_name=args.metric,
        credential_path=args.credential_path,
        poll_interval=args.poll_interval,
        lightup_refresh_token=args.lightup_refresh_token,
        lightup_url_base=args.lightup_url_base,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()
