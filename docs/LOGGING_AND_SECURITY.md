# Logging and local security

Desktop GUI tests replace the keyboard and mouse driver, clipboard and PowerShell calls with isolated test doubles. They verify request handling without manipulating the user's windows. The production PowerShell adapter limits output to 1 MiB, waits up to 12 seconds for output and allows two more seconds for process exit. A nonzero exit is a failure. Text-entry audit events keep the character count and omit the typed content.

The backend uses Spring Boot's existing SLF4J and Logback stack; no extra logging library is needed. Each HTTP request gets a generated `X-Request-ID`. The audit filter records the ID, method, API area, status, completion outcome, and duration. It deliberately excludes headers, URL query strings, request bodies, transcripts, prompts, search queries, and email contents. The error handler returns a generic message and logs the exception type.

Logs go to `logs/jarvis.log` by default. Override with `JARVIS_LOG_FILE`. Rolling limits are `JARVIS_LOG_MAX_FILE_SIZE` (10MB), `JARVIS_LOG_MAX_HISTORY` (7), and `JARVIS_LOG_TOTAL_SIZE_CAP` (70MB). Logs and Python bytecode are ignored by Git. Treat log files as local private data; do not attach them publicly without review.

For debugging, reproduce the request and match the response's `X-Request-ID` to the audit line. If an error needs more detail, add a narrow diagnostic event that logs safe metadata, not the user text or third-party response. Keep credentials in `.env`, which is ignored by Git.

Security design remains incremental. This change does not certify the project as vulnerability-free. The existing code still has older log statements in other services that can include user queries or local file paths; those should be removed before sharing logs. Desktop and tool actions require a separate capability audit, dependency review, and permission tests before any security claim.
