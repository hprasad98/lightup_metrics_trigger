from unittest.mock import patch, MagicMock
import pytest
from lightup_metrics_trigger.main import main


@patch("lightup_metrics_trigger.main.WorkspaceClient")
@patch("lightup_metrics_trigger.main.MetricClient")
@patch("lightup_metrics_trigger.main.SourceClient")
@patch("lightup_metrics_trigger.main.time.sleep")
def test_main_success(mock_sleep, mock_source_client, mock_metric_client, mock_workspace_client):
    mock_workspace_client.return_value.get_workspaces_by_name.return_value = [{"uuid": "workspace-123"}]
    mock_metric_client.return_value.get_metrics.return_value = [{"name": "test_metric", "uuid": "metric-456"}]
    mock_source_client.return_value.trigger_source.return_value = {"triggerUuid": "trigger-789"}
    mock_metric_client.return_value.get_metric.return_value = {"status": {"triggered": {"triggerRunStatus": "completed"}}}
    
    main("prod_db", "test_metric")
    
    mock_workspace_client.return_value.get_workspaces_by_name.assert_called_once_with("prod_db")
    mock_metric_client.return_value.get_metrics.assert_called_once_with("workspace-123")
    mock_source_client.return_value.trigger_source.assert_called_once()


@patch("lightup_metrics_trigger.main.WorkspaceClient")
@patch("lightup_metrics_trigger.main.MetricClient")
def test_main_metric_not_found(mock_metric_client, mock_workspace_client, capsys):
    mock_workspace_client.return_value.get_workspaces_by_name.return_value = [{"uuid": "workspace-123"}]
    mock_metric_client.return_value.get_metrics.return_value = [{"name": "other_metric", "uuid": "metric-456"}]
    
    main("prod_db", "nonexistent_metric")
    
    captured = capsys.readouterr()
    assert "Error: Metric 'nonexistent_metric' not found" in captured.out
