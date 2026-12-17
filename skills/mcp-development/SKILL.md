---
name: mcp-development
description: Build Model Context Protocol (MCP) servers and clients in Python — MCP architecture (hosts, clients, servers), tools, resources and prompts, the official Python SDK (MCPServer in current releases, FastMCP in 1.x), stdio vs Streamable HTTP transports, the no-stdout rule for stdio servers, input validation, authorization and least privilege, safe tool design, testing with the MCP Inspector, configuring servers in Claude Code and other clients, versioning and security best practices. Use when creating or reviewing an MCP server, exposing internal APIs or data to AI clients, or deciding between MCP and direct tool calling.
---

# MCP Development

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Expose your systems to AI applications through MCP with the same safety bar as a public API: validated inputs, least privilege, authorization, rate limits and audit logs. Governed by `rules/ai-quality.md` (AI-10 to AI-12) and `rules/security.md`.

## Scope

**In scope:** MCP concepts, Python server implementation, transports, security, testing, client configuration.

**Out of scope:** agent loop design (`ai-agents`); the business services behind tools (`python-backend`); LLM call mechanics (`llm-engineering`).

## When to Use

- Making internal data or actions available to Claude, IDEs or other MCP clients.
- Reviewing an MCP server for security.
- Choosing MCP vs in-app function calling.

## Prerequisites

`ai-agents`, `python-backend`, `python-advanced` (async).

## Learning Objectives

1. Explain hosts, clients, servers and the three server capabilities.
2. Implement a stdio MCP server with typed tools using the official SDK.
3. Choose stdio vs Streamable HTTP and secure the HTTP transport.
4. Design tools with validation, authorization and bounded outputs.
5. Test servers with unit tests and the MCP Inspector.
6. Configure the server in Claude Code.

## Core Concepts

**Architecture:** a *host* (Claude Desktop, Claude Code, an IDE, your agent) runs *clients*, each connected to one *server*. Servers expose:
- **Tools** — functions the model can call (with user approval in many hosts).
- **Resources** — readable data identified by URIs (files, records).
- **Prompts** — reusable prompt templates users can invoke.

**Transports:** *stdio* — the host starts the server as a subprocess and talks JSON-RPC over stdin/stdout (local, single user). *Streamable HTTP* — a network service serving many clients; needs authentication, TLS and rate limiting.

**The stdio rule:** a stdio server must never write anything except protocol messages to stdout; `print()` corrupts the stream. Log to stderr or files.

**Protocol versions:** the specification is versioned by date (the current revision when this skill was verified is 2026-07-28). SDKs negotiate versions with clients; keep the SDK updated and pinned.

**SDK versions:** the official Python SDK's current documentation uses `from mcp.server import MCPServer`; 1.x releases used `from mcp.server.fastmcp import FastMCP` with the same decorator style. Check which major version your lock file pins and follow that version's README.

**MCP vs direct tool calling:** MCP when tools should be reusable across multiple AI clients or teams; direct function calling when tools are private to one application (`context/technology-selection.md`).

**Security model:** an MCP server is an API reachable by a model that may be manipulated by prompt injection. Every tool enforces validation, authorization and limits itself; descriptions and annotations are hints to clients, not controls (AI-02, AI-10).

## Implementation

Project setup (uv, as in the official quickstart):

```bash
uv init orders-mcp && cd orders-mcp
uv add "mcp[cli]"
```

A read-only stdio server with validated tools (current SDK naming; on 1.x use `FastMCP` from `mcp.server.fastmcp`):

```python
# server.py
import logging
import os
import re
import sys

from mcp.server import MCPServer

logging.basicConfig(stream=sys.stderr, level=logging.INFO)      # never log to stdout in a stdio server
logger = logging.getLogger("orders-mcp")

mcp = MCPServer("orders")
ORDER_ID = re.compile(r"^ORD-\d{6,10}$")
CUSTOMER_ID = os.environ["ORDERS_MCP_CUSTOMER_ID"]               # identity provided by the host config, not by the model
MAX_RESULTS = 20


@mcp.tool()
async def get_order(order_id: str) -> dict:
    """Get status and total for one of the configured customer's orders.

    Args:
        order_id: Order identifier such as ORD-1234567.
    """
    if not ORDER_ID.match(order_id):
        return {"error": "invalid order_id format"}
    order = await orders_api.get_for_customer(order_id, customer_id=CUSTOMER_ID)   # ownership enforced
    if order is None:
        return {"error": "not found"}
    logger.info("get_order order_id=%s", order_id)
    return {"order_id": order.id, "status": order.status, "total_paise": order.total_paise}


@mcp.tool()
async def list_recent_orders(limit: int = 10) -> list[dict]:
    """List the configured customer's most recent orders (newest first).

    Args:
        limit: Number of orders to return, 1 to 20.
    """
    limit = max(1, min(limit, MAX_RESULTS))
    orders = await orders_api.list_for_customer(CUSTOMER_ID, limit=limit)
    return [{"order_id": o.id, "status": o.status, "ordered_at": o.ordered_at.isoformat()} for o in orders]


if __name__ == "__main__":
    mcp.run(transport="stdio")
```

Registering the server with Claude Code (project-scoped `.mcp.json`; secrets come from the environment, not the file):

```json
{
  "mcpServers": {
    "orders": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/orders-mcp", "server.py"],
      "env": { "ORDERS_MCP_CUSTOMER_ID": "${ORDERS_MCP_CUSTOMER_ID}" }
    }
  }
}
```

Unit-testing tool logic without the protocol (keep handlers thin over testable functions):

```python
import pytest

@pytest.mark.anyio
async def test_get_order_rejects_malformed_id() -> None:
    assert await get_order("1; DROP TABLE orders") == {"error": "invalid order_id format"}

@pytest.mark.anyio
async def test_get_order_hides_other_customers_orders(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("server.orders_api", FakeOrdersApi(owner_of={"ORD-1234567": "someone-else"}))
    assert await get_order("ORD-1234567") == {"error": "not found"}
```

Interactive testing with the MCP Inspector (from the SDK's CLI extras): run the server through the inspector, list tools, call them with valid and invalid arguments, and confirm nothing is written to stdout except protocol messages.

## Advanced Topics

- **Streamable HTTP servers** for shared, remote use: put them behind TLS, authenticate clients (the spec defines OAuth-based authorization for HTTP transports), bind identity to the authenticated user, rate limit per client, and validate the `Origin` header for browser-reachable servers.
- **Resources and prompts:** expose read-only reference data as resources and common workflows as prompts; follow the SDK's decorators for your version.
- **Tool annotations** (read-only, destructive hints) help clients ask for confirmation; still enforce approval server-side for destructive actions (AI-11).
- **Structured tool output** with schemas in newer protocol revisions.
- **Packaging** servers as installable CLIs or containers; distributing them inside Claude Code plugins (`.mcp.json` at the plugin root).

## Common Mistakes

| Mistake | Fix |
|---|---|
| `print()` in a stdio server | Log to stderr |
| Identity taken from tool arguments | From host configuration or the authenticated HTTP session (AI-10) |
| Generic "run query"/"fetch URL" tools | Narrow tools; allow-lists (`rules/security.md` SE-06) |
| Unbounded results (all orders, whole files) | Limits and pagination |
| Secrets in `.mcp.json` committed to git | Environment variables / secret stores (SE-20) |
| Destructive tools relying on the client to confirm | Server-side approval or no destructive tools (AI-11) |
| Using an SDK example from a different major version | Check the pinned version's README |
| Remote HTTP server without auth | OAuth/token auth, TLS, rate limits |

## Best Practices

- Start read-only; add write tools one at a time with approval and audit.
- Tool docstrings are the model-facing description: precise, with argument formats and limits.
- Keep the MCP layer thin; business logic and authorization live in services shared with your normal API.

## Performance

- Tools should return compact results; large payloads consume the client's context window and cost tokens.
- Use async clients and connection pools in the server; set timeouts on backend calls (`rules/production-readiness.md` PR-12).

## Security

- Treat every tool call as untrusted input from the internet (SE-01) and every tool result you fetch from elsewhere as untrusted content (AI-01).
- Follow the MCP security best practices page; review for confused-deputy problems when your server calls other services with its own credentials.
- If `engineering-mentor` is installed, run `/engineering-mentor:security-review` on the server; otherwise apply `rules/security.md` and `ai-security`.

## Testing

- Unit tests for validation, authorization and limits; protocol-level smoke test via the inspector or an SDK client session; injection scenarios when used by an agent (`rules/testing.md` TE-41).

## Production

- Version the server; log every tool call with redacted arguments and caller identity; monitor error rates and latency.
- For HTTP servers: health checks, autoscaling, auth token rotation and dependency scanning, per `rules/production-readiness.md`.

## Exercises

1. **(Beginner)** Build a stdio server with one tool that returns the current time in a requested IANA time zone, validating the zone.
2. **(Intermediate)** Expose a read-only "search docs" tool over a local folder with path-traversal protection and result limits.
3. **(Intermediate)** Write unit tests proving a tool cannot read another customer's data.
4. **(Advanced)** Convert the server to Streamable HTTP with token authentication and per-client rate limiting; document the threat model.

## Mini Projects

Expose the read tools of the AI agent with tools (`context/projects/advanced.md`, A6) as an MCP server and use it from Claude Code (Level 8 assignment 4).

## Official Documentation

- Model Context Protocol: https://modelcontextprotocol.io/
- Build an MCP server (Python section): https://modelcontextprotocol.io/docs/2026-07-28/develop/build-server.md
- MCP security best practices: https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices.md
- MCP Python SDK: https://github.com/modelcontextprotocol/python-sdk · uv: https://docs.astral.sh/uv/

Last verified: MCP site and Python server tutorial verified 2026-12-17 (spec 2026-07-28, `MCPServer`); others listed in `context/official-documentation.md`.

## Related Skills

- `ai-agents` — how models use the tools.
- `python-backend` — the services behind tools.
- `ai-security` — threat model for tool exposure.
- `llm-engineering` — client-side model calls.
