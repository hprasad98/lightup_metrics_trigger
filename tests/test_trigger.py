import json
import os
import sys
import types
from unittest.mock import MagicMock

import pytest

# Stub lightctl so the tests run without the real package or network access.
_lightctl = types.ModuleType("lightctl")
_config = types.ModuleType("lightctl.config")
_client = types.ModuleType("lightctl.lightup_client")
_client.WorkspaceClient = MagicMock()
_client.MetricClient = MagicMock()
_client.SourceClient = MagicMock()
_lightctl.config = _config
_lightctl.lightup_client = _client
sys.modules.update(
    {
        "lightctl": _lightctl,
        "lightctl.config": _config,
        "lightctl.lightup_client": _client,
    }
)

from lightup_metrics_trigger.trigger import TriggerError, main, trigger_metric  # noqa: E402

TOKEN = "test-token-not-real"
URL = "https://example.invalid"


@pytest.fixture(autouse=True)
def clients(monkeypatch):
    ws, metric, source = MagicMock(), MagicMock(), MagicMock()
    monkeypatch.setattr(_client, "WorkspaceClient", MagicMock(return_value=ws))
    monkeypatch.setattr(_client, "MetricClient", MagicMock(return_value=metric))
    monkeypatch.setattr(_client, "SourceClient", MagicMock(return_value=source))
    monkeypatch.setattr("lightup_metrics_trigger.trigger.time.sleep", lambda _: None)
    ws.get_workspaces_by_name.return_value = [{"uuid": "workspace-123"}]
    metric.get_metric_by_name.return_value = [{"metadata": {"uuid": "metric-456"}}]
    metric.get_metric.return_value = {
        "status": {"triggered": {"triggerRunStatus": "completed"}}
    }
    return ws, metric, source


def run(**kwargs):
    params = dict(
        workspace_name="my_workspace",
        metric_name="my_metric",
        lightup_refresh_token=TOKEN,
        lightup_url_base=URL,
    )
    params.update(kwargs)
    trigger_metric(**params)


def test_success(clients):
    ws, metric, source = clients
    run()
    ws.get_workspaces_by_name.assert_called_once_with("my_workspace")
    metric.get_metric_by_name.assert_called_once_with("workspace-123", "my_metric")
    source.trigger_source.assert_called_once_with(
        "workspace-123", "metric-456", {"metricUuids": ["metric-456"]}
    )
    assert _config.LIGHTUP_REFRESH_TOKEN == TOKEN


def test_credential_file_written_then_removed(clients):
    seen = {}

    def capture(*_args):
        path = _config.CREDENTIAL_FILE_PATH
        assert path == _config.LIGHTCTL_CREDENTIAL_PATH
        with open(path) as f:
            seen.update(json.load(f))
        return [{"uuid": "workspace-123"}]

    clients[0].get_workspaces_by_name.side_effect = capture
    run()
    assert seen == {"data": {"refresh": TOKEN, "server": URL}}
    assert not os.path.exists(_config.CREDENTIAL_FILE_PATH)


def test_credential_file_removed_on_failure(clients):
    clients[1].get_metric_by_name.return_value = []
    with pytest.raises(TriggerError):
        run()
    assert not os.path.exists(_config.CREDENTIAL_FILE_PATH)


def test_polls_until_completed(clients):
    _, metric, _ = clients
    metric.get_metric.side_effect = [
        {"status": {"triggered": {"triggerRunStatus": s}}}
        for s in ("pending", "running", "completed")
    ]
    run()
    assert metric.get_metric.call_count == 3


def test_workspace_not_found(clients):
    clients[0].get_workspaces_by_name.return_value = []
    with pytest.raises(TriggerError, match="Workspace 'my_workspace' not found"):
        run()


def test_metric_not_found(clients):
    clients[1].get_metric_by_name.return_value = []
    with pytest.raises(TriggerError, match="Metric 'my_metric' not found"):
        run()


def test_trigger_failure_raises(clients):
    clients[2].trigger_source.side_effect = RuntimeError("boom")
    with pytest.raises(TriggerError, match="boom"):
        run()


def test_timeout(clients, monkeypatch):
    clients[1].get_metric.return_value = {
        "status": {"triggered": {"triggerRunStatus": "running"}}
    }
    ticks = iter([0, 5, 11])
    monkeypatch.setattr(
        "lightup_metrics_trigger.trigger.time.monotonic", lambda: next(ticks)
    )
    with pytest.raises(TriggerError, match="Timed out"):
        run(timeout=10)


def test_missing_token_raises():
    with pytest.raises(ValueError, match="refresh token"):
        run(lightup_refresh_token=None)


def test_dry_run_does_not_call_api_or_log_token(clients, caplog):
    caplog.set_level("INFO")
    run(dry_run=True)
    clients[2].trigger_source.assert_not_called()
    assert TOKEN not in caplog.text


def test_cli_exits_nonzero_on_failure(clients, monkeypatch):
    clients[1].get_metric_by_name.return_value = []
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "prog",
            "-w",
            "my_workspace",
            "-m",
            "my_metric",
            "--lightup-refresh-token",
            TOKEN,
            "--lightup-url-base",
            URL,
        ],
    )
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 1


def test_cli_requires_token(monkeypatch):
    monkeypatch.delenv("LIGHTUP_REFRESH_TOKEN", raising=False)
    monkeypatch.setattr(
        sys, "argv", ["prog", "-w", "a", "-m", "b", "--lightup-url-base", URL]
    )
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2


def test_main_accepts_argv_list(clients, monkeypatch):
    monkeypatch.setenv("LIGHTUP_REFRESH_TOKEN", TOKEN)
    monkeypatch.setenv("LIGHTUP_URL_BASE", URL)
    main(["--workspace", "my_workspace", "--metric", "my_metric"])
    clients[2].trigger_source.assert_called_once()


def test_main_argv_failure_exits_1(clients, monkeypatch):
    monkeypatch.setenv("LIGHTUP_REFRESH_TOKEN", TOKEN)
    monkeypatch.setenv("LIGHTUP_URL_BASE", URL)
    clients[1].get_metric_by_name.return_value = []
    with pytest.raises(SystemExit) as exc:
        main(["--workspace", "my_workspace", "--metric", "my_metric"])
    assert exc.value.code == 1
