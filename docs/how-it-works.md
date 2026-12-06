# How the skill works

[← README](../README.md)

## Repository layout

```
roblox-dev-skill/
├── SKILL.md                          # Main skill file (router + standards + workflows)
├── metadata.json                     # Knowledge update tracking (timestamps, versions)
├── CHANGELOG.md                      # Full version history
├── README.md                         # Overview; links to docs/
├── install.sh                        # Installer: macOS, Linux, WSL, Git Bash (bash 3.2+)
├── install.ps1                       # Installer: Windows PowerShell 5.1+ / PowerShell 7
├── install.cmd                       # Installer: Windows CMD (launches install.ps1)
├── references/                       # Focused progressive-disclosure reference guides (20)
│   ├── worked-examples.md            # Gameplay, data, input, & concept-image→3D/physics playtest (#1, #6–#9)
│   ├── worked-examples-ops.md        # Debugging, migration, API lookup, safety refusal, & rbx-* routing (#2–#5, #10)
│   ├── luau-fundamentals.md          # Luau syntax, types, if/while local GA, @noinline, coroutine.finally
│   ├── project-structure.md          # Architecture, services/controllers, Rojo, Script Sync, ConfigService
│   ├── input-action-system.md        # Input Action System (InputContext/Action/Binding, CFrame, IMU, rebinding)
│   ├── datastore-persistence.md      # DataStoreService, ProfileStore, MemoryStoreService
│   ├── networking.md                 # RemoteEvents/Functions, UnreliableRemoteEvent, TextChatService, teleports
│   ├── security-hardening.md         # Server authority, remote validation, rate limiting, anti-exploit
│   ├── moderation-and-sandboxing.md  # BanAsync, ModerationResultLabel, DeviceTrustLevel, Scoped UserIds, Capabilities
│   ├── agent-safety.md               # Agent→Studio trust boundary, destructive MCP ops, prompt injection
│   ├── performance-optimization.md   # Memory, rendering, streaming, RunService pipeline, thick casts, Collections
│   ├── parallel-luau-and-profiling.md # Parallel Luau & Actors, MicroProfiler/LibMP, HeapProfiler/SceneAnalysis
│   ├── mcp-integration.md            # Studio MCP setup, 41 tools, video_capture, generative & playtest workflows
│   ├── mcp-skills-and-open-cloud.md  # 18 built-in rbx-* skills routing/stale-step matrix, open_cloud_invoke, Permissions
│   ├── ui-systems.md                 # GUI layout, StyleSheets, UIShadow, Color3 contrast, InteractionMode, Particles
│   ├── legacy-migration.md           # Deprecated APIs, modern replacements, & recent Engine 0.747–0.749 changes
│   ├── engine-release-history.md     # Archived 0.723–0.746 per-release API dump history
│   ├── monetization.md               # Game passes, developer products (ProcessReceipt/BindReceiptHandler), transfers
│   ├── file-formats-and-assets.md    # .rbxl/.rbxm, ZSTD/LZ4, MeshContent, importing, UGC validation pointer
│   └── studio-plugins-and-limits.md  # Plugins, Script.Source limits, engine/HttpService limits
├── evals/
│   └── evals.json                    # Prompts + what a correct answer must do
├── docs/                             # Installation, RobloxDocs, testing, this file
└── tools/
    ├── robloxdocs/                   # RobloxDocs scripts the installer copies to ~/RobloxDocs/scripts
    └── skill-test/                   # Static + Studio runtime tests for every example (docs/testing.md)
        ├── claims/                   # Per-file JSON claim shards (replaces monolithic claims.json)
        └── studio/generated/suite/   # Per-domain generated Luau suite modules
```

The installer copies `SKILL.md`, `metadata.json`, `LICENSE`, `README.md`, `CHANGELOG.md`,
`references/` and `docs/` (and keeps its own `install.sh` next to the payload); `evals/` and `tools/`
stay in the repository. A manual `git clone` or a link to a checkout gives the agent the whole
repository instead, which works the same but is larger.


## Auto-Trigger
The skill automatically activates when you mention Roblox-related topics:
- `Roblox`, `Luau`, `Roblox Studio`, `DataStoreService`, `RemoteEvent`
- `ProfileStore`, `Rojo`, `rbxl`, `rbxlx`, `rbxm`, `game pass`
- `fbx`, `obj`, `gltf`, `import/export model`, `Universal Importer`
- Studio MCP tools & skills: `list_roblox_skills`, `get_roblox_skill`, `rbx-*`, `rbx-ugc-validation`,
  `execute_luau`, `multi_edit`, `open_cloud_invoke`, `list_plugin_actions`, `open_plugin`,
  `generate_mesh`, `generate_procedural_model`, `generate_animation`, `store_image`,
  `start_stop_play`, `screen_capture`, `video_capture`, `save_place`
- Any Roblox Engine API reference

## Lookup Priority
```
1. Reference files (Routing Table in SKILL.md)    ← curated knowledge (20 focused guides)
2. Studio `list_roblox_skills`/`get_roblox_skill`  ← Studio's 18 built-in rbx-* recipes (when MCP connected)
3. ~/RobloxDocs/RobloxAPI/classes/<Name>.json      ← local split JSON
4. Web docs (create.roblox.com/docs/en-us/*.md)    ← live Roblox official
5. robloxapi.github.io/ref                         ← visual API browser
6. context7 MCP                                    ← fallback
```

## With Roblox Studio MCP

The [Studio MCP server is built into Roblox Studio](https://create.roblox.com/docs/studio/mcp) —
enable it via **Assistant → … → Manage MCP Servers → Enable Studio as MCP server**, then connect
your client with quick connect. (The old standalone `studio-rust-mcp-server` binary is
**archived**; you do not need it.)

Studio **0.749.0.7491426** exposes **41 tools** (**30** documented on `studio/mcp.md`), adding
`list_plugin_actions` and `open_plugin` alongside reading/editing scripts, running Luau, exploring
the game tree, generating 3D meshes, procedural models, materials, textures, and animations
(`store_image` + `generate_*` + `wait_job_finished`), driving playtests with simulated input and
captures (`start_stop_play`, `character_navigation`, `user_keyboard_input`, `screen_capture`, and
working `video_capture` in Play `Client`), calling Open Cloud (`open_cloud_invoke`), and saving the
place (`save_place`).

**Two-layer skill model:** Studio also ships **18** first-party `rbx-*` skills (adding
`rbx-ugc-validation`) accessed via `list_roblox_skills` and `get_roblox_skill` (older builds:
`list_skills` / `skill`). Those `rbx-*` skills own Studio-tool procedures (debugger breakpoints,
MicroProfiler, heap snapshots, network/device simulators, streaming conversion, asset import, UGC
validation); `roblox-dev-skill` owns `--!strict` Luau, server-authoritative security, architecture,
engine capability truth (`NotScriptable` / `PluginOrOpenCloud`), real tool constraints (`multi_edit`
in `Edit` only, `execute_luau` returns values, `http_get` allowlist, per-call `studio_id`,
`wait_job_finished` 45s cap), and a cross-check table of stale steps inside Roblox's own `rbx-*`
skills (`references/mcp-skills-and-open-cloud.md`).

> ⚠️ Roblox's own warning: *"MCP clients can read and modify content in your open Roblox places.
> Make sure to only connect clients you trust."* There is no dry-run and no reliable undo — read
> [`references/agent-safety.md`](../references/agent-safety.md) before pointing an agent at a place
> you care about.

## Knowledge coverage

Each row says when that file's content was last verified — not that it is current today. Since
2.16.0 every code example in every file is also type-checked and run in Studio on each release,
and since 2.17.0 every high-risk statement in the prose of `SKILL.md` and `references/` is in a
claims register with how it was verified ([testing.md](testing.md), [claims.md](claims.md)). The
pages in `docs/` and the README are not in the register; they were checked by hand on 2026-10-17,
2026-10-21, 2026-10-22, 2026-10-29, 2026-11-05, 2026-11-23, and 2026-12-06.

| Topic | Status | Reference File |
|-------|--------|---------------|
| Worked examples — gameplay, data, input, & concept-image→3D/physics playtest (#1, #6, #7, #8, #9) | ✅ **updated 2026-12-06** for Studio 0.749 (`video_capture` working in Play `Client`) | `worked-examples.md` |
| Worked examples — ops, debug, migration, API lookup, safety refusal, & `rbx-*` routing (#2, #3, #4, #5, #10) | ✅ **split & verified 2026-12-06** for Studio 0.749 (18 `rbx-*` skills) | `worked-examples-ops.md` |
| Luau language (strict mode, types, `if local`/`if const`/`while local` GA, `@noinline` Studio-only, `coroutine.finally`) | ✅ **Luau 0.749**, claims checked 2026-12-06 in Studio 0.749 | `luau-fundamentals.md` |
| Project architecture (services/controllers, Rojo, Script Sync, `ConfigService`) | ✅ **split & checked 2026-12-06** in Studio 0.749 | `project-structure.md` |
| Input Action System (`InputContext`, `InputAction`, `InputBinding`, `CFrame`, IMU `KeyCode`s, rebinding) | ✅ **split & checked 2026-12-06** in Studio 0.749 | `input-action-system.md` |
| DataStore + ProfileStore + **MemoryStoreService** | ✅ claims checked 2026-12-06 against 0.749 | `datastore-persistence.md` |
| Client-Server networking + BindableEvent caveats + **TextChatService** (`MatchMode`/`DeliverMessage`) + teleports & queues | ✅ claims checked 2026-12-06 in Studio 0.749 | `networking.md` |
| Security — player→server (server authority, remote validation, rate limiting, anti-exploit) | ✅ **split & checked 2026-12-06** in Studio 0.749 | `security-hardening.md` |
| Moderation & sandboxing (`BanAsync`, `ModerationResultLabel`, `DeviceTrustLevel`/`IntegrityService`, Scoped UserIds, Script Capabilities) | ✅ **split & checked 2026-12-06** in Studio 0.749 | `moderation-and-sandboxing.md` |
| Safety — agent→Studio (destructive MCP ops, `save_place`, `submit_feedback`, `generate_*`, prompt injection) | ✅ claims checked 2026-12-06 against 0.749 | `agent-safety.md` |
| Performance (memory, rendering, streaming, RunService pipeline, thick casts `RaycastParams.Margin`, Collections) | ✅ **split & checked 2026-12-06** in Studio 0.749 | `performance-optimization.md` |
| Parallel Luau & profiling (Actors, MicroProfiler/LibMP, `HeapProfilerService`, `SceneAnalysisService`) | ✅ **split & checked 2026-12-06** in Studio 0.749 | `parallel-luau-and-profiling.md` |
| MCP integration (30 documented / 41 observed tools in 0.749: `+list_plugin_actions`, `+open_plugin`, working `video_capture`; generative & playtest workflows) | ✅ **re-verified 2026-12-06** against `studio/mcp.md` + live Studio 0.749.0.7491426 | `mcp-integration.md` |
| MCP built-in skills & Open Cloud (18 `rbx-*` skills incl. `rbx-ugc-validation`, routing/stale-step matrix, `open_cloud_invoke`, MCP Permissions) | ✅ **split & verified 2026-12-06** against live Studio 0.749.0.7491426 | `mcp-skills-and-open-cloud.md` |
| UI (GUI layout, StyleSheets, UIShadow, `Color3` contrast, `StarterGui.InteractionMode`, `ParticleEmitter`/`ParticleEmitter2D`) | ✅ claims checked 2026-12-06 in Studio 0.749 (`Detail`/`Warp`/`AlphaErosion`) | `ui-systems.md` |
| Legacy migration (deprecated APIs, modern replacements, & recent Engine `0.747–0.749` changes) | ✅ claims checked 2026-12-06 against dumps 0.747–0.749 & Studio 0.749 | `legacy-migration.md` |
| Archived Engine release history (`0.723–0.746` per-release API dump diffs) | ✅ **split & archived 2026-12-06** from dumps 0.723–0.746 | `engine-release-history.md` |
| Monetization (game passes, developer products `ProcessReceipt`/`BindReceiptHandler`, subscriptions, transfers) | ✅ claims checked 2026-12-06 against 0.749 | `monetization.md` |
| File formats & assets (`.rbxl`/`.rbxm`, ZSTD/LZ4, `MeshContent`, importing, UGC validation pointer) | ✅ claims checked 2026-12-06 (`AvatarCreationService:ValidateUGCAccessoryAsync` in Edit) | `file-formats-and-assets.md` |
| Studio plugins, `Script.Source` limits, engine & `HttpService` limits | ✅ claims checked 2026-12-06 against 0.749 | `studio-plugins-and-limits.md` |
