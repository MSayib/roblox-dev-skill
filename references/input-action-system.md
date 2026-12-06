# Input Action System (IAS)

> Released: June 11, 2026 (GA) · Updated for engine **`0.749.0.7491426`** (`2026-12-06`).
> Source: https://create.roblox.com/docs/input/input-action-system
>
> For DataModel layout, Rojo, Studio Script Sync, and `ConfigService`, see [`project-structure.md`](project-structure.md).

## Table of Contents

- [Overview & IAS vs CAS / UIS](#overview--ias-vs-cas--uis)
- [Enabling IAS](#enabling-ias)
- [Key Concepts & Engine 0.749 Additions](#key-concepts--engine-0749-additions)
- [Recommended Structure (Edit Time)](#recommended-structure-edit-time)
- [Code Examples](#code-examples)
- [Where an `InputContext` Registers](#where-an-inputcontext-registers)
- [Rebinding & Display UI](#rebinding--display-ui)
- [Foundation for Future Features](#foundation-for-future-features)

---

## Overview & IAS vs CAS / UIS

The **Input Action System (IAS)** is a declarative, data-driven action-mapping system: you define
*actions* at edit time and bind them to hardware inputs per device family, instead of handling raw
input events everywhere.

| System | Status (0.749) | Best For |
|---|---|---|
| **Input Action System (IAS)** (`InputContext` / `InputAction` / `InputBinding`) | **Recommended for new work** (GA June 2026) | Cross-platform gameplay/UI actions, priority/sinking contexts, rebinding, Server Authority, Character Controller Library |
| **`ContextActionService` (CAS)** | Not deprecated in 0.749 dump; docs note `BindAction()` and related binding methods are *"not recommended for new work and planned for deprecation"* | Existing codebases; keep working without rushing a rewrite |
| **`UserInputService` (UIS)** | Active (not deprecated) | Low-level device queries (`PreferredInput`, `TouchEnabled`, `KeyboardEnabled`), raw pointer/virtual input |

> **It does not deprecate `UserInputService` or remove `ContextActionService`.** Verified against
> the 0.740–0.749 dumps: neither service carries a `Deprecated` tag, and only a handful of
> individual members on them are deprecated. Write **new** input bindings with IAS (and read
> `get_roblox_skill("rbx-input-action-system")` when migrating existing input code).

---

## Enabling IAS

Select **Workspace** in the Explorer and set **`PlayerScriptsUseInputActionSystem`** to `Enabled` in
the Properties window. That is the only way to set it.

> ⚠️ **No script can set or even read this property.** That includes a plugin, the command bar,
> and MCP `execute_luau`. Until 0.742 it was `NotScriptable` and reading it failed with
> `PlayerScriptsUseInputActionSystem is not a valid member of Workspace "Workspace"`. Since 0.743 it
> is `RobloxScriptSecurity`, and in Studio 0.743.0.7431133 (re-tested in 0.744.0.7441077) a Script, a LocalScript and
> `execute_luau` each fail with `The current thread cannot read 'PlayerScriptsUseInputActionSystem'
> (lacking capability RobloxScript)`. Either way the answer is the same. Its type is `Enum.RolloutState` (`Default` / `Disabled` / `Enabled`), not a boolean.
> If an agent needs it changed, ask the user to flip it in Properties.

---

## Key Concepts & Engine 0.749 Additions

| Concept | Real class / member | Description |
|---|---|---|
| **Input context** | `InputContext` | The collection that holds related actions — e.g. a `PlayContext` for gameplay and a `NavContext` for menus. Toggle whole groups with `.Enabled`. `.Priority` (default `1000`) plus `.Sink` lets a high-priority context consume inputs before lower ones see them (an open inventory suppressing gameplay keys) |
| **Action** | `InputAction` | A named mechanic ("Sprint", "Shoot") decoupled from any key. Its `.Type` is an `Enum.InputActionType` |
| **Binding** | `InputBinding` | Which hardware input triggers the parent action. One per device family — **gamepad, keyboard/mouse, and touch** — for cross-platform support |
| **Handlers** | `.Pressed`, `.Released`, `.StateChanged` events | What fires when the action changes. There is **no** `Activated`/`Deactivated` |
| **Composite/analog input** | `Direction1D` / `Direction2D` / `Direction3D` types, with `InputBinding.Up`/`.Down`/`.Left`/`.Right` | WASD or a thumbstick collapsed into one directional action |
| **Binding display** | `InputAction.DisplayName` (0.740+), `InputAction.PreferredBinding` (read-only) + `InputActionLabel` | Shows the player the binding that matches their current device. Use these for rebinding UI — `GetInputBindings()` is `RobloxScriptSecurity` and **not callable from your code** |

### `Enum.InputActionType` (6 items in Engine 0.749)

`Enum.InputActionType` items are:
- **`Bool`** (default — press/release)
- **`Direction1D`**
- **`Direction2D`**
- **`Direction3D`**
- **`ViewportPosition`**
- **`CFrame`** *(added in engine `0.749.0.7491426`, tested across Plugin, Server, Client, and Actor on 2026-12-06)*

**There is no `Button` item.**

### IMU / Spatial `Enum.KeyCode` Additions (Engine 0.749)

Engine `0.749.0.7491426` added **9 new IMU / spatial `Enum.KeyCode` items** (tested across Plugin, Server, Client, and Actor on `2026-12-06`):
- Angular / rotation: `RotationRate`, `PitchRate`, `YawRate`, `RollRate`
- Acceleration / tilt / orientation: `LinearAcceleration`, `Gravity`, `PitchTilt`, `RollTilt`, `SpatialOrientation`

**Caveat (`0.749.0.7491426`):** `InputBinding:Recalibrate()` exists in the `0.749` API dump, but calling it in Studio `0.749.0.7491426` still errors `is not enabled` *(Studio, 2026-12-06)*. Do not call `Recalibrate()` yet.

### Delta Key Codes Report Velocities

**The delta key codes report a velocity, not a delta.** Per the `KeyCode` reference (2026-10-21),
`MouseWheel`, `TrackpadPinch` and `TouchPinch` give a `Direction1D` value, and `MouseDelta`,
`TouchDelta` and `TrackpadPan` give a `Direction2D` value, all **per second** (scroll units per
second for the wheel and trackpad pinch, pixels per second for the others). Measured in Studio
0.743.0.7431133 with a `Direction1D` action bound to `MouseWheel`: one simulated wheel notch
(MCP `user_mouse_input`) set the state to about `15` for about 0.066 s, then back to `0`; scrolling
down gave about `-15`. To count notches, integrate the value over time or read the sign; do not
add the raw value once per `StateChanged`.

### Analog Deadzones

`InputBinding.Deadzone` (`NumberRange`, default `0.1`–`1`, `Input` capability; added in engine `0.743`) is readable and writable from a `LocalScript`, though leave it at the default unless you verify its analog behavior for your controller target.

---

## Recommended Structure (Edit Time)

IAS is designed to be arranged at edit time, not built at runtime:

```text
ReplicatedStorage/
└── Inputs/                    (Folder)
    └── PlayContext            (InputContext — Priority 2000, Sink enabled)
        └── CharacterSprint    (InputAction — Type = Bool)
            ├── KeyboardBinding  (InputBinding — KeyCode = LeftShift)
            ├── GamepadBinding   (InputBinding — KeyCode = ButtonL3)
            └── TouchBinding     (InputBinding)
```

---

## Code Examples

### Connecting to Authored Actions

```luau
--!strict
-- StarterPlayerScripts/Controllers/SprintController.client.luau
--@skilltest: client
-- Assumes the hierarchy above was created in Studio (the documented workflow).
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local playContext = ReplicatedStorage:WaitForChild("Inputs"):WaitForChild("PlayContext")
local sprintAction = playContext:WaitForChild("CharacterSprint") :: InputAction

sprintAction.Pressed:Connect(function()
	-- Begin sprinting
end)

sprintAction.Released:Connect(function()
	-- Stop sprinting
end)

-- For analog / directional actions, read the value instead of listening for press:
local moveAction = playContext:WaitForChild("CharacterMove") :: InputAction
moveAction.StateChanged:Connect(function()
	local direction: Vector2 = moveAction:GetState()
	-- apply movement from direction
end)
```

### Building IAS Instances from Script

If you must build IAS instances from a script, use the exact class and property names below:

<!-- skilltest: prelude play-context; expect input-action-built -->
```luau
--!strict
local action = Instance.new("InputAction")
action.Name = "CharacterSprint"
action.DisplayName = "Sprint"            -- engine 0.740+: player-facing label for rebinding UI
action.Type = Enum.InputActionType.Bool  -- property is `Type`, NOT `ActionType`
action.Parent = playContext              -- parent is an InputContext, not a service

local binding = Instance.new("InputBinding")  -- class is `InputBinding`, NOT `InputActionBinding`
binding.KeyCode = Enum.KeyCode.LeftShift      -- set KeyCode directly; there is no `InputType`
binding.Parent = action
```

---

## Where an `InputContext` Registers

Measured 2026-11-07 (Studio 0.746.0.7461269) with one context per location, a Bool action in each, and
real key presses through MCP `user_keyboard_input`:

| The context is in | `Pressed` fired? |
|---|---|
| `ReplicatedStorage` | **Yes.** Author here: the same instance exists at edit time and at runtime |
| `Workspace` | Yes |
| `LocalPlayer.PlayerScripts`, copied from `StarterPlayerScripts` | Yes, on the copy |
| `LocalPlayer.PlayerGui`, copied from `StarterGui` | Yes, on the copy |
| The template left in `StarterPlayerScripts` or `StarterGui` | **No.** A script that connects to the template never hears anything |

`InputContext.Priority` defaults to `1000`; only the order between contexts matters. A mouse button is
`Enum.KeyCode.MouseLeftButton`, not `Enum.KeyCode.MouseButton1`, which errors (`MouseButton1 is not a
valid member of "Enum.KeyCode"`).

---

## Rebinding & Display UI

- **Player-facing action label:** set `InputAction.DisplayName` (engine 0.740+) so your settings screen can show localized/friendly names instead of raw instance names.
- **Showing the active key/button:** use `InputAction.PreferredBinding` (read-only) together with `InputActionLabel` to automatically display the glyph matching the player's active input device.
- **Rebinding:** update `InputBinding.KeyCode` on the client's `InputBinding` child and persist the chosen `Enum.KeyCode.Name` in the player's DataStore settings (validating against an allowlist on load). Remember `GetInputBindings()` is `RobloxScriptSecurity` and cannot be called from game scripts — iterate the `InputAction`'s `InputBinding` children directly.
- **Guided migration:** to convert existing `ContextActionService` or `UserInputService` bindings to IAS, read `get_roblox_skill("rbx-input-action-system")`.

---

## Foundation for Future Features

IAS underpins two newer systems:

- **Character Controller Library:** A modular, customizable character movement
  system built on IAS action definitions. Still a Studio beta (latest update:
  "[Studio Beta] Expanding the Character Controller Library", 2026-09-10; the guide pages say so
  too since 2026-11-04: enable it under Beta Features, then in Avatar Settings).
- **Server Authority:** Moves character state validation to the server; fully released
  2026-07-09, and its official setup requires `PlayerScriptsUseInputActionSystem` to be enabled
  (see `security-hardening.md`).

> **Migration:** When `PlayerScriptsUseInputActionSystem` is `Enabled`, the default
> character scripts automatically use IAS internally. Custom scripts that call
> `ContextActionService:BindAction()` or `UserInputService.InputBegan` continue
> to work — IAS does not remove these APIs, but new code should prefer IAS
> for forward compatibility.
