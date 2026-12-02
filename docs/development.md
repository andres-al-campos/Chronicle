# Development

## How it works

Chronicle is three pieces that hand off to each other:

1. **The browser extension** (`extension/`) — a Chrome and Firefox extension that
   exports your Claude.ai conversation history (all of it, or a date-bounded slice)
   as a single JSON file.
2. **The pipeline** (`pipeline/`) — a Python CLI that ingests those exports, splits
   them into per-conversation files, tracks freshness from timestamps, and
   orchestrates Claude to write the summaries and period entries.
3. **The MCP server** (`pipeline/chronicle/mcp_server.py`) — exposes the processed
   archive to Claude Desktop as a set of search/read tools, so you can ask Claude to
   find, quote, and reflect on past conversations.

```
Claude.ai  ──(extension)──▶  export.json  ──(pipeline)──▶  summaries + entries  ──(MCP)──▶  Claude Desktop
```

## Security posture

Chronicle treats your conversation content as untrusted input (it's anything you've
ever pasted into Claude). Every `claude` invocation in the summarize/synthesize passes
runs with file-writing and shell tools disabled — the Python wrapper
is the only thing that writes files. Details in
[pipeline/README.md](../pipeline/README.md#security-posture) and
`pipeline/chronicle/claude_invoke.py`.
