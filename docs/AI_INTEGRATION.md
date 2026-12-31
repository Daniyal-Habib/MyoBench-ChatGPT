# Connecting external AI models to the delivery record audit

The restricted audit profile reports only counts and scope. Use it when an
external client should have no access to individual records. The default
MCP server retains the 19 retrospective analysis tools. Neither profile can
write delivery records, issue scientist approval or authorize clinical or
laboratory work.

Provider safety policies apply in both modes. MyoBench cannot control, disable
or bypass a provider's safety policy. A client using ChatGPT, Gemini or another
hosted model may send tool results to that provider. Keep the client offline
for strictly local work. The application
requires no model, API key or outbound connection.

## Audit tools

| MCP tool | HTTP GET under `/api/v1/delivery` | Purpose |
| --- | --- | --- |
| `get_delivery_ai_brief` | `/ai-brief` | Read the scope, restrictions and privacy notice. |
| `get_delivery_audit` | `/audit` | Count records, pending decisions, checked receipts, legacy reviews and integrity failures. |

The restricted MCP and HTTP servers register no write operations. Each audit
tool takes an empty object. Both use the workspace selected by `MYOBENCH_HOME`.
For a custom directory, set the same absolute path in the client and the local application.
Startup can initialize storage or upgrade the local schema as usual.

## Restricted MCP connection for sharing aggregate counts

Any MCP client that supports local stdio servers can use MyoBench. Put the
absolute path to the installed checkout in place of `/absolute/path`.

```json
{
  "mcpServers": {
    "myobench": {
      "command": "/absolute/path/to/MyoBench/.venv/bin/myobench",
      "args": ["mcp", "--audit-only"]
    }
  }
}
```

On Windows use the full path to `.venv\Scripts\myobench.exe` with escaped
backslashes. For clients with different configuration formats, supply the
executable and arguments separately. The audit profile uses stdio only.

## HTTP and OpenAPI for a local function-calling host

Use the installed environment to start just the audit service on loopback.

```sh
myobench delivery audit-server
```

The audit service uses port 8000. Run it separately from the full workbench on
that port. In a second terminal, check the two routes.

```sh
base=http://127.0.0.1:8000/api/v1/delivery
curl -fsS "$base/ai-brief"
curl -fsS "$base/audit"
```

Import the [two-operation OpenAPI schema](delivery-audit.openapi.json) or read
it from [the running service](http://127.0.0.1:8000/api/v1/delivery/audit/openapi.json).
A local host can map the two operation IDs to the corresponding GET routes.
Loopback refers to the machine making the request. A remotely hosted action
cannot directly access this server. Keep the service private and avoid public
tunnels. A filtered schema alone does not limit other requests to the full app.

## Review and privacy

The full workspace API includes local writes and has no login. The audit
profile has no review tools. A checksum verifies record consistency only.
It does not authenticate a reviewer or establish clinical validity. Existing
decisions without original receipts count separately as legacy reviews.
