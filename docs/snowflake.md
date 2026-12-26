# Snowflake (untested)

> This setup has not been tested yet. It is based on the Snowflake docs; please open an issue if you try it.

A Snowflake task runs SQL, so Python runs in a task through a stored procedure. Run the trigger as a Python stored procedure, called by a task that runs `AFTER` your load task:

1. **Allow calls to Lightup** with a network rule and an [external access integration](https://docs.snowflake.com/en/developer-guide/external-network-access/external-network-access-overview), and store the refresh token in a Snowflake secret.
2. **Get the package and `lightctl`** from PyPI with [Artifact Repository](https://docs.snowflake.com/en/developer-guide/udf/python/udf-python-packages), or upload the wheels to a stage and use `IMPORTS`.
3. **Call `main()`** from the procedure handler with the same arguments as on the command line, reading the token from the secret.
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
  PACKAGES = ('snowflake-snowpark-python', 'lightup-metrics-trigger==0.2.0')
  EXTERNAL_ACCESS_INTEGRATIONS = (lightup_access)
  SECRETS = ('token' = lightup_refresh_token)
  HANDLER = 'run'
AS $$
import os
import _snowflake
from lightup_metrics_trigger import main

def run(session, workspace, metric):
    os.environ["LIGHTUP_REFRESH_TOKEN"] = _snowflake.get_generic_secret_string("token")
    main([
        "--workspace", workspace,
        "--metric", metric,
        "--lightup-url-base", "https://<your-instance>.lightup.ai",
        "--timeout", "1800",
    ])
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
- On failure `main()` raises `SystemExit` with code 1; check that Snowflake reports this as a failed call, which fails the task so later tasks in the graph do not run.
