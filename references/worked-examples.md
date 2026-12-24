# Worked Examples — Gameplay, Data, Input & 3D/Physics Playtest

> Every other reference in this skill answers *"what is true about Roblox?"*. This one answers
> *"what do I actually do, in order, and how do I know it worked?"*

> **Companion reference:** For **Debugging, Legacy Migration, API Lookup, Safety Refusal &
> Built-in `rbx-*` Studio Skill Routing** (Examples **#2, #3, #4, #5, and #10**), see
> [worked-examples-ops.md](worked-examples-ops.md).

Each example carries four things, and the middle two exist to stop an agent pattern-matching a
sample onto a task it does not fit:

| Section | Purpose |
|---|---|
| **Trigger** | When this example applies |
| **Not this** | Requests that look similar and route elsewhere — read this before matching |
| **Sequence** | The real calls, with real signatures |
| **Verification** | How you know it worked. A sample that stops at "code written" is not done |

**Two rules that apply to every example below.**

1. **Do not stop at generated code.** Every example ends in a verification step. If MCP is not
   connected, hand the user the verification steps instead of skipping them.
2. **Read the routing table in `SKILL.md` first.** These examples show sequence, not facts. Where an
   example and a reference file disagree, the reference file wins.

## Table of Contents

1. [Add a server-authoritative feature](#1-add-a-server-authoritative-feature)
2. [Grant a developer product purchase](#6-grant-a-developer-product-purchase)
3. [Change the shape of saved player data](#7-change-the-shape-of-saved-player-data)
4. [Open a menu from an Input Action](#8-open-a-menu-from-an-input-action)
5. [Concept Image to 3D Asset, Physics Contraption, and Playtest](#9-concept-image-to-3d-asset-physics-contraption-and-playtest)
6. [Anti-patterns these examples exist to prevent](#anti-patterns-these-examples-exist-to-prevent)

Operations & debugging examples (#2, #3, #4, #5, #10): [worked-examples-ops.md](worked-examples-ops.md).

---

## 1. Add a server-authoritative feature

**Trigger:** "add coins / XP / an inventory / a shop", "let the player buy X", "reward the player
for Y" — anything where the client must *cause* a change to persistent or shared state.

**Not this:**
- Purely cosmetic client feedback (a sound, a particle, a tween on the local player's UI) — no
  server round-trip is needed; over-engineering it is its own failure. → `ui-systems.md`
- Robux purchases → `monetization.md`, not a custom RemoteEvent
- Saving the result → `datastore-persistence.md` for session locking, which this example omits

**Routing:** `networking.md` + `security-hardening.md`, then `datastore-persistence.md` if it
persists.

**Sequence:**

1. **Decide where authority lives before writing anything.** The client sends *intent*, never
   outcome. `CollectCoin(coinId)` is intent; `AddCoins(50)` is an outcome and is exploitable by
   definition. If the request is phrased as the latter, re-shape it and say why.
2. Write the server handler with **every** validation layer from `security-hardening.md` §2–3 —
   type, NaN/inf, range, ownership, state, and rate limit. They are not optional and not
   independent: a range check alone is defeated by NaN.
3. Write the client caller last. It is the untrusted half; it holds no rules.

```luau
--!strict
-- ServerScriptService/CoinService.server.luau
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local collectRemote = ReplicatedStorage:WaitForChild("CollectCoin") :: RemoteEvent
local coinFolder = workspace:WaitForChild("Coins")

local COOLDOWN_SECONDS = 0.25
local MAX_REACH_STUDS = 12

local lastCollect: { [Player]: number } = {}
local coinValues: { [Player]: number } = {}

local function isFiniteNumber(value: unknown): boolean
	if typeof(value) ~= "number" then
		return false
	end
	local n = value :: number
	return n == n and math.abs(n) ~= math.huge -- rejects NaN and ±inf
end

collectRemote.OnServerEvent:Connect(function(player: Player, coin: unknown)
	-- 1. rate limit, before any work
	local now = os.clock()
	if now - (lastCollect[player] or 0) < COOLDOWN_SECONDS then
		return
	end
	lastCollect[player] = now

	-- 2. the argument is an Instance, and one we actually own
	if typeof(coin) ~= "Instance" then
		return
	end
	local part = coin :: Instance
	if not part:IsDescendantOf(coinFolder) or not part:IsA("BasePart") then
		return
	end

	-- 3. the player is actually near it — never trust a client-reported position
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return
	end
	local distance = (root.Position - (part :: BasePart).Position).Magnitude
	if not isFiniteNumber(distance) or distance > MAX_REACH_STUDS then
		return
	end

	-- 4. state validation: claim the coin exactly once
	if part:GetAttribute("Claimed") == true then
		return
	end
	part:SetAttribute("Claimed", true)

	coinValues[player] = (coinValues[player] or 0) + 1
	part:Destroy()
end)

Players.PlayerRemoving:Connect(function(player: Player)
	lastCollect[player] = nil
	coinValues[player] = nil -- persist before clearing in real code; see datastore-persistence.md
end)
```

**Verification:**

```text
1. get_studio_state                      → confirm Edit is available
2. multi_edit                            → write the script (Edit datamodel, one script per call)
3. get_console_output                    → catch load/syntax errors BEFORE playing
4. start_stop_play                       → begin playtest
5. execute_luau (datamodel_type: Client) → FireServer the remote with junk
6. execute_luau (datamodel_type: Server) → assert every coin still exists, unclaimed
7. execute_luau (Client), then (Server)  → one valid claim: that coin is gone, the others remain
8. get_console_output                    → no errors from CoinService
9. start_stop_play                       → stop
```

Step 5 is the one agents skip. Proving the happy path works is half a test; the handler exists to
reject the unhappy path. Fire it **from the Client datamodel**: a server cannot raise its own
`OnServerEvent`, so junk "fired" from a Server `execute_luau` tests nothing. Send `0/0` (NaN), a
string, `nil`, a table, a `Part` from outside `coinFolder`, and 50 calls in a loop at a coin out of
reach. Assert on what the server can see: `coinValues` is a local, so check that no coin was
destroyed or marked `Claimed`, then that one valid claim does remove its coin. (Run exactly this way
in Studio 0.742, 2026-10-11: all junk rejected, the valid claim accepted, a second claim of the same
coin rejected, no errors.)

---

## 6. Grant a developer product purchase

**Trigger:** "sell coins / a potion / a boost for Robux", "my ProcessReceipt", "players paid but got
nothing", "players got the item twice".

**Not this:**
- A **game pass** (bought once, owned forever): check `UserOwnsGamePassAsync`, no receipt involved →
  `monetization.md`
- Player-to-player Robux → the Transfers API in `monetization.md`
- An in-game currency purchase that costs no Robux → [Example #1](#1-add-a-server-authoritative-feature) (a server-validated remote)

This example uses `ProcessReceipt`. The official reference now presents
`MarketplaceService:BindReceiptHandler` as the alternative (see `monetization.md`); the
`PurchaseId` rule below applies to both.

**Routing:** `monetization.md` + `datastore-persistence.md`.

**Sequence:**

1. **One script owns `ProcessReceipt`.** Setting it from a second script silently replaces the
   first.
2. **A handler returns `true` only once the item is really granted.** Roblox's own sample checks
   only that the handler did not *error* (`if success then`), although the warning under it says
   the handler must return `true`. Check both: `ok and granted == true`.
3. **Make it idempotent on `PurchaseId`.** `ProcessReceipt` runs again for every *unresolved*
   purchase each time the player joins, and a purchase only counts as resolved once
   `PurchaseGranted` is returned **and** recorded on Roblox's side. A server that stops between
   granting and that record will see the same receipt again. Record the `PurchaseId` and the grant
   in one `UpdateAsync`, so a repeat delivery is answered without granting twice.
4. **Return `NotProcessedYet` whenever you are unsure.** The purchase stays unresolved and is
   retried when the player next joins; it is never refunded or dropped by that answer.

```luau
--!strict
--@skilltest: provides ReceiptHandler
-- ModuleScript "ReceiptHandler" in ServerScriptService
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")

local purchaseHistory = DataStoreService:GetDataStore("PurchaseHistory_v1")

local ReceiptHandler = {}

-- productId -> grant function. Return true ONLY once the item is really granted.
-- It runs inside an UpdateAsync callback, so it must not yield.
ReceiptHandler.handlers = {} :: { [number]: (player: Player) -> boolean }

function ReceiptHandler.process(receiptInfo: { [string]: any }): Enum.ProductPurchaseDecision
	local purchaseId = tostring(receiptInfo.PurchaseId)
	local ok, recorded = pcall(function()
		return purchaseHistory:UpdateAsync(purchaseId, function(alreadyGranted: boolean?): boolean?
			if alreadyGranted then
				return true -- delivered again after an earlier grant: do not grant twice
			end
			local player = Players:GetPlayerByUserId(receiptInfo.PlayerId)
			local handler = ReceiptHandler.handlers[receiptInfo.ProductId]
			if not (player and handler and handler(player) == true) then
				return nil -- cancel the write: the purchase stays unresolved and is retried
			end
			return true
		end)
	end)
	if ok and recorded == true then
		return Enum.ProductPurchaseDecision.PurchaseGranted
	end
	if not ok then
		warn(`[ReceiptHandler] {purchaseId}: {recorded}`)
	end
	return Enum.ProductPurchaseDecision.NotProcessedYet
end

return ReceiptHandler
```

<!-- skilltest: expect receipt-idempotent -->
```luau
--!strict
--@skilltest: requires ReceiptHandler
-- ServerScriptService/Receipts.server.luau: the ONLY script that sets ProcessReceipt
local MarketplaceService = game:GetService("MarketplaceService")
local ServerScriptService = game:GetService("ServerScriptService")

local ReceiptHandler = require(ServerScriptService:WaitForChild("ReceiptHandler") :: ModuleScript)

local COINS_100 = 111111111 -- your developer product ID

ReceiptHandler.handlers[COINS_100] = function(player: Player): boolean
	local leaderstats = player:FindFirstChild("leaderstats")
	local coins = leaderstats and leaderstats:FindFirstChild("Coins")
	if coins and coins:IsA("IntValue") then
		coins.Value += 100
		return true
	end
	return false -- not ready (no leaderstats yet): leave the purchase unresolved
end

MarketplaceService.ProcessReceipt = ReceiptHandler.process
```

**Verification:** test the logic directly; you do not need a real purchase. In a playtest,
`execute_luau` (Server) can `require` the module (it gets its own copy, so register a test handler
on that copy) and call `process` with a fake receipt whose `PlayerId` is the test player:

| Call | Expected |
|---|---|
| New `PurchaseId`, handler returns `true` | `PurchaseGranted`, handler ran once |
| The **same** `PurchaseId` again | `PurchaseGranted`, handler did **not** run again |
| Handler returns `false` | `NotProcessedYet` |
| Unknown `ProductId` | `NotProcessedYet` |
| `PlayerId` of someone not in the server | `NotProcessedYet` |

(Run exactly this way in Studio 0.742, 2026-10-11, against a real DataStore: all five matched.) Use
`PurchaseId`s with a `test-` prefix so they cannot collide with real purchases.

---

## 7. Change the shape of saved player data

**Trigger:** "rename a saved field", "add a field to existing saves", "change how inventory is
stored", "old players lost their data after my update".

**Not this:**
- A brand-new game with no saved data yet: just change the default
- Moving from DataStore2 or ProfileService to ProfileStore → `datastore-persistence.md` /
  `legacy-migration.md`
- Wiping progress on purpose (a season reset): that is a product decision; say so, do not
  "migrate" it

**Routing:** `datastore-persistence.md`.

**Sequence:**

1. **Keep the DataStore name.** A new name is a new, empty store: every player starts over.
2. **Version the data and migrate on load.** Store a `version` field; data saved before versioning
   existed counts as version 1. Each migration step upgrades exactly one version.
3. **Never edit a migration that has shipped**; add the next step. Old saves still pass through it.
4. **Refuse data from the future.** During a rolling update an older server can load a save that a
   newer server already upgraded. It must not "fix" it down or save over it: reject the load.
5. **A failed read is not an empty save.** Never fall back to defaults when `GetAsync` errors, or
   the next save overwrites the player's real data (see `project-structure.md`, PlayerDataService).

<!-- skilltest: expect schema-migrates -->
```luau
--!strict
--@skilltest: provides PlayerDataSchema
-- ModuleScript "PlayerDataSchema" in ServerScriptService
export type PlayerData = {
	version: number,
	coins: number,
	gems: number,
	inventory: { [string]: number }, -- item name -> count
}

local CURRENT_VERSION = 3

-- migrations[n] upgrades a version-n table to version n + 1.
local migrations: { [number]: (data: { [string]: any }) -> () } = {
	[1] = function(data) -- v1 -> v2: the field "Coins" was renamed "coins"
		data.coins = data.Coins or 0
		data.Coins = nil
	end,
	[2] = function(data) -- v2 -> v3: inventory went from a list to a count map; gems added
		local counts: { [string]: number } = {}
		for _, item in data.inventory or {} do
			counts[item] = (counts[item] or 0) + 1
		end
		data.inventory = counts
		data.gems = data.gems or 0
	end,
}

local PlayerDataSchema = {}

function PlayerDataSchema.default(): PlayerData
	return { version = CURRENT_VERSION, coins = 0, gems = 0, inventory = {} }
end

-- Errors if the save is newer than this server understands.
function PlayerDataSchema.migrate(stored: { [string]: any }): PlayerData
	local data = table.clone(stored)
	local version = data.version or 1
	if version > CURRENT_VERSION then
		error(`save is version {version}; this server only knows up to {CURRENT_VERSION}`)
	end
	while version < CURRENT_VERSION do
		migrations[version](data)
		version += 1
	end
	data.version = CURRENT_VERSION
	return data :: any
end

return PlayerDataSchema
```

<!-- skilltest: expect load-new-player -->
```luau
--!strict
--@skilltest: requires PlayerDataSchema
-- Inside your load function (server)
local DataStoreService = game:GetService("DataStoreService")
local ServerScriptService = game:GetService("ServerScriptService")

local PlayerDataSchema = require(ServerScriptService:WaitForChild("PlayerDataSchema") :: ModuleScript)
local store = DataStoreService:GetDataStore("PlayerData") -- the SAME name as before

local function load(player: Player)
	local ok, stored = pcall(function()
		return store:GetAsync(`Player_{player.UserId}`)
	end)
	if not ok then
		player:Kick("Your data could not be loaded. Please rejoin.") -- never default on failure
		return nil
	end
	if stored == nil then
		return PlayerDataSchema.default() -- a genuinely new player
	end
	local migrated, result = pcall(PlayerDataSchema.migrate, stored)
	if not migrated then
		player:Kick("This server is out of date. Please rejoin.") -- a newer save; do not touch it
		return nil
	end
	return result
end
```

**Verification:** run the module against saves of every version before shipping. `execute_luau`
can `require` it and assert: a v1 save `{ Coins = 5, inventory = { "Sword", "Sword", "Shield" } }`
becomes `{ version = 3, coins = 5, gems = 0, inventory = { Sword = 2, Shield = 1 } }` with no
`Coins` key; a v3 save comes back unchanged; a v4 save errors. Then round-trip one save through a
throwaway store name (not the live one) with `SetAsync`, `GetAsync` and `migrate`. (Run exactly this
way in Studio 0.742, 2026-10-11: all four matched.)

---

## 8. Open a menu from an Input Action

**Trigger:** "press B to open the shop", "a gamepad button that toggles the inventory", "make my
menu work on console and mobile".

**Not this:**
- What happens when the player *buys* from that menu → [Example #1](#1-add-a-server-authoritative-feature) or [Example #6](#6-grant-a-developer-product-purchase); the toggle itself
  never needs the server
- Rebinding UI: `GetInputBindings()` is `RobloxScriptSecurity`; use `PreferredBinding` +
  `InputActionLabel` ([input-action-system.md](input-action-system.md))
- Turning IAS on for the default character controls: `PlayerScriptsUseInputActionSystem` is a
  Properties-window setting no script can touch

**Routing:** [input-action-system.md](input-action-system.md) + `ui-systems.md`.

**Sequence:**

1. **Build the action at edit time** (IAS is declarative): under `ReplicatedStorage/Inputs/
   PlayContext` (an `InputContext`), add an `InputAction` named `ToggleShop` (`Type = Bool`) with
   one `InputBinding` per device family: `KeyCode = B` for keyboard, `KeyCode = ButtonY` for
   gamepad, and for touch an `InputBinding` whose `UIButton` points at an on-screen button.
2. **Listen to the action, not the key.** One `Pressed` handler covers every device.
3. **The toggle is client-only.** Opening a menu changes nothing anyone else can see.

```luau
--!strict
--@skilltest: client
-- StarterPlayerScripts/ShopToggle.client.luau
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local playerGui = Players.LocalPlayer:WaitForChild("PlayerGui")
local shopGui = playerGui:WaitForChild("ShopGui") :: ScreenGui
local inputs = ReplicatedStorage:WaitForChild("Inputs")
local toggleShop = inputs:WaitForChild("PlayContext"):WaitForChild("ToggleShop") :: InputAction

shopGui.Enabled = false
toggleShop.Pressed:Connect(function()
	shopGui.Enabled = not shopGui.Enabled
end)
```

**Verification:** in a playtest, press the real key with MCP `user_keyboard_input` (focus the game
view first) and read `shopGui.Enabled` from `execute_luau` (Client) after each press: `false`, then
`true`, then `false`. (Run exactly this way in Studio 0.742, 2026-10-11, with the hierarchy above
and `PlayerScriptsUseInputActionSystem` left at its default.) If nothing toggles, check that the
`InputContext` is `Enabled` and that a higher-`Priority` context with `Sink` is not consuming the
key.

---

## 9. Concept Image to 3D Asset, Physics Contraption, and Playtest

**Trigger:** "Turn this concept image into a 3D hover crate / checkpoint pad and make it work",
"generate a 3D prop from an image, attach physics, and verify it in a playtest".

**Not this:**
- Importing an already-modeled `.fbx`/`.gltf` from Blender or Maya → `file-formats-and-assets.md` +
  `get_roblox_skill("rbx-import-asset")`
- Multiplayer vehicle replication or client-authority anti-exploit design → `networking.md` +
  `security-hardening.md`
- Generating a static decorative prop with no runtime behavior → stop after generation +
  `screen_capture` (no playtest loop needed)

**Routing:** [mcp-integration.md](mcp-integration.md) (Workflows #6 & #7) +
[agent-safety.md](agent-safety.md) before generating or replacing existing assets.

**Sequence:**

1. **Stage the local concept image first.** Call `store_image` with an absolute path to a local
   `.png` / `.jpg` / `.jpeg` (≤5 MB) → returns `IMAGEID_<id>`. (Never call `upload_image` for a
   local file; `upload_image` fetches HTTP(S) URLs.)
2. **Generate the 3D asset and poll until completion.** Call `generate_procedural_model` with
   `attachedImageUri`, `async: true`, and either `segmentation: "auto"` or `"explicit"` (≤8
   `partNames`) — or `generate_mesh` / `generate_material`. Because external MCP clients cap
   `wait_job_finished` at **45 s** per call while generative jobs run ~24–107 s, loop
   `wait_job_finished(jobId)` while `status == "Running"`.
3. **Post-process safely.** Before `generate_texture`, duplicate the target (it replaces in place).
   If calling `segment_mesh`, pass a **single `MeshPart`** (`instance_path`), never a
   multi-MeshPart `Model` (fails with `SegmentRequiresSingleMeshPart`).
4. **Add the `--!strict` physics & sensor logic** and record telemetry on `ServerStorage`
   attributes so playtest assertions do not depend on `LogService` (512-line truncation).

<!-- skilltest: defs-behind; prelude hover-crate; expect hover-crate -->
```luau
--!strict
-- ServerScriptService/HoverCrateContraption.server.luau
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local crate = Workspace:WaitForChild("HoverCrate") :: Model
local body = crate:WaitForChild("Body") :: BasePart
local checkpoint = Workspace:WaitForChild("MarginCheckpoint") :: BasePart

local attachment = Instance.new("Attachment")
attachment.Parent = body

local alignPos = Instance.new("AlignPosition")
alignPos.Mode = Enum.PositionAlignmentMode.OneAttachment
alignPos.Attachment0 = attachment
alignPos.MaxForce = 40_000
alignPos.Responsiveness = 18
alignPos.Position = body.Position + Vector3.new(0, 2, 0)
alignPos.Parent = body

local alignOri = Instance.new("AlignOrientation")
alignOri.Mode = Enum.OrientationAlignmentMode.OneAttachment
alignOri.Attachment0 = attachment
alignOri.MaxTorque = 25_000
alignOri.Responsiveness = 15
alignOri.CFrame = CFrame.identity
alignOri.Parent = body

local thinParams = RaycastParams.new()
thinParams.FilterType = Enum.RaycastFilterType.Include
thinParams.FilterDescendantsInstances = { checkpoint }

local thickParams = RaycastParams.new()
thickParams.FilterType = Enum.RaycastFilterType.Include
thickParams.FilterDescendantsInstances = { checkpoint }
thickParams.Margin = 2.0

local minY = math.huge
local maxY = -math.huge
local thinHits = 0
local thickHits = 0

local heartbeatConn: RBXScriptConnection
heartbeatConn = RunService.Heartbeat:Connect(function()
	if not crate.Parent then
		heartbeatConn:Disconnect()
		return
	end

	local y = body.Position.Y
	if y < minY then
		minY = y
	end
	if y > maxY then
		maxY = y
	end

	local origin = checkpoint.Position + Vector3.new(1.2, 5, 0)
	local direction = Vector3.new(0, -10, 0)
	if Workspace:Raycast(origin, direction, thinParams) then
		thinHits += 1
	end
	if Workspace:Raycast(origin, direction, thickParams) then
		thickHits += 1
	end

	local triggered = false
	for _, player in Players:GetPlayers() do
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if root and root:IsA("BasePart") then
			if (root.Position - checkpoint.Position).Magnitude <= 6 then
				triggered = true
				break
			end
		end
	end

	ServerStorage:SetAttribute("HoverMinY", minY)
	ServerStorage:SetAttribute("HoverMaxY", maxY)
	ServerStorage:SetAttribute("ThinHits", thinHits)
	ServerStorage:SetAttribute("ThickHits", thickHits)
	if triggered then
		ServerStorage:SetAttribute("PlayerTriggered", true)
	end
end)
```

5. **Run the automated playtest loop.** Call `start_stop_play` → drive inputs (`user_keyboard_input`
   and/or `character_navigation` to a navmesh-reachable floor coordinate near the checkpoint) →
   assert `ServerStorage` attributes via `execute_luau` (`Server`) → verify visually with
   `screen_capture` (default for static frames) or `video_capture` in Play `Client` (`is_start:
   true` → hover motion → `is_start: false`, returning `status: "completed"`, `warnings: []`, and
   local `mp4` + `manifest.json` + `pts.json` paths — verified working in Studio `0.749.0.7491426`
   for inspecting motion smoothness or physics jitter) → `start_stop_play` to stop.

**Verification:** `execute_luau` (`Server`) confirms `HoverMinY < HoverMaxY`, `ThinHits == 0`,
`ThickHits > 0`, and `PlayerTriggered == true`; `get_console_output` reports 0 errors;
`screen_capture` (or `video_capture` for motion) shows the generated crate hovering cleanly above
the floor.

---

## Anti-patterns these examples exist to prevent

| Anti-pattern | What to do instead |
|---|---|
| Generating code and declaring the task done | Run the verification section. "It compiles" is not "it works" |
| Testing only the happy path | The validation exists for the unhappy path — fire junk at it |
| Matching a sample because the words look similar | Read **Not this** first; half these examples route elsewhere on a small detail |
| Writing a member name from memory | [Example #4](worked-examples-ops.md#4-look-up-an-api-you-are-not-certain-about). The dump is one `jq` away |
| Reading `Security` and ignoring `Capabilities` and `Tags` | All three gate whether your line runs |
| `multi_edit` on Client or Server, or without `script_read` | `Edit` datamodel only; `old_string` is exact-match |
| Quietly doing the insecure thing because the user asked | [Example #5](worked-examples-ops.md#5-refuse-and-redirect-a-request-that-breaks-the-trust-boundary) — name it, offer the alternative, let them decide |
