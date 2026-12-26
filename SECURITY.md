# Security Policy

`lightup_metrics_trigger` is an unofficial, community-maintained wrapper. It is not affiliated with Lightup, Databricks or Snowflake.

## Supported versions

Only the latest `v0.x` release gets security fixes. Update to it before reporting.

## Reporting a vulnerability

Please report vulnerabilities in this package privately, not in a public issue:

1. Go to the repository's **Security** tab.
2. Choose **Report a vulnerability**.
3. Describe the issue, the affected version and, if you can, steps to reproduce.

This is a hobby project maintained in spare time. Expect a first reply within about a week. Fixes are released as a new `v0.x` version, and the advisory is published once a fix is available.

## How this package handles credentials

- The Lightup refresh token is never logged.
- It is passed to `lightctl` through a temporary file readable only by the current user, deleted when the run ends. See [How it works](docs/how-it-works.md#credentials).
- Supply the token through environment variables or your platform's secret store (Databricks Secrets, Snowflake secrets), not as a plain job parameter.

## Out of scope

- Vulnerabilities in the Lightup service or in `lightctl`: report those to Lightup.
- Leaked credentials in your own code, jobs or environment: revoke them in your Lightup account.
