# Legacy Pattern Migration Guide

> Identify and migrate deprecated Roblox patterns to modern replacements.
> Includes detection strategies, migration checklists, and when NOT to migrate.

## Table of Contents
1. [Migration Reference Table](#migration-reference-table)
2. [Detailed Migration Guides](#detailed-migration-guides)
3. [Detecting Legacy Patterns](#detecting-legacy-patterns)
4. [Incremental Migration Strategy](#incremental-migration-strategy)
5. [Migration Checklist](#migration-checklist)
6. [When NOT to Migrate](#when-not-to-migrate)
7. [2026 API Deprecations & Breaking Changes](#2026-api-deprecations--breaking-changes)
8. [Scoped User Identifiers](#scoped-user-identifiers-opt-in-testing-rollout-delayed)
9. [Detection Commands (Updated 2026)](#detection-commands-updated-2026)

> For older per-release API dump diffs (**0.737 through 0.746**), see [`engine-release-history.md`](engine-release-history.md).

---

## Migration Reference Table

| Legacy Pattern | Modern Replacement | Drop-in? | Notes |
|---|---|---|---|
| `spawn(func)` | `task.spawn(func)` | ✅ Yes | Runs immediately, no throttling |
| `delay(n, func)` | `task.delay(n, func)` | ✅ Yes | More accurate timing |
| `wait(n)` | `task.wait(n)` | ✅ Yes | Returns actual elapsed time |
| `DataStore2` (community) | `ProfileStore` (community) | ❌ No | Requires data migration strategy |
| `DataStoreService` (raw) | `ProfileStore` wrapper | ❌ No | Adds session locking, auto-save |
| camelCase API aliases | PascalCase methods | ✅ Yes | `.findFirstChild()` → `.FindFirstChild()` |
| Legacy game pass / developer product web endpoints | Open Cloud (management), `MarketplaceService` (in-game purchases) | ⚠️ Mostly | See *2026 API Deprecations* below |
| Old Type Solver | New Type Solver (GA 2025-11-20) | Auto for nonstrict / nocheck; **opt-in for strict** | A place with `--!strict` scripts stays on the old solver until **`Workspace.UseNewLuauTypeSolver`** is set in the Properties window (`NotScriptable`); see `luau-fundamentals.md` |
| `Instance.new` + parent first | Set `Parent` **last** | ✅ Yes | Avoids redundant replication/events |
| `RunService.Stepped` | `RunService.PreSimulation` | Same behavior, clearer name | `Stepped` is not deprecated (official reference); either works |
| `RunService.Heartbeat` | `RunService.PostSimulation` | Same behavior, clearer name | `Heartbeat` is not deprecated (official reference); either works |
| `RunService.RenderStepped` | `RunService.PreRender` | Same behavior, clearer name | `RenderStepped` is not deprecated (official reference); either works |
| `LocalizationService:GetTranslatorForPlayer()` | `:GetTranslatorForPlayerAsync()` | ⚠️ Mostly | Deprecated in engine **0.740**. The async form **yields** — wrap it or call it off the critical path |
| `Player:LoadCharacterBlocking()` | `Player:LoadCharacterAsync()` | — | Newly **Deprecated** in engine **0.749** (`LocalUserSecurity` — not callable by game code; use `Player:LoadCharacterAsync()` on the server) |
| `SocialService` Call Invite / Phone Book APIs (`PromptPhoneBook`, `CanSendCallInviteAsync`, `CallInviteStateChanged`, `PhoneBookPromptClosed`, `OnCallInviteInvoked`) | Remove usage | ❌ No | Newly **Deprecated** in engine **0.749** following the July 15, 2026 Roblox Connect sunset |
| `CallingService:CreateCall()` | `:CreateCallAsync()` | — | Renamed in 0.739 and now yields — but **both are `RobloxScriptSecurity`**, as is every `CallingService` member since the class appeared in 0.737, so no game script could ever call either and there is nothing to migrate. The Roblox Connect calling APIs were sunset July 15, 2026 |

---

## Detailed Migration Guides

### 1. Task Library (`spawn` / `delay` / `wait`)

The globals use a legacy scheduler with throttling. The `task` library is the
standard replacement (available since 2021).

```luau
--@skilltest: legacy
-- ❌ Legacy: throttled scheduler, deprecated globals
spawn(function()
    wait(2)
    print("Hello")
end)

delay(5, function()
    print("Delayed")
end)
```

```luau
--!strict
-- ✅ Modern: the task library
task.spawn(function()
    task.wait(2)
    print("Hello")
end)

task.delay(5, function()
    print("Delayed")
end)
```

**Full `task` API:** `task.spawn`, `task.defer`, `task.delay`, `task.wait`,
`task.cancel`, `task.synchronize`, `task.desynchronize`.

Key improvement — `task.wait()` returns actual elapsed time:
```luau
local elapsed = task.wait(1) -- e.g. 1.0003
```

### 2. Instance Parenting Order

Setting `Parent` triggers replication and `ChildAdded`. Set it **last**.

```luau
-- ❌ Legacy (parent first): every property set after this replicates separately
local part = Instance.new("Part")
part.Parent = workspace
part.Size = Vector3.new(4, 1, 4)
part.Anchored = true
```

```luau
--!strict
-- ✅ Modern (parent last): configure, then parent once
local part = Instance.new("Part")
part.Size = Vector3.new(4, 1, 4)
part.Anchored = true
part.Parent = workspace
```

### 3. camelCase → PascalCase API Methods

Both casings work, but PascalCase is the documented standard.

| Legacy (camelCase) | Modern (PascalCase) |
|---|---|
| `findFirstChild` | `FindFirstChild` |
| `getChildren` | `GetChildren` |
| `isA` | `IsA` |
| `clone` | `Clone` |
| `destroy` | `Destroy` |
| `getDescendants` | `GetDescendants` |
| `waitForChild` | `WaitForChild` |

### 4. DataStore2 → ProfileStore

`ProfileStore` (by loleris) provides session locking and better data safety.
**Migration requires a data conversion strategy:**

```luau
--!strict
--@skilltest: requires ProfileStore
-- Conceptual migration loader (server-side)
local ServerStorage = game:GetService("ServerStorage")
local Players = game:GetService("Players")
local ProfileStore = require(ServerStorage:WaitForChild("ProfileStore") :: ModuleScript)
local DataStoreService = game:GetService("DataStoreService")
local legacyStore = DataStoreService:GetDataStore("PlayerData")

type PlayerData = { Coins: number, Inventory: { string }, Migrated: boolean }
local DEFAULT_DATA: PlayerData = { Coins = 0, Inventory = {}, Migrated = false }
local playerStore = ProfileStore.New("PlayerProfiles", DEFAULT_DATA)

local function loadPlayer(player: Player)
    local profile = playerStore:StartSessionAsync(`Player_{player.UserId}`, {
        -- Cancel is a FUNCTION ProfileStore polls, returning true once the session is no longer
        -- needed (official signature: Cancel: fn() -> (boolean)?). Passing a signal such as
        -- player.AncestryChanged is wrong.
        Cancel = function()
            return player:IsDescendantOf(Players) == false
        end,
    })
    if not profile then
        player:Kick("Data failed to load. Please rejoin.")
        return
    end
    -- Migrate legacy data if not yet migrated
    if not profile.Data.Migrated then
        local success, legacyData = pcall(function()
            return legacyStore:GetAsync(`Player_{player.UserId}`)
        end)
        if success and legacyData then
            profile.Data.Coins = legacyData.Coins or 0
            profile.Data.Inventory = legacyData.Inventory or {}
        end
        profile.Data.Migrated = true
    end
end
```

### 5. Legacy GamePass APIs

Use `MarketplaceService` for all GamePass operations:

```luau
local MarketplaceService = game:GetService("MarketplaceService")
local GAME_PASS_ID = 12345678

local function playerOwnsPass(player: Player): boolean
    local success, owns = pcall(function()
        return MarketplaceService:UserOwnsGamePassAsync(player.UserId, GAME_PASS_ID)
    end)
    return success and owns
end

MarketplaceService.PromptGamePassPurchaseFinished:Connect(
    function(player: Player, passId: number, wasPurchased: boolean)
        if wasPurchased and passId == GAME_PASS_ID then
            -- Grant benefit
        end
    end
)
```

### 6. New Type Solver (GA November 2025)

On by default for nonstrict and nocheck scripts since general release (2025-11-20); a place with
`--!strict` scripts stays on the old solver until you set `Workspace.UseNewLuauTypeSolver` in the
Properties window (`NotScriptable`; details in `luau-fundamentals.md`). Once on, it infers more and checks
`--!strict` harder, so some previously-passing code may now error:

```luau
--!strict
-- Passes the old solver; the new one reports "Cannot iterate over a table without indexer"
-- (both checked with luau-lsp 1.69):
--   local prices = { Sword = 100, Shield = 50 }
--   for name, price in prices do ... end

-- ✅ Fix: give the table an indexer type
local prices: { [string]: number } = { Sword = 100, Shield = 50 }
for name, price in prices do
    print(name, price)
end
```

---

## Detecting Legacy Patterns

Use `script_grep` (Roblox Studio MCP) to scan your codebase:

```text
script_grep("spawn(")           -- legacy spawn
script_grep("wait(")            -- legacy wait (watch for task.wait false positives)
script_grep("delay(")           -- legacy delay
script_grep("findFirstChild")   -- camelCase API
script_grep("DataStore2")       -- legacy data module
```

**Note:** `wait(` also matches `task.wait(`. Use `script_read` to confirm each
result is the global `wait`. For local scripts, regex: `\bwait\s*\((?!.*task\.)`

---

## Incremental Migration Strategy

### Phase 1 — Audit
Run `script_grep` for each pattern. Categorize by risk: **low** (task swaps),
**medium** (API renames), **high** (data store migration).

### Phase 2 — Low-Risk (drop-in replacements)
`spawn` → `task.spawn`, `delay` → `task.delay`, `wait` → `task.wait`,
camelCase → PascalCase. Use `multi_edit` to batch-replace. Playtest after.

### Phase 3 — Medium-Risk
Reorder `Instance.new` to parent last. Update GamePass APIs. Requires reading
surrounding code.

### Phase 4 — High-Risk
DataStore2 → ProfileStore. **Test in a staging place first.** Deploy with a
feature flag. Keep legacy read path for at least two weeks.

---

## Migration Checklist

- [ ] Scan for `spawn(` → replace with `task.spawn(`
- [ ] Scan for `delay(` → replace with `task.delay(`
- [ ] Scan for bare `wait(` → replace with `task.wait(`
- [ ] Scan for camelCase API calls → replace with PascalCase
- [ ] Verify `Instance.new` calls set `Parent` last
- [ ] Confirm `--!strict` passes under new type solver
- [ ] Check GamePass APIs against current `MarketplaceService` docs
- [ ] If using DataStore2: plan and test data migration separately
- [ ] Playtest affected features end-to-end
- [ ] Review `get_console_output` for deprecation warnings

---

## When NOT to Migrate

**Stable production code** — If it's been running without issues for months, the
regression risk may outweigh modernization benefits. Legacy `spawn`/`wait`/`delay`
are deprecated, not removed.

**Pre-release crunch** — Don't refactor during a launch window.

**Community modules you don't own** — Don't fork to modernize. Wait for upstream.

**Data store migration without a rollback plan** — Never migrate player data
without: (1) a tested rollback path, (2) a staging environment, (3) partial
failure recovery. Data loss is irreversible.

### Risk Assessment Matrix

| Factor | Low Risk (migrate now) | High Risk (defer) |
|---|---|---|
| Change type | Drop-in replacement | Behavioral change |
| Test coverage | Automated tests exist | Manual testing only |
| Data involved | No persistent data | Player save data |
| User impact | Internal tooling | Live game with players |
| Rollback ease | Git revert | Data migration rollback |

---

## 2026 API Deprecations & Breaking Changes

### April 2026

| Change | Date | Action Required |
|--------|------|-----------------|
| DataStore limits changed to experience-level | April 9 | Monitor via Creator Hub dashboard |
| `economy.roblox.com/v1/purchases/products/{productId}` **REMOVED** (legacy purchase flow) | April 10 | Sell in-experience with `MarketplaceService` purchase prompts (staff post, *Official List of Deprecated Web Endpoints* #118) |
| Legacy game pass / developer product **management** web endpoints deprecated | April 23 | Use the Open Cloud game pass and developer product APIs (same list, #119). Read the path, not the prefix: the Open Cloud API itself lives at `/game-passes/v1/universes/{universeId}/game-passes` and `/developer-products/v2/universes/{universeId}/developer-products` (`openapi.json`, marked BETA; their `GET …/creator` answered `200` through `open_cloud_invoke`, 2026-11-07) |

### May 2026

| Change | Date | Action Required |
|--------|------|-----------------|
| Publishing requirement: a one-time, **refundable** 1,000 Robux fee per game, as an alternative to a Plus/Premium subscription, to publish to all ages (rollout began May 19) | May 19 | Budget for new game launches |
| **Cross-game sales DISABLED** | May 29 | Use Transfers API for donations. See `references/monetization.md` |

### June 2026

| Change | Date | Action Required |
|--------|------|-----------------|
| `Accoutrement` members removed: `ServerEquipAccoutrement` (0.725), `ServerUnequipAccoutrement` and `BackendAccoutrementState` (0.726; the property is back in 0.729) | Mid-June (0.725–0.726) | Nothing to migrate: they were `RobloxSecurity` + `Hidden` or `NotScriptable`, never usable from game code |
| `AdService` / `AdGui` internal signals removed (`ServeAdSignal`, `ReportImpressionSignal`, `rewardedVideoAd*`, `AdGui.AdEvent`, …) | Mid-June (0.726) | Nothing to migrate: every one was `RobloxSecurity` + `Hidden` |
| Input Action System (IAS) full release | June 11 | `Workspace.PlayerScriptsUseInputActionSystem` — a Studio Properties-window setting. No script (MCP `execute_luau` included) can read or set it: it was `NotScriptable` until 0.742, and since 0.743 it is `RobloxScriptSecurity` ("lacking capability RobloxScript", Studio 0.743). See `references/input-action-system.md` |
| Roblox Connect calling APIs **SUNSET** | **July 15** | Remove usage before deadline (`SocialService` Call Invite / Phone Book APIs tagged `Deprecated` in 0.749) |

### December 2026 — engine 0.751

Compared 0.749.0.7491426 directly with 0.751.0.7511598 on 2026-12-24.
The [test record](../docs/verification-0.751.md) distinguishes member lookup from calls.

- **Player readiness.** On the server, check `Player.Presence` against `Enum.PlayerPresence.Connected` before starting gameplay. Recheck on change if still loading. This does not guarantee a character or streamed assets. Studio returned Connected in Play. See [Player](https://create.roblox.com/docs/reference/engine/classes/Player#Presence).
- **Serialization.** `SerializationService:SerializeValue` and `SerializationService:DeserializeValue` round-tripped a table in Binary. Json failed in both directions and Luau encoding failed as unimplemented. A working Binary codec does not imply support for every format.
- **Authoring.** Edit returned tables for `GeometryService:NegateAsync` and `GeometryService:SeparateAsync`. Game scripts lacked PluginOrOpenCloud. The same split applied to reading and writing `StarterGui.VirtualCursorMode` and the layered clothing getters and setters on StarterPlayer.
- **Rendering.** Both audio emitter and listener returned their parent part's transform from `GetWorldCFrame()`. Unparented, each returned nil. Atmosphere start distance read back as set. The camera still read Perspective and size 35 after requesting Orthographic and 43. Verify readback before relying on projection changes.
- **Navigation.** NavigationService returned nil. The generator, link, modifier and mesh configuration constructors required InternalTest. Use the existing pathfinding workflow until the target supports them.
- **Migration (dump).** Replace deprecated `BadgeService:CheckUserBadgesAsync` with `BadgeService:GetUserBadgesAsync` after checking its result contract. The latter resolved as a function. No badge request was made. Blob disappeared. The four RunService simulation and animation bind methods now list a priority parameter defaulting to 2000. Parallel registration succeeded only under an Actor.

### December 2026 — engine 0.749 (`0.749.0.7491426`, ingested 2026-12-06)

Derived by diffing the **0.748.0.7481526 and 0.749.0.7491426 Full API Dumps locally** (`8,915,032` B dump). **968 classes (+8), 667 enums (+3), 273 class files named `*Service` (354 tagged `Service`), 48 deprecated classes (585 deprecated members).** Luau **0.749** (`2026-12-04`) — notably **`if local` / `if const` and `while local` graduated to GA across all 6 apps**, see `luau-fundamentals.md`. Every row marked *(Studio)* was run in Studio `0.749.0.7491426` across `Script` (Server), `LocalScript` (Client), `Actor` (Parallel), and MCP `execute_luau` (Plugin), and all probe scripts were removed afterwards.

**Unlocked & usable in Studio 0.749 (tested across Plugin, Server, Client, and Actor):**

| Change | Result *(Studio 0.749.0.7491426)* |
|---|---|
| **`AnimationPlayer`** (14/15 members flipped `RobloxScriptSecurity` → `None`; defaults flipped `AutoPlay = true`, `Loop = true`) | **`Instance.new("AnimationPlayer")` works** across Plugin, Server, Client, and Actor; `Play()` and `Stop()` work. **Caveat:** `AnimationPlayer:SetParameter()` still errors `AnimationPlayer:SetParameter is not available yet!` *(Studio, 2026-12-06)* |
| **`ParticleEmitter`** (+19 properties, `Security: None`, NOT `NotBrowsable`: `AlphaErosion`, `DetailEnabled` / `DetailContent` / `DetailSize` / `DetailSquash` / `DetailRotation` / `DetailRotSpeed` / `DetailScrollSpeedX` / `DetailScrollSpeedY` / `DetailWarpStrength`, `WarpEnabled` / `WarpContent` / `WarpSize` / `WarpSquash` / `WarpRotation` / `WarpRotSpeed` / `WarpScrollSpeedX` / `WarpScrollSpeedY` / `BaseWarpStrength`) & **`ParticleEmitter2D`** (same 19, `NotBrowsable`) | **Usable.** Tested writable on `ParticleEmitter` in Studio `0.749`; `ParticleEmitter2D` remains `NotBrowsable` (UI Particles beta). See `ui-systems.md` |
| **`TextChatCommand.DeliverMessage`** (`bool`, default `false`) & **`TextChatCommand.MatchMode`** (`Enum.TextChatCommandMatchMode`: `StartsWith`, `Exact`, `WholeWord`) | **Usable.** Tested writable across all four contexts *(Studio)*. See `networking.md` |
| **`HapticEffect:GetWaveformKeys()`** | **Works** when `HapticEffect.Type = Enum.HapticEffectType.Custom` — returns a table across all four contexts *(Studio)* (previously only tested on default type, which threw `HapticEffect.Type is not Custom`) |
| **`Enum.InputActionType.CFrame`** & 9 new IMU/spatial **`Enum.KeyCode`** items (`RotationRate`, `PitchRate`, `YawRate`, `RollRate`, `LinearAcceleration`, `Gravity`, `PitchTilt`, `RollTilt`, `SpatialOrientation`) | **In engine** across all four contexts *(Studio)*. See `input-action-system.md`. **Caveat:** `InputBinding:Recalibrate()` exists in the dump but still errors `is not enabled` *(Studio)* |
| **`Enum.DomainType`** +`Global` (`Experience`, `Group`, `OAuth`, `Global`) | New enum item usable for domain checks |
| **`Atmosphere.StartDistance`** (`NotBrowsable`), **`AudioRecorder.Layout`** | `StartDistance` is writable (`NotBrowsable`); `AudioRecorder.Layout` reads `Stereo` *(Studio)* |
| **`AvatarCreationService:ValidateUGCAccessoryAsync` / `ValidateUGCBodyPartAsync` / `ValidateUGCFullBodyAsync`** | Parameters gained defaults; `ValidateUGCAccessoryAsync` runs in Edit mode (`3.76 s` measured on a dummy hat) *(Studio)* |

**Breaking enum rework, newly deprecated, & structural changes in 0.749:**

| Change | Action Required |
|---|---|
| **`Enum.ModerationResultLabel` breaking rework** | 9 verbose labels removed, replaced by `HighSeverity`, `Bullying`, `Discrimination`, `Violence`, `RomanticOrSexual` (alongside `Profanity`, `Other`). Update any code matching old label names |
| **Newly `Deprecated` (+6):** `SocialService:PromptPhoneBook()`, `SocialService:CanSendCallInviteAsync()`, `SocialService.CallInviteStateChanged`, `SocialService.PhoneBookPromptClosed`, `SocialService.OnCallInviteInvoked`, and **`Player:LoadCharacterBlocking()`** (`LocalUserSecurity`, not callable by game code) | Remove deprecated `SocialService` Call Invite / Phone Book APIs; `Player:LoadCharacterBlocking()` is `LocalUserSecurity` (preferred descriptor: `Player:LoadCharacterAsync()`) |
| **`StandardQueue:PublishAsync`** param 1 renamed `data` → `messageValue`; new **`QueueMessage`** class (`NotCreatable`, `Id`, `Key`, `PublishedAt`, `GetValue()`) | Update any named-argument documentation/wrappers referencing `StandardQueue:PublishAsync` and handle `QueueMessage` objects (see `networking.md`) |
| 36 `Avatar*Rules.*Override` properties gained `NotReplicated` + `CanLoad/CanSave = False` | Persisted via hidden `*OverrideStorage` properties; no action unless relying on replication of raw override fields |
| **Removed:** `Workspace.ReplicateInstanceDestroySetting` (`NotScriptable`) | Nothing to migrate (was `NotScriptable`) |

**Still gated / not enabled in Studio 0.749 *(Studio, tested 2026-12-06)*:**

- **`AnimationClipProvider` animated-image methods** (`GetAnimatedImageClipsAsync`, `GetAnimatedImageClipsChangedSignal`, etc.): dump flipped `RobloxScriptSecurity` → `None`, **but runtime still errors `AnimatedImage is not enabled` in all 4 contexts** *(Studio)*!
- **`StarterGui.InteractionMode`** (`Enum.UIInteractionMode`): dump lists Read `['UI', 'PluginOrOpenCloud']`, Write `['PluginOrOpenCloud']`, yet plain game `Script`, `LocalScript`, and `Actor` threads fail on **both read and write** with `lacking capability PluginOrOpenCloud` (Plugin / `execute_luau` works) *(Studio)*. See `ui-systems.md`.
- **`StarterPlayer:GetLoadCharacterLayeredClothing()` / `SetLoadCharacterLayeredClothing()`** and **`AssetService:GetComposedDecalLayers()`**: fail with `lacking capability PluginOrOpenCloud` in game scripts and `is not yet enabled` even in Plugin *(Studio)*.
- **`NavigationService`** (`GetService` returns `nil`), **`NavigationGenerator`** / **`NavigationLink`** / **`NavigationModifier`** (0-member stubs; `Instance.new` fails `lacking capability InternalTest`) *(Studio)*.
- **Still off / unchanged from 0.748 *(Studio)*:** `buffer.readvectorf32x2/x3` and `integer` (`nil`), `GeometryService:BakeToMeshAsync()` / `SplitApartAsync()` / `NegateAsync()` / `SeparateAsync()`, `MeshPart:GetSurfaceSlotsAsync()`, `ModerationService:BindViolationProcessor()`, `GetService("SerializationService")` (returns `nil`), `TweenInfo.new` with `EasingStyle.Spring` / `Bezier`, `Camera.ProjectionType = Enum.ProjectionType.Orthographic`, `Enum.PartType.Capsule` (mass `56.0` = block), `MarketplaceService:CanUsersTransferRobuxAsync()`, `Player.DeviceTrustLevel` (`Pending`), `Decal` map writes / `Lighting.LightAttenuationMode` (`PluginOrOpenCloud`).

### November 2026 — engine 0.747 & 0.748 (`0.748.0.7481526`, ingested 2026-11-23)

Derived by diffing the **0.746.0.7461269 and 0.748.0.7481526 Full API Dumps locally** (`0.747.0.7471481` deployed 2026-11-09; `0.748.0.7481526` live across `MacStudio`, `WindowsStudio64`, `MacPlayer`, `WindowsPlayer` since 2026-11-16). **960 classes (+12, −2), 664 enums (+10, −2), 270 class files named `*Service` (351 tagged `Service`), 48 deprecated classes (579 members).** 186 diff events (136 developer-visible). Luau **0.748** (2026-11-20), see `luau-fundamentals.md`. Every row marked *(Studio)* was run in Studio `0.748.0.7481526` across `Script` (Server), `LocalScript` (Client), `Actor` (Parallel), and MCP `execute_luau` (Plugin), and all probe scripts were removed afterwards.

**Now usable in Studio 0.748 (flipped from 0.746, or new and working):**

| Change | Result *(Studio 0.748.0.7481526)* |
|---|---|
| `EditableMesh:AddFace(...)` | **Works** from Script, LocalScript, Actor, and `execute_luau` (alongside `AddTriangle`) |
| `EditableImage:DrawCircle` / `DrawImage` / `DrawLine` / `DrawRectangle` (`alphaBlendType`, plus defaults for `transparency` and `combineType`) | **Works** with non-`Default` `Enum.ImageAlphaType` (e.g. `LockCanvasAlpha`) across all four contexts |
| `AssetService:GetLatestVersionUriAsync(content)` | **Works** across all four contexts even on public/unowned assets (e.g. `Content.fromAssetId(1818)` → `rbxassetid://1818&version=96`; HTTP 403 restriction lifted) |
| `SceneAnalysisService:GetCollisionGeometryMemoryAsync()` | **Works** across Edit, Server, Client, and Actor (`table`; `FFlagSceneAnalysisCollisionGeometryMemoryEnabled = True`) — see `parallel-luau-and-profiling.md` |
| `TestService:ListTests()` | **Returns a `table`** during Play mode (Server, Client, Actor); in Edit mode throws that it runs in Play/Run/Team Test only. `TestService:RegisterTest` requires a `TestSuite` / function signature rather than a bare string |
| `BoxHandleAdornment.DoubleSided` (plus `ConeHandleAdornment`, `CylinderHandleAdornment`, `ImageHandleAdornment`, `PyramidHandleAdornment`, `SphereHandleAdornment`): `RobloxScriptSecurity` + `Hidden` → **`None`** | **Usable.** Readable and writable (`false` → `true`) across all four contexts |
| `PhysicsActivitySensor.Active`, `Position`, `Size`: Capabilities `InternalTest` → **`Basic`** (`Position`/`Size` serialization `True` → `False`) | **`Instance.new("PhysicsActivitySensor")` works** across all four contexts (`Active` read-only `true`, `Position`/`Size` readable) |
| `GuiObject.SelectionGained` / `SelectionLost` gain `inputDirection` (`Enum.GuiNavigationDirection`); `UserInputService:CreateVirtualInput(target?)` gains `target: Instance = nil` | **In engine.** `Enum.GuiNavigationDirection` exists (`None`, `Up`, `Down`, `Left`, `Right`, `Forward`, `Backward`), `SelectionGained` fires with 1 argument (`Enum.GuiNavigationDirection.None`), `CreateVirtualInput(screenGui)` returns an `Object` on Client, and `GamepadService:EnableGamepadCursor()` succeeds with no argument |
| `+DataModel.ServerRegion` (`string`, `ReadOnly`, `NotReplicated`), `+TeleportOptions.ForcePublicServer` (`bool`, cap `Teleport`), `+ColorCorrectionEffect.ColorLutContent` / `ColorLutIntensity`, `+SocialService:PromptRateExperienceAsync()`, `+Folder`/`Model.ExplorerIconContent`, `+VideoFrame.SubtitlesChanged`, `+ParticleEmitter2D.LightInfluence`, `+AudioStreamReader` / `AudioStreamWriter`, `+ModelInfoService`, `+FilePickerService` / `PickedFile`, `+GameDownloaderService`, `+Blob`, `+SceneSnapshot`, `+SessionStorage`, `+FollowRotationBoneBehavior` / `FollowTwistBoneBehavior` | `DataModel.ServerRegion` reads `""` in Studio/client (live server IATA code per docs); `TeleportOptions.ForcePublicServer` is writable (`Teleport` capability, see `networking.md`); `ParticleEmitter2D` is behind the UI Particles Studio beta (`LightInfluence` replaced removed `LightEmission`); `AudioStreamReader` / `ModelInfoService` exist in the dump |
| `+AvatarCollisionRules.HitboxSize`, `TouchAndQueryDetectionMode` (`Enum.AvatarSettingsTouchAndQueryDetectionMode`); `+AvatarAccessoryRules.EnableSpawnEffects`; `+Humanoid:GetCanCollideOnDeath()`, `UsesAvatarCollider` (`OverrideDefaultCollisions` deprecated) | `HitboxSize` and `TouchAndQueryDetectionMode` exist; old `AvatarCollisionRules.HitAndTouchDetectionMode` is now `RobloxScriptSecurity` + `Deprecated` |
| `Enum.DomainType`: `EXPERIENCE`, `OAUTH` removed → **`Experience` (1), `Group` (2), `OAuth` (3)** (plus `Global` in 0.749); `Enum.ImageCombineType` +7 blend modes (`Darken`, `Lighten`, `Screen`, `Overlay`, `SoftLight`, `HardLight`, `Difference`) | Update any `Enum.DomainType.EXPERIENCE` / `OAUTH` code to PascalCase (`Experience` / `OAuth`) |
| `HapticEffect:GetWaveformKeys()` (`DFFlagHapticEffectGetWaveformKeys = True`) | No longer says "not enabled" — requires `HapticEffect.Type == Enum.HapticEffectType.Custom` (returns a table in 0.749 when `Custom`; throws `HapticEffect.Type is not Custom` otherwise) |

**Now plugin-only (`None` + `PluginOrOpenCloud` in 0.748 — `execute_luau` succeeds, game `Script` fails `lacking capability PluginOrOpenCloud`):**

- `PlaceSettings:GetActiveRollouts()` (`FFlagPlaceSettingsService = True`; `GetService("PlaceSettings")` still returns `nil` from Server/Client/Actor)
- `Decal.MetalnessMap`, `NormalMap`, `RoughnessMap`, `EmissiveMaskContent`, `MetalnessMapContent`, `NormalMapContent`, `RoughnessMapContent`
- `VoiceChatService.DefaultDistanceAttenuation`, `EnableDefaultVoice`, `UseAudioApi`
- `Chat.LoadDefaultChat`, `Lighting.LightAttenuationMode` (`Enum.LightAttenuationMode`), `BaseWrap` (`CageMeshContent`, `CageMeshId`, `CageOrigin`, `ImportOrigin`), `WrapLayer` (`BindOffset`, `ReferenceMeshContent`, `ReferenceMeshId`, `ReferenceOrigin`; `TargetShaping` write `AvatarAppearance`), `WrapTarget.Stiffness` (deprecated), `TextDocument:ReadAsync()` (`Yields`)

**Removed in 0.747–0.748:** `PlayerDataRecord`, `PlayerDataRecordConfig`, `Player.GetData`, `PlayerData.GetPlayer` / `GetRecordAsync`, `PlayerDataService.GetRecordConfig` / `LoadFailureBehavior`, `Enum.PlayerDataErrorState`, `Enum.PlayerDataLoadFailureBehavior`; `Workspace.ImprovedAnimationConstraint` (was `NotScriptable`), `ParticleEmitter2D.LightEmission` (replaced by `LightInfluence`), `WrapLayer.RotateScaleDeformationMap` / `ScaleOnlyDeformationMap`.

**Still NOT enabled / refused / unchanged in Studio 0.748 *(Studio)*:** `buffer.readvectorf32x2/x3` and `writevectorf32x2/x3` (`nil`, `DebugLuauBufferVectorLibrary` off), `integer` global (`nil`, clipped from Luau 0.747), `GeometryService:BakeToMeshAsync()` (`This API is not available yet`), `GeometryService:SplitApartAsync()` (`This API is not yet released!`), `GeometryService:NegateAsync()` / `SeparateAsync()` (added in dump with `CSG` + `PluginOrOpenCloud`, fail `the function is not enabled yet.` in `execute_luau` and `lacking capability PluginOrOpenCloud` in game Scripts), `SerializationService:SerializeValue` (`not yet enabled`), `MeshPart:GetSurfaceSlotsAsync` (`not yet enabled`), `ModerationService:BindViolationProcessor` (`Safety callback API is not enabled`), `TweenInfo.new` / `TweenService:GetValue` / `UIPageLayout` with `EasingStyle.Spring` or `Bezier` (error / stay `Back`), `Camera.ProjectionType = Enum.ProjectionType.Orthographic` / `OrthographicSize` (silently ignored), `PartType.Capsule` (accepts enum, behaves as Block with mass `56` on `4×10×2`), `Player.DeviceTrustLevel` (`Pending` in Studio; callback assignable on Server/Actor only), `MarketplaceService:CanUsersTransferRobuxAsync` (`not enabled`), `GetPassOwnershipAsync` (`{ Owned, Active }`), `RunService:BindToSimulationParallel` / `BindToAnimationParallel` (Actor-only), and existing `PluginOrOpenCloud` / `RobloxScriptSecurity` / `InternalTest` gates (`AnimationPlayer` was later unlocked in 0.749, while `Stats:GetMemoryUsageMbFiltered` and `SoundService:GetInputDevice` remain gated).

**Creator-docs sync (2026-11-07 to 2026-11-23, `Roblox/creator-docs` through `a23352b2`):** `STUDIO_VERSION` updated to `0.748.0.7481526`; `studio/mcp.md` lists 30 tools (`generate_avatar`, `generate_animation`, `save_place`, `submit_feedback`, notes cross-teleport playtest automation); `projects/teleport.md` adds *Test teleports in Studio*; the `TestService` reference page was rewritten for automated Luau unit tests; `ui/2D-particle-emitters.md` documents `ParticleEmitter2D` (UI Particles beta); `ui/temporary-limits.md` documents the 24h+ / 60s `⏱️⏱️⏱️` limit on non-`TextChatService` player conversation surfaces; `studio/testing-modes.md` adds `LogService:GetLogHistoryAsync()` in Team Test; `studio/explorer.md` adds JSON copy/paste; `studio/cli.md` adds `--background` (Mac).

> **Older engine releases (`0.737–0.746`):** Per-release API dump diffs and Studio verification tables for engines `0.737` through `0.746` have been archived in [`engine-release-history.md`](engine-release-history.md).

### `PlayerOwnsAsset` Breaking Change (Early 2026)

Inventory privacy enforcement changed the behavior of `PlayerOwnsAsset` and
inventory web APIs. Player inventory is now private by default.

<!-- skilltest: prelude ownership-ids -->
```lua
-- ⚠️ This may now return false even if the player owns the asset
-- due to privacy settings. (PlayerOwnsAsset, without Async, is deprecated.)
local success, owns = pcall(function()
    return MarketplaceService:PlayerOwnsAssetAsync(player, assetId)
end)

-- ✅ For GamePass checks, use this instead (unaffected):
local success, owns = pcall(function()
    return MarketplaceService:UserOwnsGamePassAsync(player.UserId, gamePassId)
end)
```

**Alternative approaches for asset ownership:**

| Asset Type | Recommended Check |
|-----------|------------------|
| Game Passes | `MarketplaceService:UserOwnsGamePassAsync(player.UserId, passId)` |
| Badges | `BadgeService:UserHasBadgeAsync(player.UserId, badgeId)` |
| Avatar items | Open Cloud Inventory API for a server-side check. `AvatarEditorService:GetItemDetailsAsync()` returns an `Owned` field, but per the official page it describes the **current user** only — a client-side answer about the local player, so never trust it to grant anything. (Its non-Async form `GetItemDetails()` is deprecated) |
| Generic assets | Open Cloud `GET /cloud/v2/users/{userId}/inventory-items` |

**Migration**: Use the new Economy API endpoints for asset ownership checks.
Consult https://create.roblox.com/docs for the latest API reference.

### `UserHasBadgeAsync` / `CheckUserBadgesAsync` (March 2026)

Modified return behavior. Check current documentation for updated return values.

---

## Scoped User Identifiers (opt-in testing; rollout delayed)

> [!WARNING]
> **Status (checked 2026-10-11): opt-in early testing; the broad rollout is delayed, with no new
> date.** Roblox announced Scoped User IDs on 2026-06-10 with a roadmap ending in a rollout to all
> games in October 2026. A staff update on 2026-09-01 says the change "is coming later than we said
> it would" and that the updated solution and timeline will be shared in October; none had been
> posted by 2026-10-11 (DevForum topic 4677155). Players would receive a user ID per experience
> instead of the global UserId, but only for players whose first visit to a game comes after the
> rollout. Re-check the announcement before planning around a date.
>
> **Re-checked 2026-10-29:** still no staff post after 2026-09-01. The official page was rewritten
> on 2026-10-23 as *Users and scoped user IDs*: each user has one **effective user ID** per game,
> **group** or app (global for pre-rollout users, scoped for post-rollout users), scoped IDs "have
> not rolled out broadly yet", and it says `Player.User.Id` always equals `Player.UserId`. **Studio
> 0.745 does not match that last point** for the account tested here (see step 3 below). In-game
> group checks (`IsInGroupAsync`, `GetRankInGroupAsync`) do not change; Open Cloud group APIs use
> the group's domain. When another domain reads a stored identity, store `user:ToString()`.

### What Does NOT Change
- **Single-game DataStores**: `Player_{UserId}` pattern **still works**. No migration needed.
- `player.UserId` continues to return a numeric value (Global for existing players, Scoped for new)
- Scoped and global IDs do not collide: "A domain-scoped user ID does not collide with any existing
  global user ID" (official *Users and domain-scoped user IDs* page, checked 2026-10-11)
- Friends, chat, avatar services continue working

### What BREAKS
- **Cross-game progression** — Same player has different IDs in different games
- **Cross-game ban lists** — Custom bans using shared Global UserIds won't match new players
- **Cross-game gifting** — Offline player lookup by UserId across universes fails
- **Hub → Sub-game architectures** — Teleported players may have different IDs

### New Engine Primitives
<!-- skilltest: prelude user-ids -->
```lua
--!strict
-- NEW: User data type (available now for early testing)
local player: Player = ... -- from PlayerAdded
local user = player.User
print(user.DomainType)  -- Enum.DomainType.Experience (renamed from EXPERIENCE in 0.748; also Group, OAuth, Global in 0.749)
print(user.DomainId)    -- Current Universe ID

-- Convert legacy Global ID → User object
local UserService = game:GetService("UserService")
local user = UserService:GetUserFromGlobalUserIdAsync(oldGlobalUserId)

-- Convert numeric ID → User object
local user = User.fromId(numericId)
```

### Solutions Being Developed by Roblox

| Solution | Expected | Purpose |
|----------|----------|---------|
| **User Account Linking API** | Promised before the broad rollout (the June roadmap said August 2026; timeline under revision since 2026-09-01) | Consent-based cross-game identity linking |
| **Ban API improvements** | Promised before the broad rollout (timeline under revision) | Cross-experience ban lists |

### What to Do NOW
1. **Audit** cross-game systems (bans, progression, gifting)
2. **Single-game DataStores**: Do nothing — pattern still works
3. **Start using `player.User` object** in new code instead of raw `player.UserId` (the official
   *Users* page recommends it), but **do not re-key existing saves**: in a Studio 0.742 playtest
   (2026-10-11) the same returning player had `player.UserId` 8935399566 and `player.User.Id`
   1237928291809. Data saved under `Player_{UserId}` is not found under `User.Id`. Keep the key
   scheme your saves use, or migrate them explicitly. Re-run in Studio 0.745 (2026-10-29): the
   same two values, while `User.fromId(player.UserId).Id` returns `8935399566`. The page now says
   the two always match; a staff reply in the announcement (post #361) called the playtest
   mismatch a bug to fix. Until Studio agrees, do not assume they are interchangeable
4. **Monitor** the announcement for the Account Linking API and the revised timeline
5. **Do NOT bypass** scoped IDs: the announcement's FAQ says tracking players across games without
   their consent, by fingerprinting, device signals or any other method, is a violation

> [!IMPORTANT]
> For full migration details and the latest guidance, consult:
> https://create.roblox.com/docs
> If information is unclear or incomplete, ask the user before proceeding
> with any migration approach.

---

## Detection Commands (Updated 2026)

Add these to your `script_grep` scans:

```text
script_grep("PlayerOwnsAsset")       -- breaking change (early 2026)
script_grep("CrossGameSale")         -- discontinued (May 2026)
script_grep("AdService")             -- removed signals (June 2026)
script_grep("Accoutrement")          -- removed props (June 2026)
script_grep("UserHasBadge")          -- modified behavior (March 2026)
script_grep("LoadCharacterBlocking") -- deprecated in 0.749 (use LoadCharacterAsync)
script_grep("PromptPhoneBook")       -- deprecated in 0.749 (Call Invite sunset)
```

