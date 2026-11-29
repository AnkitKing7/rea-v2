# Bridge to morluto/rea (external)

## What is morluto/rea?

[morluto/rea](https://github.com/morluto/rea) is a separate open-source project:
**“Reverse Engineer Anything”** — an MCP server + CLI that drives local reverse-engineering
tools (Hopper, Ghidra, IDA, Kuna, JS/Electron analysis, etc.).

It is **not** the same codebase as **REA v2 Ultimate** (this repository), which focuses on:

- authorized **website** analysis (Playwright, OCR, sections)
- project persistence, reconstruction scaffolds
- multi-agent orchestration and a Claude Code–style UI
- **Powered by AnkitCoder**

## How they work together

REA v2 acts as an **MCP client/host**. You can register morluto’s MCP server as an external tool provider:

```bash
# On a machine with Node.js, install/setup official REA agents MCP
npx rea-agents@latest setup
```

Then in REA v2 either:

1. Enable the `rea-external` preset (if the CLI entrypoint matches your install), or  
2. Add a custom server in `~/.rea/mcp.json` pointing at the stdio command that `rea-agents` documents for MCP mode.

```http
POST /api/v1/mcp/servers
{
  "name": "morluto-rea",
  "command": "npx",
  "args": ["-y", "rea-agents@latest", "mcp"],
  "enabled": true,
  "description": "External binary/JS reverse engineering MCP"
}
POST /api/v1/mcp/servers/morluto-rea/connect
```

## Legal / ethics

- Only analyze software and sites you **own or are authorized** to inspect.
- morluto/rea is MIT; respect its disclaimer and third-party tool licenses (IDA, Hopper, …).
- Do not redistribute morluto/rea source as if it were REA v2.

## UI

The REA v2 frontend is a **Claude Code–style** chat session (`/commands`, streaming status).
Footer branding: **Powered by AnkitCoder**.
