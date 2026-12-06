# 🎮 Roblox Dev Skill

[![CI](https://github.com/MSayib/roblox-dev-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/MSayib/roblox-dev-skill/actions/workflows/ci.yml)

**An [Agent Skill](https://agentskills.io) that makes an AI coding agent write, test, and verify
correct, current Roblox code.** When you mention Roblox, Luau or Roblox Studio, the agent loads
this skill: a routing file ([`SKILL.md`](SKILL.md)) plus 20 focused reference guides on Luau,
client-server architecture, Input Action System, security, moderation/sandboxing, DataStores, UI,
performance, Parallel Luau/profiling, monetization, migration, and driving Roblox Studio through
its 41-tool MCP server (including automatic routing to Studio's 18 built-in `rbx-*` skills,
concept-image-to-3D/material/animation generation, and automated playtest & physics verification).
Works with Claude Code, Codex, Cursor, Gemini CLI, Antigravity, GitHub Copilot, and any agent that
reads the Agent Skills format.

> **Skill 2.24.0** · verified against Roblox Studio **0.749.0.7491426** and **Luau 0.749** on
> 2026-12-06. Every code example was type-checked under `--!strict` and run in a real Studio place,
> and every factual statement checked against an official source or a test.
> Roblox ships weekly, so this is *when it was last verified*, not today's version.

It is Markdown an agent reads. It is **not** an MCP server and ships no tools: for Studio access,
enable [Studio's built-in MCP server](https://create.roblox.com/docs/studio/mcp).

## Quick install

**macOS, Linux, WSL, Git Bash**

```bash
curl -fsSL https://raw.githubusercontent.com/MSayib/roblox-dev-skill/master/install.sh | bash
```

**Windows PowerShell**

```powershell
irm https://raw.githubusercontent.com/MSayib/roblox-dev-skill/master/install.ps1 | iex
```

**Windows CMD**

```bat
curl -fsSL https://raw.githubusercontent.com/MSayib/roblox-dev-skill/master/install.cmd -o install.cmd && install.cmd
```

The installer asks which agents to set up (the ones it finds are pre-selected), stores the skill
once, and links it into each agent, so one update reaches all of them. It can also set up
[`~/RobloxDocs`](docs/robloxdocs.md), a local copy of the Roblox API for fast, offline lookups.
It never deletes anything it did not create.

**Then restart your agent** and try:

> *Create a coin collection system for my Roblox game*

You should get server-authoritative `--!strict` Luau that validates what the client sends. Options,
updating, uninstalling and manual install: **[docs/installation.md](docs/installation.md)**.

## What's inside

Following the [Agent Skills](https://agentskills.io) progressive-disclosure model, the knowledge
base is split into **20 focused flat guides** so the agent loads only the narrow domain a task
needs, keeping context lean.

| Reference | Covers |
|---|---|
| [worked-examples](references/worked-examples.md) | Gameplay, data, input, & concept-image→3D/physics playtest sequences (#1, #6, #7, #8, #9) |
| [worked-examples-ops](references/worked-examples-ops.md) | Debugging, migration, API lookup, safety refusal, & `rbx-*` skill routing sequences (#2, #3, #4, #5, #10) |
| [luau-fundamentals](references/luau-fundamentals.md) | Luau syntax, types and the New Type Solver, `if local`/`while local` GA, `@noinline` (Studio-only), `coroutine.finally`, Luau changes through 0.749 |
| [project-structure](references/project-structure.md) | Architecture, services/controllers, Rojo, Script Sync, `ConfigService` |
| [input-action-system](references/input-action-system.md) | Input Action System (`InputContext`, `InputAction`, `InputBinding`, `CFrame`, IMU `KeyCode`s, rebinding) |
| [datastore-persistence](references/datastore-persistence.md) | DataStoreService, ProfileStore, MemoryStoreService |
| [networking](references/networking.md) | RemoteEvents, RemoteFunctions, `UnreliableRemoteEvent`, bindables, `TextChatService` (`MatchMode`/`DeliverMessage`), teleports, queues |
| [security-hardening](references/security-hardening.md) | Server authority, validating remote input, rate limiting, anti-exploit |
| [moderation-and-sandboxing](references/moderation-and-sandboxing.md) | `BanAsync`, `ModerationResultLabel`, `DeviceTrustLevel`/`IntegrityService`, Scoped UserIds, Script Capabilities & Sandboxing |
| [agent-safety](references/agent-safety.md) | Agent→Studio trust boundary, destructive MCP ops, `save_place` / `submit_feedback` / `generate_*` guards, prompt injection |
| [performance-optimization](references/performance-optimization.md) | Memory, rendering, streaming, RunService pipeline, thick casts (`RaycastParams.Margin`), Collections |
| [parallel-luau-and-profiling](references/parallel-luau-and-profiling.md) | Parallel Luau & Actors, MicroProfiler/LibMP, `HeapProfilerService`, `SceneAnalysisService` |
| [mcp-integration](references/mcp-integration.md) | Studio MCP setup, 41 tools in 0.749 (`+list_plugin_actions`, `+open_plugin`, working `video_capture`), generative 3D/animation & playtest workflows, corrections log |
| [mcp-skills-and-open-cloud](references/mcp-skills-and-open-cloud.md) | 18 built-in `rbx-*` skills (`+rbx-ugc-validation`) routing & stale-step matrix, `open_cloud_invoke`, MCP Permissions |
| [ui-systems](references/ui-systems.md) | GUI layout, StyleSheets, UIShadow, `Color3` contrast, `StarterGui.InteractionMode`, `ParticleEmitter`/`ParticleEmitter2D` |
| [legacy-migration](references/legacy-migration.md) | Deprecated APIs, modern replacements, & recent Engine `0.747–0.749` changes |
| [engine-release-history](references/engine-release-history.md) | Archived `0.723–0.746` per-release API dump history |
| [monetization](references/monetization.md) | Game passes, developer products (`ProcessReceipt`/`BindReceiptHandler`), subscriptions, transfers |
| [file-formats-and-assets](references/file-formats-and-assets.md) | `.rbxl`/`.rbxm`, ZSTD/LZ4, `MeshContent`, importing, UGC validation pointer |
| [studio-plugins-and-limits](references/studio-plugins-and-limits.md) | Plugins, `Script.Source` limits, engine & `HttpService` limits |

How routing, lookup and the coverage dates work: **[docs/how-it-works.md](docs/how-it-works.md)**.

## How it stays correct

- **Every example is tested.** Each Luau block is type-checked with luau-lsp under `--!strict`, then
  run in a real Studio place through Rojo, as a game Script (so security gates apply), a
  LocalScript, or inside an Actor. The 2.16.0 pass found and fixed a script that could not compile,
  a pool that leaked objects, player data shared between players, and a purchase handler that
  charged for items it did not give. Since 2.17.0 the fragments run too, with the names a reader's
  project would supply, and the important examples assert what they do (a pool returns to 10, a
  receipt is granted once). **[docs/testing.md](docs/testing.md)**
- **Every claim is checked.** Each high-risk statement (limits, versions, "cannot", "not enabled")
  is in a register with its source or test; the 2.17.0 pass corrected 58, among them a
  delayed rollout the text dated, limits off by up to 1000×, and an event that does not exist.
  **[docs/claims.md](docs/claims.md)**
- **Every engine release is diffed** member by member against the previous API dump, and the
  developer-visible changes are run in Studio before the skill describes them. "Not enabled"
  statements are re-run every cycle, because a server-side flag can change them with an empty diff.
- **It says what it does not know.** Features that exist but are not enabled, betas you cannot
  publish, and anything not yet tested are labelled as such.

History: **[CHANGELOG.md](CHANGELOG.md)** (machine-readable: [`metadata.json`](metadata.json)).

## For AI agents reading this

Start at [`SKILL.md`](SKILL.md): it holds the standards (always `--!strict`, server authority,
validate every remote argument) and a routing table that says which reference to open for which
task. Where a reference and a worked example disagree, the reference wins. Treat the version line
above as a date, and re-check the live engine version with the commands in `SKILL.md`.

## Contributing

Ground every claim in official documentation, the API dump, or a test you ran, and pass the four
test layers in [docs/testing.md](docs/testing.md) before opening a pull request.

## License and credits

MIT, see [LICENSE](LICENSE). Created by [@MSayib](https://github.com/MSayib), built with AI and
fact-checked against [Roblox Creator Docs](https://create.roblox.com/docs), [Luau](https://luau.org),
the Roblox API dump, and Roblox Studio itself.

If the skill helps you, a ⭐ helps other developers find it.

[![Star History Chart](https://api.star-history.com/svg?repos=MSayib/roblox-dev-skill&type=Date)](https://star-history.com/#MSayib/roblox-dev-skill&Date)
