# ChatGPT plugin

The package that is uploaded to ChatGPT's plugin directory. It holds no server of its own: `mcp.json` connects to the hosted Finance Database server at `https://financedatabase.jeroenbouma.com/mcp`, which needs no sign-in and no API key.

## Contents

- `plugin.json`: the manifest, with the listing text, the review test cases and the release notes.
- `mcp.json`: the connection to the hosted server, with `extensions["com.openai"].auth.type` set to `none` (the server needs no sign-in, which the submission asks to be declared).
- `skills/get-started/SKILL.md`: the onboarding skill.
- The other skills (`find-peers`, `screen-market`, `find-etfs`, `identify-symbols`) are written from the prompts of the server in `financedatabase/mcp_server/config.yaml` when the ZIP is built, so they follow the server.
- The icon is `financedatabase/mcp_server/mcpb/finance_database_icon.png`.

## Build

```bash
uv run python scripts/build_chatgpt_plugin.py finance-database-plugin.zip
```

This writes the portable-format ZIP and, next to it, `finance-database-plugin-codex-format.zip`: the same package in the Codex format, to upload instead when the dashboard refuses the first. The build checks the package against the rules of the submission and only writes the ZIPs when it passes. Raise `version` in `plugin.json` for every new upload.

## Outside the ZIP

These belong in the dashboard, not in the package: the verified developer identity, the domain verification, a demo recording URL and the policy attestations. The verification token is served by the server from `/.well-known/openai-apps-challenge` while `FD_MCP_OPENAI_APPS_CHALLENGE` is set in the `.env` next to `docker-compose.yml`; the server reads the variable at start, so it needs a restart.
