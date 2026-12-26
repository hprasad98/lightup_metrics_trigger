# Databricks

Run the trigger as a **Python wheel task** that depends on your data job task, so it runs right after the data is loaded.

![Databricks job task configured with lightup_metrics_trigger](images/databricks_job_task.png)

1. Build the wheel:

   ```bash
   uv build
   ```

2. Upload `dist/lightup_metrics_trigger-0.2.0-py3-none-any.whl` to Databricks. Its `lightctl` dependency installs from PyPI; if your cluster has no internet access, also add `lightctl` as a library from a mirror you trust.

3. Configure job task:
   - **Type**: Python wheel
   - **Package**: the uploaded .whl file
   - **Entry Point**: `lightup_metrics_trigger`
   - **Parameters**:

     ```text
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

     ```text
     LIGHTUP_REFRESH_TOKEN={{secrets/lightup/refresh-token}}
     LIGHTUP_URL_BASE={{secrets/lightup/url-base}}
     ```

5. **Not recommended:** passing `--lightup-refresh-token <token>` as a job parameter stores the token in plain text in the job configuration.

If the trigger fails, the task fails and tasks that depend on it do not run. See [How it works](how-it-works.md#exit-codes).
