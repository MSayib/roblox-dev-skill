# Moderation, Device Trust, Scoped IDs & Sandboxing

> **Source**: Roblox official security, moderation, and capabilities documentation  
> https://create.roblox.com/docs/en-us/scripting/security/device-trust  
> https://create.roblox.com/docs/en-us/scripting/capabilities  
> https://create.roblox.com/docs/en-us/reference/engine/classes/Players#BanAsync  
> Verified against Roblox Studio `0.749.0.7491426` on **2026-12-06**.

> **Companion reference:** For server authority, remote validation, NaN/UTF-8 sanitization, token
> bucket rate limiting, and anti-exploit architecture, see
> [security-hardening.md](security-hardening.md). For the **Agent → Studio** MCP trust boundary,
> see [agent-safety.md](agent-safety.md).

## Table of Contents

1. [BanAsync API & Device Blocking](#1-banasync-api--device-blocking)
2. [Device Trust (`IntegrityService` & `Player.DeviceTrustLevel`)](#2-device-trust-integrityservice--playerdevicetrustlevel)
3. [Moderation Result Labels (`Enum.ModerationResultLabel`)](#3-moderation-result-labels-enummoderationresultlabel)
4. [Scoped User Identifiers](#4-scoped-user-identifiers)
5. [Script Capabilities & Instance Sandboxing](#5-script-capabilities--instance-sandboxing)

---

## 1. BanAsync API & Device Blocking

> **Added**: June 2026 — `ApplyDeviceBlock` parameter for `Players:BanAsync()`

The `Players:BanAsync()` API supports an `ApplyDeviceBlock` parameter that applies a
**24-hour device-level block** in addition to the standard account ban. This makes it
significantly harder for banned exploiters to rejoin on alt accounts from the same machine.

**Current limitations:**
- Device blocking is **desktop only** (Windows and macOS) since June 2026
- The device block lasts **24 hours** regardless of the ban `Duration`
- Mobile and console device blocking is not yet supported

### Usage Example

```luau
--!strict
-- Server Script in ServerScriptService
local Players = game:GetService("Players")

local function banPlayerWithDeviceBlock(player: Player, reason: string, privateReason: string)
    local success, err = pcall(function()
        Players:BanAsync({
            UserIds = {player.UserId},
            ApplyToUniverse = true,
            Duration = -1, -- permanent ban
            DisplayReason = reason,
            PrivateReason = privateReason,
            ApplyDeviceBlock = true, -- 24hr desktop device block
        })
    end)

    if not success then
        warn("BanAsync failed for", player.UserId, ":", err)
    end
end

-- Example: called from an anti-cheat detection system
local function onSpeedHackDetected(player: Player)
    banPlayerWithDeviceBlock(
        player,
        "Exploiting",
        "Speed hack detected by server-side heuristic"
    )
end
```

> **Note**: Always wrap `BanAsync` in `pcall()` — it is a yielding function that can fail
> due to network issues or rate limits. Log failures for manual review.

### Integration with Anti-Cheat

Combine device blocking with the heuristic detection patterns from
[security-hardening.md §5](security-hardening.md#5-anti-cheat-design-philosophy) for a layered
approach:

1. **Detect** via server-side heuristics (speed checks, position validation)
2. **Confirm** with multiple violation thresholds (avoid false positives)
3. **Ban + Device Block** using `BanAsync` with `ApplyDeviceBlock = true`
4. **Log** the ban reason and detection metadata for review

### Kick Messages & Chat-Triggered Admin Commands

- **A `Player:Kick()` message sent from the server is capped at 500 bytes.** Per the `Player`
  reference (2026-10-21), a longer message is discarded and the player sees the default notice.
  The limit is bytes, not characters, so emoji and non-Latin text reach it sooner. Not measured
  here; keep kick reasons short.
- **Chat admin commands that parse `Player.Chatted` or `TextChatMessage.Text` stop working
  under platform-integrated chat**, which the docs make mandatory from May 2027. In a test with
  it enabled, `Player.Chatted` did not fire at all. Use `TextChatCommand`, check the caller's
  `TextSource.UserId` on the server, and see
  [networking.md → Text Chat and Platform-Integrated Chat](networking.md#text-chat-and-platform-integrated-chat).

---

## 2. Device Trust (`IntegrityService` & `Player.DeviceTrustLevel`)

Since Engine 0.745 the engine rates each player's **device** as they join. `Player.DeviceTrustLevel`
is one of `Pending` (still checking; everyone starts here), `Unknown` (unsupported platform or a
Roblox-side error), `None` (failed, or a platform often used for cheating), `Standard` (some
checks passed) or `Full` (all passed). Roblox takes no action itself: you decide, per feature, what
each level allows. Official guide: https://create.roblox.com/docs/scripting/security/device-trust

What was run in Studio 0.745 (2026-10-29):

- In a playtest the level is `Pending` on the server and on the player's own client, did not
  change in 12 s, and `IntegrityService.EvaluatePlayerDeviceTrust` was **never called**. The docs
  say Roblox does not check devices in Studio, so **nothing you gate on trust can be tested in
  Studio** except through the branch shown below.
- Assigning the callback from a LocalScript fails `EvaluatePlayerDeviceTrust can only be assigned
  on the server`. Other clients see `Pending` for everyone (*docs*), so decide on the server.
- Values: `Pending = 0`, `Unknown = 1`, `None = 2`, `Standard = 3`, `Full = 4`. **Never compare
  them as numbers**: `Unknown` sorts below `None`, so `level.Value > None.Value` also shuts out
  every Windows, Mac, iOS, Xbox and PlayStation player, who all report `Unknown` until Roblox
  supports those platforms (only Android, Chromebook and Meta Quest are checked; a web browser
  reports `None`). List the levels you allow.

From the docs, not observable in Studio: the level changes **once**, after `PlayerAdded`, and can
stay `Pending` all session, so treat `Pending` as untrusted. The callback runs once per player
when the level is known, can yield but times out after about 10 s (then the player is accepted),
and returns `{ Action = Enum.PlayerDeviceTrustDecision.Accept | Reject, Message = "..." }`. A
`nil` return, a bad table or an error also **accepts**. Its second argument `measures` has the
booleans `IsPlatformVersionSecure`, `IsPlatformBootSecure` and `IsAppSecure`; a measure is also
`true` when it is not available, so check the level first. Reject only in the callback, never
from `PlayerAdded` (the level is not known yet). Creator Hub → **Safety → Anti-cheat** estimates
how many of your players each level covers. It rates the device, **not the player**: server-side
validation ([security-hardening.md §1–§3](security-hardening.md#1-core-principle-never-trust-the-client))
is still what stops exploits.

<!-- skilltest: expect device-trust-policy -->
```lua
--!strict
-- Server Script in ServerScriptService: gate trading by device trust, and reject only
-- devices that failed the check. Pending (still checking, or Studio) is never trusted.
local IntegrityService = game:GetService("IntegrityService")
local RunService = game:GetService("RunService")

local IS_STUDIO = RunService:IsStudio()

local TRADE_TRUST_LEVELS: { [Enum.PlayerDeviceTrustLevel]: boolean } = {
	[Enum.PlayerDeviceTrustLevel.Unknown] = true, -- unsupported platforms, e.g. Windows today
	[Enum.PlayerDeviceTrustLevel.Standard] = true,
	[Enum.PlayerDeviceTrustLevel.Full] = true,
}

local function isTradeAllowed(level: Enum.PlayerDeviceTrustLevel): boolean
	return TRADE_TRUST_LEVELS[level] == true
end

local function canTrade(player: Player): boolean
	-- Roblox does not check devices in Studio: the level stays Pending there
	if IS_STUDIO then
		return true
	end
	return isTradeAllowed(player.DeviceTrustLevel)
end

type TrustDecision = { Action: Enum.PlayerDeviceTrustDecision, Message: string? }

-- Runs once per player, when the level is known (never in Studio)
local function evaluateDeviceTrust(player: Player, measures: { [string]: boolean }): TrustDecision
	if player.DeviceTrustLevel == Enum.PlayerDeviceTrustLevel.None then
		return {
			Action = Enum.PlayerDeviceTrustDecision.Reject,
			Message = "This game can't verify your device.",
		}
	end
	return { Action = Enum.PlayerDeviceTrustDecision.Accept }
end

IntegrityService.EvaluatePlayerDeviceTrust = evaluateDeviceTrust
```

Call `canTrade` on the server before every trade (both players), and tell the client which
features to show; a LocalScript check is bypassable. The Studio branch lets you playtest the rest
of the feature; test the policy itself by calling `isTradeAllowed` with each level.

---

## 3. Moderation Result Labels (`Enum.ModerationResultLabel`)

> **Updated in Engine 0.749 (`0.749.0.7491426`, verified 2026-12-06):** 9 verbose legacy labels
> were removed from `Enum.ModerationResultLabel` and replaced with 5 concise labels alongside
> `Profanity` and `Other`.

Current `Enum.ModerationResultLabel` members in Engine 0.749 (7 total):

| Label | Status in 0.749 |
|---|---|
| `Profanity` | Retained |
| `HighSeverity` | **New in 0.749** (replaces removed verbose labels) |
| `Bullying` | **New in 0.749** |
| `Discrimination` | **New in 0.749** |
| `Violence` | **New in 0.749** |
| `RomanticOrSexual` | **New in 0.749** |
| `Other` | Retained |

Do not reference pre-0.749 verbose `Enum.ModerationResultLabel` names — indexing a removed enum
item raises a runtime error. If your moderation or logging table switches on
`Enum.ModerationResultLabel`, map against these 7 members and handle unknown/future labels via a
fallback branch.

---

## 4. Scoped User Identifiers

> [!WARNING]
> Roblox is introducing **domain-scoped user IDs**: a player gets a different user ID in each
> game, but only in games they first visit after the rollout. The June 2026 roadmap put the
> rollout in October 2026; a staff update on 2026-09-01 delayed it, promising a new timeline in
> October, and none had been posted by 2026-10-11 (DevForum topic 4677155). Opt-in testing is
> available now. This affects cross-game systems; check the announcement for the current date.
> Re-checked 2026-10-29: no new staff post; the official page (rewritten 2026-10-23) says scoped
> IDs "have not rolled out broadly yet" and adds **groups** as a third domain. See
> [legacy-migration.md](legacy-migration.md) → *Scoped User Identifiers* for the `UserId` / `User.Id`
> mismatch Studio still shows.

### What Changes

- Each player will have a **different user ID per experience** (domain-scoped)
- The scoped ID is stable within a single experience (same player always gets the same
  scoped ID in your game)
- Standard `DataStoreService` patterns **still work** — `player.UserId` within your
  experience will be consistent

### What Needs Adaptation

- **Cross-game ban systems**: If you maintain a shared ban list across multiple experiences
  using raw `UserId` values, those IDs will no longer match across games
- **Cross-experience analytics**: Any system that correlates players across different
  experiences by `UserId` will need to use the new scoped identifier APIs
- **Universe-wide bans via `BanAsync`**: The `ApplyToUniverse = true` flag should continue
  to work as Roblox handles the mapping internally, but verify with latest docs

### Recommended Actions

1. **Audit** any code that stores or compares `UserId` values across different experiences
2. **Avoid** hardcoding `UserId` values in cross-game configurations
3. **Consult** the latest official documentation for migration guidance:
   https://create.roblox.com/docs
4. **Test** your DataStore key patterns — keys like `"Player_" .. userId` within a single
   experience will continue to work as expected

```luau
--!strict
-- Standard single-experience DataStore pattern — still works with scoped IDs
local DataStoreService = game:GetService("DataStoreService")
local playerStore = DataStoreService:GetDataStore("PlayerData")

local function getPlayerKey(player: Player): string
    -- player.UserId is scoped but stable within this experience
    return "Player_" .. tostring(player.UserId)
end
```

---

## 5. Script Capabilities & Instance Sandboxing

> ⚠️ **`Sandboxed = true` does nothing on its own.** Script capabilities are **experimental and
> available as a client beta** (official docs, re-read 2026-10-11), and the whole system is **off by
> default**. You must first change `Workspace.SandboxedInstanceMode` from `Default` to
> `Experimental` in the Properties window — it is `NotScriptable`, so no script can flip it (unlike
> `Sandboxed` and `Capabilities`, which a script can set); only then does marking a `Model` /
> `Folder` / `Script` as `Sandboxed` constrain anything.

When sandboxing *is* enabled, a violation raises an error naming the missing capability, e.g.
`The current thread cannot call 'GetSecret' (lacking capability Network)`. Capabilities cover
execution control (`RunClientScript`, `RunServerScript`), instance access
(`AccessOutsideWrite`), Luau functionality, and engine API access. Anything not listed in the
docs is unavailable and errors as an `Unassigned` capability.

Source: https://create.roblox.com/docs/en-us/scripting/capabilities

### Ordinary Capabilities Required Inside a Sandbox

**"Configure minimal Capabilities" is only actionable if you know what ordinary code needs.**
Derived by auditing this skill's own examples against the API dump. In Studio 0.742 a plain
server Script assigned `humanoid.Health`, `ProcessReceipt` and `OnServerInvoke` without error
(`OnClientInvoke` was not run). Each of these is a `Security: None` member that nonetheless
carries a `Capabilities.Write` requirement, so it works normally today and **breaks inside a
sandboxed container** unless you grant the capability:

| Ordinary thing you do | Capability the sandbox will demand |
|---|---|
| `humanoid.Health = n` — any damage or healing | `AvatarBehavior` |
| `MarketplaceService.ProcessReceipt = f` — developer products | `Monetization` |
| `remoteFunction.OnServerInvoke = f` / `.OnClientInvoke` | `RemoteEvent` |

So a sandboxed third-party model that is *supposed* to deal damage still needs
`AvatarBehavior`, and one that legitimately talks to your systems needs `RemoteEvent`. Grant the
narrow capability the model actually requires; do not grant `Network`, `DataStore`, or
`AssetRequire` to reach it. Re-derive this table after any engine update with
`tools/robloxdocs/audit-skill-examples.py` (section B).

### `PluginOrOpenCloud` Is Plugin-Only (Not a Sandbox-Only Capability)

`PluginOrOpenCloud` is different and does **not** belong in the ordinary-script table above: an
ordinary, unsandboxed game Script does not hold it either.

- In Studio 0.742, a plain server Script writing `part.CollisionFidelity`,
  `Workspace.StreamingEnabled`, or `Lighting.LightingStyle` fails with
  `lacking capability PluginOrOpenCloud`, so those members are plugin-only.
- In Studio **0.749 (`0.749.0.7491426`, verified 2026-12-06)**, **`StarterGui.InteractionMode`**
  and **`StarterPlayer:GetLoadCharacterLayeredClothing`** also carry `PluginOrOpenCloud` and
  block game Scripts on **both read and write** (in addition to `UI` / `Players`). Treat any
  `Security: None` member carrying `PluginOrOpenCloud` as plugin/Open-Cloud-only, never callable
  from ordinary game Scripts.
