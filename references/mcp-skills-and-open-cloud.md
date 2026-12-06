# Studio Built-in Skills (`rbx-*`) & Open Cloud MCP Reference

> **Primary sources (re-verified 2026-12-06, Studio 0.749.0.7491426):**
> Live `list_roblox_skills` / `get_roblox_skill` output in Studio `0.749.0.7491426`, and
> https://create.roblox.com/docs/studio/mcp-open-cloud for Open Cloud (`open_cloud_invoke`) and
> MCP Permissions.

> **Companion reference:** For MCP setup, `studio_id` / `datamodel_type` conventions, the full
> 41-tool Studio MCP reference, and Workflows #1–#7, see [mcp-integration.md](mcp-integration.md).
> For the Agent → Studio trust boundary, see [agent-safety.md](agent-safety.md).

## Table of Contents

1. [Ownership Split: `rbx-*` vs `roblox-dev-skill`](#ownership-split-rbx--vs-roblox-dev-skill)
2. [18 Built-in `rbx-*` Skills Routing & Stale-Step Matrix](#18-built-in-rbx--skills-routing--stale-step-matrix)
3. [New in Studio 0.749: `rbx-ugc-validation`](#new-in-studio-0749-rbx-ugc-validation)
4. [Re-verified Stale-Step Caveats (Studio 0.749)](#re-verified-stale-step-caveats-studio-0749)
5. [Open Cloud (`open_cloud_invoke`) & MCP Permissions](#open-cloud-open_cloud_invoke--mcp-permissions)

---

## Ownership Split: `rbx-*` vs `roblox-dev-skill`

Studio **0.749.0.7491426** exposes **18** first-party skills via `list_roblox_skills` /
`get_roblox_skill` (up from 17 in Studio 0.748 with the addition of `rbx-ugc-validation`). Use
both layers together with a clear ownership split:

- **`rbx-*` owns:** Studio MCP execution procedures — debugger breakpoints, MicroProfiler/LibMP,
  heap snapshots, `SceneAnalysisService`, Network/Device Simulator, Streaming conversion,
  `ConfigService`, Analytics, UnitTest, `ProcessReceipt` audit, Open Cloud/Permissions, Blender/FBX
  import, UGC pre-upload validation & non-destructive fixing, Docs search, and custom skill CRUD.
- **`roblox-dev-skill` owns:** `--!strict` Luau semantics, server-authoritative security,
  DataStore/ProfileStore persistence, UI/monetization architecture, `NotScriptable` /
  `PluginOrOpenCloud` / docs-ahead engine truth, agent→Studio safety, and **verifying stale steps
  inside `rbx-*`**.

---

## 18 Built-in `rbx-*` Skills Routing & Stale-Step Matrix

**Read them, then check them: first-party does not mean current.** Re-verified in Studio
**0.749.0.7491426** (`2026-12-06`): multiple large `rbx-*` skills still name the old `skill` tool
instead of `get_roblox_skill`, `rbx-device-simulator-lua` and `rbx-network-simulator` still call
phantom `set_active_studio`, `rbx-create-skill` and `rbx-input-action-system` still call phantom
`ask_questions`, and previously observed behavioral errors remain unfixed:

| Built-in `rbx-*` skill | When to load via `get_roblox_skill` | Paired `roblox-dev-skill` ref | Stale steps / caveats re-verified in Studio 0.749 |
|---|---|---|---|
| `rbx-configs-experimentation` | Live values without restart via `ConfigService`, feature flags, A/B tests | `project-structure.md` | Clean (0 stale MCP tool names) |
| `rbx-convert-to-streaming` | Convert a non-streaming place to `StreamingEnabled` or fix streaming bugs | `project-structure.md`, `performance-optimization.md` | Uses old `skill` (6×); references `Workspace.ModelStreamingBehavior` (`NotScriptable`) and `Model:SetPrimaryPartCFrame` (marked deprecated in its own migration list) |
| `rbx-create-skill` | Create, edit, update, or rename a custom user skill | `mcp-integration.md`, `agent-safety.md` | Still references phantom `ask_questions` tool in 0.749 — ask the user directly |
| `rbx-debug` | Breakpoints and thread inspection via `ScriptDebuggerService` | `mcp-integration.md`, `luau-fundamentals.md` | Clean; `ScriptDebuggerService` is `PluginSecurity` (`execute_luau` only) |
| `rbx-device-simulator-lua` | Test UI across device sizes and orientations | `ui-systems.md` | Still uses phantom `set_active_studio` & old `skill` in 0.749; still falsely claims `execute_luau` cannot access `PlayerGui`, `LocalPlayer`, or `AbsolutePosition`/`AbsoluteSize` during Play — works in `datamodel_type: "Client"` |
| `rbx-docs-search` | Look up current Engine API, creator guides, or Cloud API via `http_get` | `mcp-integration.md` | Clean; `http_get` requires allowlisted host + `.md` or `llms.txt` |
| `rbx-import-asset` | Import a Blender/Maya/FBX/glTF model via Open Cloud upload | `file-formats-and-assets.md`, `mcp-skills-and-open-cloud.md` | Uses old `skill`; requires user-approved upload directory in MCP Permissions |
| `rbx-input-action-system` | Any input or controls work (keyboard, mouse, gamepad, touch) via IAS | `input-action-system.md`, `ui-systems.md` | Uses old `skill` & phantom `ask_questions`; notes `StarterGui` is template-only & `Workspace.PlayerScriptsUseInputActionSystem` is `RobloxScriptSecurity` |
| `rbx-instrument-analytics` | Audit and add `AnalyticsService` economy, funnel, and custom events | `monetization.md`, `security-hardening.md` | Uses old `skill`; uses shorthand `Enum.AnalyticsCustomFieldKeys.CustomField0X.Name` (dump has `CustomField01`–`03`) |
| `rbx-luau-heap-profiling` | Profile Luau heap memory and debug memory leaks | `parallel-luau-and-profiling.md`, `performance-optimization.md` | Does not warn that `HeapProfilerService:ServerRequestDataAsync()` hangs (`Request timeout`) in `Edit`; run in Play `Server` |
| `rbx-network-simulator` | Simulate latency, packet loss, 3G/4G; measure lag/desync | `networking.md`, `performance-optimization.md` | Still uses phantom `set_active_studio` & old `skill` in 0.749; `settings().Network` persists across restarts & clamps silently (`InboundNetworkLossPercent=200` → `0.5`, `InboundNetworkMinDelayMs=5000` → `500`) — record and restore (`0`) |
| `rbx-open-cloud-usage` | Manage dev products, passes, assets, settings with `open_cloud_invoke` | `mcp-skills-and-open-cloud.md`, `monetization.md` | Clean; check `rbx-permissions` first |
| `rbx-perf-profiling` | MicroProfiler CPU/GPU bottlenecks, frame spikes, subsystem memory | `parallel-luau-and-profiling.md`, `performance-optimization.md` | Clean (0 stale MCP tool names) |
| `rbx-permissions` | Open Cloud scopes, 403s, HTTP allowlist, DataStore/MemoryStore access | `mcp-skills-and-open-cloud.md`, `agent-safety.md` | Clean; never work around refusals |
| `rbx-process-receipt-misuse` | Audit Developer Product `ProcessReceipt` handling | `monetization.md`, `datastore-persistence.md` | Uses old `skill`; omits `MarketplaceService:BindReceiptHandler` |
| `rbx-scene-analysis` | `SceneAnalysisService` rendering, memory, instance counts, leaks | `parallel-luau-and-profiling.md`, `performance-optimization.md` | Uses old `skill`; still falsely says `SceneAnalysisService` fails in `Edit` in 0.749 — all 7 methods return tables in `Edit` (`GetCollisionGeometryMemoryAsync()` works in `Edit`/`Server`/`Client`/`Actor`) |
| `rbx-ugc-validation` | **NEW in 0.749:** Pre-upload UGC validation (`/validate-ugc`) and non-destructive fixing (`/fix-ugc`) for accessories, body parts, and full bodies | `file-formats-and-assets.md`, `agent-safety.md` | Never edits originals (`/fix-ugc` writes `<Name>_fixed` copy), never uploads/publishes; cannot validate makeup, emotes, animations, or classic shirts/pants |
| `rbx-unit-test` | Write, run, and debug Luau unit tests for `ModuleScript`s | `luau-fundamentals.md`, `worked-examples-ops.md` | Clean (0 stale MCP tool names) |

---

## New in Studio 0.749: `rbx-ugc-validation`

Added in Studio `0.749.0.7491426` (verified `2026-12-06`). Load via
`get_roblox_skill("rbx-ugc-validation")` before validating or repairing UGC assets in a place.

- **Two explicit modes:**
  - `/validate-ugc` — **report-only**: runs validation and summarizes failures without modifying
    any instance.
  - `/fix-ugc` — **non-destructive**: duplicates the source asset into a **`<Name>_fixed`** copy
    and edits only that copy. **Never edits the original asset, and never uploads or publishes.**
- **Engine APIs used (in `Edit` datamodel):**
  - `AvatarCreationService:ValidateUGCAccessoryAsync` — measured **`3.76 s`** live in Studio
    `0.749.0.7491426`.
  - `AvatarCreationService:ValidateUGCBodyPartAsync`
  - `AvatarCreationService:ValidateUGCFullBodyAsync` — takes roughly **~25 s** for a full body.
  - Supplemented by manual Body checks (`BodyColors`, `Humanoid`, and scale `NumberValue`s).
- **Out of scope (cannot validate):** makeup, emotes, animations, and classic shirts/pants.

---

## Re-verified Stale-Step Caveats (Studio 0.749)

When executing instructions loaded from any `rbx-*` skill in Studio `0.749.0.7491426`, apply these
patches before running tool calls:

1. **Tool name renames & phantoms:**
   - Replace phantom `set_active_studio` (`rbx-device-simulator-lua`, `rbx-network-simulator`) with
     an explicit `studio_id` argument on every tool call (from `list_roblox_studios`).
   - Replace old `skill` calls with `get_roblox_skill` (unless on an older 0.745–0.746 host).
   - Replace phantom `ask_questions` (`rbx-create-skill`, `rbx-input-action-system`) by asking the
     user directly in plain text.
2. **`rbx-device-simulator-lua` `PlayerGui` misconception:**
   - The skill still claims `execute_luau` cannot read `LocalPlayer`, `PlayerGui`,
     `AbsolutePosition`, or `AbsoluteSize` during Play. In reality, `execute_luau` with
     `datamodel_type: "Client"` reads all of them cleanly during Play.
3. **`rbx-scene-analysis` `Edit` mode misconception:**
   - The skill still says `SceneAnalysisService` does not work in `Edit` mode. All 7 methods return
     tables in `Edit` — no need to start a playtest when static counts suffice.
4. **`rbx-network-simulator` persistent Studio state:**
   - Drives `settings().Network` from `execute_luau` (game Scripts fail with
     `lacking capability Plugin`). Its values **persist on the machine across Studio restarts**,
     and writes clamp silently (`InboundNetworkLossPercent = 200` → `0.5`,
     `InboundNetworkMinDelayMs = 5000` → `500`), so always record the starting values and restore
     them (`0`) when finished.
5. **`rbx-luau-heap-profiling` `Edit` timeout:**
   - `HeapProfilerService:ServerRequestDataAsync()` hangs until `Request timeout` in `Edit`; run it
     in Play `Server` instead.

---

## Open Cloud (`open_cloud_invoke`) & MCP Permissions

`open_cloud_invoke` (first seen 2026-11-07; docs page 2026-11-05) calls a path under
`https://apis.roblox.com`. **There is no API key:** Studio requests a short-lived token for each
call, limited to what the user enabled. Pass `method`, `endpoint` (a path), and optionally `body`
(a JSON string), `scopes` and `files`. Read `get_roblox_skill("rbx-permissions")` and
`get_roblox_skill("rbx-open-cloud-usage")` first; `http_get` on
`https://create.roblox.com/docs/cloud/llms.txt` finds the endpoints.

### Permission Model (Official Docs)

- The user sets permissions in **Assistant Settings → MCP Permissions**, or **MCP** in Studio's
  bottom-right corner. They are **per game and per person**, saved to the Roblox account, so an
  unpublished local place cannot use them. Levels: **Safe**, **Balanced** (the default),
  **Full access**, and **Custom**. The client cannot change them.
- The same settings gate `execute_luau`: `DataStoreService` and `MemoryStoreService` need the
  **Save & load data** scopes (and **Enable Studio Access to API Services** in Game Settings), and
  `HttpService` needs **Connect to the internet** plus each domain on its allow list.
- **Use `DataStoreService` and `MemoryStoreService` through `execute_luau`, not Open Cloud.**
- **Uploads create permanent assets** owned by the game's owner. Open Cloud cannot archive or
  delete them; only the Creator Dashboard can. Files must be in a folder the user approved. To
  bring a model in from Blender or another tool, follow `get_roblox_skill("rbx-import-asset")`:
  the importer changes scale, rotation, colours and anchoring, so it records what to expect before
  uploading.
- **Cannot be granted to MCP at all:** badge scopes, `universe-datastores.control:*`,
  `universe-datastores.objects:create`, analytics alerts, and every `legacy-*` scope.

### Measured `open_cloud_invoke` Behavior

Measured 2026-11-07 on a published test place, with read-only calls (no write was sent):

| Call | Result |
|---|---|
| `GET /cloud/v2/universes/<id>` with `scopes: ["universe:read"]`, or with no `scopes` | `200`, with the universe's settings |
| Same, `scopes: ["universe:reed"]` (a typo) | `Could not acquire an Open Cloud access token: Scope 'universe:reed' has not been granted…`. **A misspelled scope reads exactly like a disabled one** |
| Same, `scopes: ["legacy-universe.badge:read"]` | The same error: an ungrantable scope looks disabled too |
| `endpoint: "https://apis.roblox.com/…"` | `endpoint must be a path starting with /, such as /cloud/v2/universes/123` |
| `GET /cloud/v2/universes/<id>/data-stores` with `scopes: ["universe-datastores.objects:read"]` | `403 Forbidden`, `Scope not authorized`. The scope probe passes and the call still fails, while the tool's text suggests asking for a grant: this listing needs `universe-datastores.control:*`, which cannot be granted |
| A `files` path outside an approved folder | Refused before any request: `… is not inside a directory approved for uploads. Ask the creator to add the file's directory…` |
| `GET` on `/cloud/v2/universes/<id>/places/<id>`, `/cloud/v2/universes/<id>/user-restrictions`, `/developer-products/v2/universes/<id>/developer-products/creator`, `/game-passes/v1/universes/<id>/game-passes/creator`, `/cloud/v2/users/<id>`, `/assets/v1/assets/<id>` | `200` with the matching scope, so these accept the MCP token for reads |

**To check a grant,** send a harmless `GET` that names one scope, as above: per `rbx-permissions`,
a missing scope fails before anything is sent, so this is safe even for a write scope. Probe one at
a time, because it stops at the first missing one. `200` proves the scope is on, not that an
endpoint accepts the token: a `403` with the scope on means that endpoint refuses MCP, so use a
Studio tool or the Creator Dashboard instead of asking the user again.

**Your host has its own gate.** In Claude Code on 2026-11-07, the permission classifier refused
probes naming `asset:write`, `universe-datastores.objects:update`,
`universe.user-restriction:write` and `universe.place.luau-execution-session:write`, before they
reached Studio, so those four were not measured. Report a refusal like that to the user; do not
route around it.

### What `execute_luau` Does Under the Same Gates

Measured 2026-11-07, `Edit`, `HttpEnabled = true`:

| Call | Result |
|---|---|
| `HttpService:GetAsync` / `RequestAsync` to a domain not on the list | `HttpService request denied: domain example.com is not in the Assistant HTTP allowlist` |
| `DataStoreService:GetDataStore(…):GetAsync(…)`, and `MemoryStoreService:GetSortedMap(…):GetAsync(…)` | Returned `nil` (scopes granted). **`Edit` reaches the live stores; a playtest is not required** |
| `MessagingService:PublishAsync` | `MessagingService can only be executed by game server`: there is no Studio route |

The docs list the other errors: `502 … Access forbidden` (the matching **Save & load data** scope
is off), `Studio access to APIs is not allowed` (the game setting), `InternalError` from a memory
store (its scopes are off), and `lacking capability <capability>` (only `Network` can be granted).

### Never Work Around a Refusal

`rbx-permissions` is explicit: do not start a playtest or run game code to do what MCP blocked, do
not try other endpoints or domains for the same effect, and do not copy a file into an approved
folder. If the user declines, accept it. Using a Studio tool after an endpoint refuses a *granted*
scope is fine, because nobody blocked it. `universe:write`, `developer-product:write`,
`game-pass:write`, `ad.campaign:write`, the ban and notification scopes, and the secret and
cloud-Luau scopes are the ones `rbx-permissions` says never to bundle into a general request: name
each and get a clear yes.
