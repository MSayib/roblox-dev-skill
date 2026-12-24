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
│   ├── mcp-integration.md            # Studio MCP setup, 50 tools, video_capture, generative & playtest workflows
│   ├── mcp-skills-and-open-cloud.md  # 21 built-in rbx-* skills routing/stale-step matrix, open_cloud_invoke, Permissions
│   ├── ui-systems.md                 # GUI layout, StyleSheets, UIShadow, Color3 contrast, InteractionMode, Particles
│   ├── legacy-migration.md           # Deprecated APIs, modern replacements, & recent Engine 0.747–0.751 changes
│   ├── engine-release-history.md     # Archived 0.723–0.746 per-release API dump history
│   ├── monetization.md               # Game passes, developer products (ProcessReceipt/BindReceiptHandler), transfers
│   ├── file-formats-and-assets.md    # .rbxl/.rbxm, ZSTD/LZ4, MeshContent, importing, UGC validation pointer
│   └── studio-plugins-and-limits.md  # Plugins, Script.Source limits, engine/HttpService limits
├── examples/solar-wake/              # Playable Rojo sample and recorded GIF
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
`references/` and `docs/` (and keeps its own `install.sh` next to the payload); `examples/`, `evals/` and `tools/`
stay in the repository. A manual `git clone` or a link to a checkout gives the agent the whole
repository instead, which works the same but is larger.


## Auto-Trigger
Agents can select the skill for prompts like these. Actual routing depends on the host.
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
2. Studio `list_roblox_skills`/`get_roblox_skill`  ← Studio's 21 built-in rbx-* recipes (when MCP connected)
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

The [December verification](verification-0.751.md) observed 50 tools and 21 Studio skills.
Check the target and mode, load the matching first-party skill and call `get_best_practices`
before building. Review [agent safety](../references/agent-safety.md) before editing.
The [routing matrix](../references/mcp-skills-and-open-cloud.md) pairs Studio procedures with
the local guides. The [claims register](claims.md) dates each checked claim individually.
