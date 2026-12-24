# Roblox Dev Skill

[![CI](https://github.com/MSayib/roblox-dev-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/MSayib/roblox-dev-skill/actions/workflows/ci.yml) · [MIT](LICENSE) · [Changelog](CHANGELOG.md)

Give your coding agent a Roblox workflow. Write strict Luau, validate player input on the server, check engine APIs, then playtest in Studio. [SKILL.md](SKILL.md) routes each task to the relevant [guides](references/).

**OpenAI Codex · ChatGPT Skills · Claude Code · Cursor · Gemini CLI · [other agents](docs/installation.md#supported-agents)**

## Built with the skill

[![Solar Wake in Roblox Studio. A hovercraft switches lanes to collect gold and dodge red barriers.](examples/solar-wake/play.gif)](examples/solar-wake/)

**[Play or extend Solar Wake](examples/solar-wake/)** · 18 gates, three lives, one server-scored run. The GIF comes from a Studio playtest using simulated keyboard input. The [server](examples/solar-wake/Race.server.luau) decides each hit. The [client](examples/solar-wake/Pilot.client.luau) builds the track and cockpit display from Roblox primitives.

## Install

**macOS, Linux, WSL or Git Bash**

```bash
curl -fsSL https://raw.githubusercontent.com/MSayib/roblox-dev-skill/master/install.sh | bash
```

**Windows PowerShell**

```powershell
irm https://raw.githubusercontent.com/MSayib/roblox-dev-skill/master/install.ps1 | iex
```

Choose your agent, then restart it. [Codex](https://developers.openai.com/codex/skills/) reads the user installation in `~/.agents/skills`. For [ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt), use **Plugins → Skills → Add → Upload** where your plan and workspace allow it. [Setup, updates and removal](docs/installation.md)

Studio control requires a client connected to [Roblox Studio MCP](https://create.roblox.com/docs/studio/mcp). Without it, the agent can still write and review code. Try this in a test place.

> Build a coin pickup. Reject invalid and distant claims on the server. Playtest a valid pickup twice and show that it pays once.

## Verification

**v2.25.0 · 24 Dec 2026** · Studio `0.751.0.7511598` · Luau release `0.751`

147 snippets checked statically. 139 ran in Studio and passed, including three plugin cases. Eight examples were intentionally excluded from execution. [Results and limits](docs/verification-0.751.md) · [Run tests](docs/testing.md) · [API snapshots](docs/robloxdocs.md) · [How it works](docs/how-it-works.md)
