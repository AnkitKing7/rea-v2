# Phase 5 — MCP Client (Full Integration)

## What MCP does in REA

REA acts as an **MCP Host/Client**:

1. Load server configs from `~/.rea/mcp.json`
2. Connect via **stdio** (subprocess + JSON-RPC)
3. Negotiate `initialize` + list tools/resources
4. Call tools with explicit API/agent actions
5. Disconnect cleanly

## Presets

| Name | Command | Purpose |
|------|---------|---------|
| filesystem | `npx @modelcontextprotocol/server-filesystem` | File ops in allowlisted dirs |
| git | `uvx mcp-server-git` | Local git tools |
| fetch | `uvx mcp-server-fetch` | Web → Markdown |
| memory | `npx @modelcontextprotocol/server-memory` | Session memory |
| everything | `npx @modelcontextprotocol/server-everything` | Test server |

## API

```
GET  /api/v1/mcp/health
GET  /api/v1/mcp/presets
GET  /api/v1/mcp/servers
POST /api/v1/mcp/servers
POST /api/v1/mcp/servers/{name}/enable-preset
POST /api/v1/mcp/servers/{name}/connect
POST /api/v1/mcp/servers/{name}/disconnect
GET  /api/v1/mcp/tools
POST /api/v1/mcp/tools/call   { "server", "tool", "arguments" }
```

## Agent

```bash
curl -X POST /api/v1/agents/run -d '{
  "agent_name": "mcp_tools",
  "input_data": { "action": "list" }
}'
```

Actions: `list` | `connect` | `call`

## CLI

```
rea> /mcp list
rea> /mcp presets
rea> /mcp health
```

## Requirements on host

- Node.js (`npx`) for filesystem/memory/everything
- `uvx` (uv) for git/fetch servers
- Network for first package download

Connect is **real** — if binary missing, status = `not_installed` / error message, never fake CONNECTED.

## Security

- Tool calls only via authenticated REA API / explicit agent task
- Filesystem preset should point at an approved workspace path
- No automatic execution of arbitrary downloaded MCP packages beyond user-enabled presets
