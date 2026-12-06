# Roblox Studio MCP Integration

> **Primary source (re-verified 2026-12-06, Studio 0.749.0.7491426):**
> https://create.roblox.com/docs/studio/mcp — raw markdown at
> `https://raw.githubusercontent.com/Roblox/creator-docs/main/content/en-us/studio/mcp.md`
> (updated `2026-11-24`) — and https://create.roblox.com/docs/studio/mcp-open-cloud for Open Cloud
> and MCP Permissions.
>
> Every tool description below is taken from that page or from the live tool schema of the
> installed server. Where the two disagree, both readings are given.

> **Companion reference:** For the **18 built-in `rbx-*` Studio skills** (routing, ownership,
> `rbx-ugc-validation`, and re-verified stale-step caveats) and **Open Cloud (`open_cloud_invoke`)
> & MCP Permissions**, see [mcp-skills-and-open-cloud.md](mcp-skills-and-open-cloud.md).

**This skill is not an MCP server.** It is a knowledge base that is *read by* an agent which
may also be connected to Roblox's own Studio MCP server. This skill ships no tools, no
transport, and no `execute` surface of its own. See [agent-safety.md](agent-safety.md) for what
that distinction means for the trust boundary.

## Table of Contents

1. [Overview](#overview)
2. [Setup](#setup)
3. [Tool Reference](#tool-reference)
4. [Recommended Workflows](#recommended-workflows)
5. [Best Practices](#best-practices)
6. [Corrections Log](#corrections-log)

Built-in `rbx-*` skills & Open Cloud: [mcp-skills-and-open-cloud.md](mcp-skills-and-open-cloud.md).

---

## Overview

The **Roblox Studio MCP server is built into Roblox Studio** and is the supported integration
path. It implements the Model Context Protocol, letting an AI client explore the DataModel,
write scripts, run Luau, and playtest inside your open Studio session.

Mechanics that matter when things break:

- It **runs as a local process on your machine** and speaks **`stdio` transport**. It is not a
  network service you point a URL at. On macOS the binary is
  `/Applications/RobloxStudio.app/Contents/MacOS/StudioMCP`; on Windows it is
  `%LOCALAPPDATA%\Roblox\mcp.bat`.
- All actions are **initiated by the client**, which sends a request down that channel into the
  running Studio session. Studio must be open, with the server enabled, or every call fails.

> **Migration note:** the previous standalone Rust server (`Roblox/studio-rust-mcp-server` on
> GitHub) is **archived** — verified 2026-09-25 via the GitHub API: `archived: true`, last push
> 2026-04-03. Do not install it, and do not follow guides that tell you to. Nothing needs to run
> as a separate process any more.

**Host-specific call convention — check yours before following either line.** In **Antigravity**,
tools are lazily loaded: read the schema from
`~/.gemini/antigravity/mcp/Roblox_Studio/<toolName>.json` first, then call via `call_mcp_tool`
with server name `Roblox_Studio`. In **Claude Code** there is no `call_mcp_tool` wrapper — tools
appear directly as `mcp__Roblox_Studio__<toolName>`, and some are deferred, in which case load
the schema with tool-search before calling.

**Two arguments are on effectively every call:**

- **`studio_id` — required, on every tool.** There is no "set active studio" tool and no session
  state; the target is an argument, not a mode. Call `list_roblox_studios` (it returns `id`,
  `name`, `placeId`, `mode`, `state`, `persistedToCloud`, and `universeId` or `file`) and pass
  the id you want each time. A forgotten or copy-pasted id silently drives the wrong place. Two
  instances with the same name are told apart by place ID; local places with no place ID are
  listed by name or file path.
- **`datamodel_type` (`Edit` / `Client` / `Server`) — required on the tools that take it.**
  `Edit` is the saved place. `Client` and `Server` exist **only while a playtest is running**.
  Call `get_studio_state` to see which are currently available. Note the asymmetry:
  `execute_luau` and `search_game_tree` accept all three, but **`multi_edit` accepts `Edit` only** —
  you cannot edit scripts through MCP while a playtest is running — and `character_navigation`,
  `user_keyboard_input`, `user_mouse_input`, and `video_capture` accept `Client` only. During a
  playtest `Edit` is refused: `Edit datamodel is not available in Play mode` (tested 2026-11-07).

**Two things this file will not claim:**

- **`ScriptDebuggerService` is `PluginSecurity`, so game code cannot reach it.** It does expose
  `AddBreakpoint`, `RemoveBreakpoint`, `ClearBreakpoints`, `Pause`, `Evaluate`, `GetStackTrace`,
  `GetThreads`, `GetVariables`, `GetRootVariables`, `SetExceptionBreakMode`, `OnStopped`,
  `Resumed` — but **every one of those members is `PluginSecurity`** (verified against the API
  dump). A Script or LocalScript calling them errors; only a plugin, the command bar, or
  `execute_luau` can. Roblox ships a first-party `rbx-debug` skill for exactly this — reach it
  through `get_roblox_skill("rbx-debug")` rather than improvising.
- **Studio Assistant "Planning Mode" is not exposed by any MCP tool**, and this file has never
  carried a source for it. Build nothing on it. For multi-step verification, drive
  `start_stop_play` + `get_console_output` / `screen_capture` / `video_capture` yourself, or hand
  the steps to the user.

---

## Setup

1. Open **Assistant** in Studio.
2. Click **…** → **Manage MCP Servers**.
3. Turn on **Enable Studio as MCP server**.

Then connect the client one of three ways, in this order of preference:

- **Quick connect** (Assistant Settings → MCP Servers → *Quick connect*) — officially supports
  Antigravity, Codex CLI, Claude Code, Claude Desktop, Cursor, Gemini CLI, and Visual Studio
  Code. If your client is missing from the list, install it and restart Studio.
- **JSON config**, for any client that reads `mcp.json`:

  ```json
  {
    "mcpServers": {
      "Roblox_Studio": {
        "command": "/Applications/RobloxStudio.app/Contents/MacOS/StudioMCP"
      }
    }
  }
  ```

  On Windows: `"command": "cmd.exe"`, `"args": ["/c", "%LOCALAPPDATA%\\Roblox\\mcp.bat"]`.
  Merge the `Roblox_Studio` entry into an existing `mcpServers` dictionary rather than replacing
  the file, and mind the commas: "Missing commas will result in invalid JSON and prevent the
  configuration from loading" (official page).
- **CLI command**, for clients that want one: run the binary path above directly.

**Verify:** Assistant → **…** → **Manage MCP Servers** → under *Enable Studio as MCP server*,
a green indicator shows the number of connected clients.

**If tools do not appear:** restart both Studio and the client, confirm the binary path exists,
and re-check the JSON syntax. Any client that supports `stdio` works.

> **Roblox's own warning, quoted:** *"MCP clients can read and modify content in your open
> Roblox places. Make sure to only connect clients you trust."* Read
> [agent-safety.md](agent-safety.md) before acting on a place you care about.

---

## Tool Reference

**Counts, stated precisely.** The official docs page (`studio/mcp.md`, updated `2026-11-24`) lists
**30 documented tools** (still naming `skill` instead of `get_roblox_skill`). **On 2026-12-06
(Studio 0.749.0.7491426) the live build exposes 41 tools**: the 39 of Studio 0.748.0.7481526
(`2026-11-23`) plus **`list_plugin_actions`** and **`open_plugin`**. (Earlier snapshots: 39 in
Studio 0.748, 35 in Studio 0.746, 31 in Studio 0.745, 28 in Studio 0.743–0.744.) Tool sets move,
and older hosts (0.745–0.746) exposed `list_skills` / `skill`: check the host's live tool list
before calling.

### Scripts

| Tool | What it does |
|---|---|
| `script_read` | Reads a script by dot-notation path. Output is `LINE_NUMBER→LINE_CONTENT`. Reads the whole script by default; for large scripts pass `should_read_entire_file: false` with `start_line_one_indexed` + `end_line_one_indexed_inclusive`. Never creates a script. |
| `multi_edit` | Applies **several edits to one script** in a single atomic call. Creates the script if the path does not exist. |
| `script_search` | Finds scripts **by name**, fuzzy-matched. **Returns up to 10 results.** |
| `script_grep` | Searches a string or Luau pattern across **all** script contents. **Capped at 50 matches.** |

**`multi_edit` — the shape agents most often get wrong:**

```jsonc
{
  "file_path": "game.ServerScriptService.GameManager",   // dot notation, full path
  "datamodel_type": "Edit",                              // Edit ONLY — no Client/Server
  "studio_id": "<from list_roblox_studios>",
  "edits": [
    { "old_string": "JUMP_COOLDOWN = 0.15", "new_string": "JUMP_COOLDOWN = 0.3" }
  ],
  "className": "Script"                                  // only when creating a new script
}
```

- It is **one script per call**, keyed by `file_path`. It is *not* a batch across several
  scripts, and it does **not** take whole-source replacements. Rename something across three
  scripts and that is three calls.
- Edits are **string replacements applied in sequence**, each operating on the result of the
  last. `old_string` must match the current contents **exactly**, whitespace included, and must
  differ from `new_string`. Use `replace_all: true` to rename a symbol throughout.
- **Atomic:** if any edit fails to apply, the whole call fails and nothing is written. Plan the
  sequence so edits do not invalidate each other.
- **Creating a script:** pass `className` (`Script`, `LocalScript`, `ModuleScript`) and make the
  first edit `old_string: ""` to set the initial content; later edits then behave normally.
- `script_read` first. A `multi_edit` written from a guessed `old_string` simply errors.

### Luau execution

| Tool | What it does |
|---|---|
| `execute_luau` | Runs Luau in Studio and **returns the result of the code, or the error**. Requires `datamodel_type`: `Edit`, `Client`, or `Server`. |

- Runs at **plugin / command-bar privilege**, not game privilege — it can reach
  `PluginSecurity` members that a Script cannot.
- **That privilege does not reach `NotScriptable` properties.** These are Properties-window-only
  settings such as `SandboxedInstanceMode`, `EnableSLIMAvatars` and `PlayerCharacterDestroyBehavior`
  on Workspace. No Luau can read or write them, so ask the user to change them in Studio rather
  than retrying. Measured in Studio 0.741.19.7411056: reading any of them from `execute_luau`
  fails with `<Name> is not a valid member of Workspace "Workspace"`. Check the member's `Tags`
  in `~/RobloxDocs/RobloxAPI/classes/<Class>.json`.
- **Nor does it reach `RobloxScriptSecurity`.** `PlayerScriptsUseInputActionSystem` has been
  `RobloxScriptSecurity` since 0.743 (`execute_luau` reading it fails with `lacking capability
  RobloxScript`); it remains a Properties-window setting.
- In `Edit` it operates on the saved place. In `Client` / `Server` it operates on the live
  playtest DataModel, which only exists while a playtest is running.
- **It returns values directly** (use `print()` + `get_console_output` for incremental progress).
- **No automatic timeout.** An infinite loop hangs Studio; split heavy work into ~1000-item
  chunks with `task.wait()` per chunk and parent each chunk before yielding.
- **A call that yields forever ends in `Request timeout`.** Measured 2026-11-07:
  `HeapProfilerService:ServerRequestDataAsync()` timed out in `Edit` (but returned in 0.4 s in
  Play `Server`). If a call times out, inspect what earlier lines already changed before retrying.
- **HTTP and data stores are gated for this tool.** See
  [mcp-skills-and-open-cloud.md → Open Cloud & MCP Permissions](mcp-skills-and-open-cloud.md#open-cloud-open_cloud_invoke--mcp-permissions).

### Data model exploration

| Tool | What it does |
|---|---|
| `search_game_tree` | Explores the instance hierarchy as a flat JSON array; filters by path, instance type, and keywords, with configurable depth. **`datamodel_type` is required.** |
| `inspect_instance` | Full detail on one instance: readable properties, custom attributes, and a summary of children/descendants. |
| `subagent` | Launches a specialized subagent for autonomous multi-step work. |

**`subagent` types are build-dependent — read the schema, do not hardcode.** Official docs name
`explore` and `playtest`; the live build advertised `explore`, `screen_capture`, and `unit_test`.
A subagent returns one final text summary and cannot be conversed with or nested.

### Playtesting

| Tool | What it does |
|---|---|
| `get_studio_state` | Current play state **and which datamodel types are available**. Call this before anything that takes `datamodel_type`. |
| `start_stop_play` | Starts or stops playtesting. |
| `get_console_output` | Reads the Studio output log. |
| `screen_capture` | Captures the viewport and returns image data (`capture_id` required, e.g. `ScreenCapture_1`). `camera_position` and `look_at_position` must be 3-element `[x, y, z]` arrays passed together (`look_at` errors). In `Edit` it captures the Studio viewport tab (and shows a dark backdrop if a non-viewport tab is focused); in `Play` it captures the live client game view. **Default for static visual checks.** |
| `video_capture` | Records playtest video in `datamodel_type: "Client"` (`is_start: true` then `false`), returning `recording_id`, `status` (`"completed"` / `"partial"`), artifact paths (`mp4` video, `manifest.json`, `pts.json`), and `warnings`. **Fixed in Studio 0.749.0.7491426** (tested `2026-12-06`, Play `Client`: returned `status: "completed"`, `warnings: []`, and local `mp4` + `manifest.json` + `pts.json` paths; previously errored `Target is not reachable (DMN_ID_PLAYCLIENT)` in `0.748.0.7481526`). Keep `screen_capture` as default for static checks and use `video_capture` for motion, stutter, timing, or flicker. |

### Studio plugin toggles (new in Studio 0.749)

| Tool | What it does |
|---|---|
| `list_plugin_actions` | Takes `studio_id`. Lists Studio toggle actions — plugin windows, settings, and tools — with each row's `dataModel`, `pluginType`, `pluginId`, `itemId`, Studio **label**, and on/off state. Pick a row by its **label** (not its IDs) and pass all four IDs to `open_plugin`. |
| `open_plugin` | Takes `plugin_id`, `item_id`, `studio_id`, plus optional `data_model`, `plugin_type`, and `open` (default `true`; `false` closes). Turns a Studio toggle action on or off (no-op if already in the requested state). **Built-in plugins only** (tested live `2026-12-06` opening and closing `Breakpoints`); cloud or local plugins still require setting their `PluginGuiService` widget's `Enabled` property via `execute_luau`. |

### Player input simulation

| Tool | What it does |
|---|---|
| `character_navigation` | Moves the player character to a position **or an instance path**, with a configurable speed multiplier (`datamodel_type: "Client"`). |
| `user_keyboard_input` | Sends ordered keyboard actions: key down, key up, key press, text input, or wait (`datamodel_type: "Client"`). Can target a specific UI instance. In Studio `0.749`, its `KeyCode` enum includes the 9 new 0.749 IMU/spatial `KeyCode`s. |
| `user_mouse_input` | Sends ordered mouse actions: move, click, button down/up, scroll, or wait (`datamodel_type: "Client"`). Can target instances or screen coordinates. |

### Assets and content generation

| Tool | What it does |
|---|---|
| `search_asset` | Searches the **Creator Store** (public) and **Creator Inventory** (user / group / universe), filterable by asset type, price, tags, and scope. Name the source and destination and get consent before inserting an asset whose `creatorId` differs from the place's owner. |
| `insert_asset` | Inserts an asset by numeric asset ID — models, meshes, images, audio, video, animations, packages. |
| `generate_mesh` | Generates a textured 3D mesh from a text prompt. Options: `maxTriangles` (12–20000), `size`, and `segmentation` (`auto`, `none`, or `explicit` with up to 8 `partNames`). |
| `generate_procedural_model` | Builds an object from primitive parts as a `ProceduralModel` with configurable attributes; accepts reference images and custom part schemas. |
| `generate_material` | Generates a material variant; returns `BaseMaterial` and `Name` (stored in an `AssistantMaterials` folder under `MaterialService`) to set on `BasePart.Material` and `BasePart.MaterialVariant`. |
| `generate_animation` | Generates R15+ animations from `textPrompt` or upscales an R6 animation (`inputAssetId`) to R15. Optional `duration` (1–30 s per schema; `studio/mcp.md` says up to 10 s) and `instance_path`. Uploads/modifies the rig. |
| `generate_scene` | **Undocumented.** Generates models/parts from `textPrompt` and/or `images` in an optional `boundingBoxPosition` / `boundingBoxSize` (`useMeshGen` default `true`) and **runs the generated script in the DataModel**. |
| `generate_avatar` | **Undocumented.** Generates a rigged R15 avatar from `textPrompt` (`pipelineName` `npc` / `modesty`, `dynamicHead`, `r15Plus`), **uploads it as a persistent asset** and inserts it into Workspace. Its description mentions `async`, **but the schema still has no `async` property in Studio 0.749**, so expect the call to block for several minutes. |
| `auto_setup_avatar` | **Undocumented.** Rigs a static Workspace Model (`instance_path`, or single selected Model) as an R15 avatar (`setup_type` `Platform` default, or `Development`). Schema says do not set Selection with `execute_luau`. Usually 3–5 minutes. |
| `wait_job_finished` | Waits for a background job (`jobId` from `async: true`) to reach `Completed` / `Failed` / `Cancelled`. Schema `timeout` defaults to 600 s, **capped at 45 seconds for external MCP clients** — loop while `status == "Running"`. |
| `store_image` | **Local file → URI.** Loads a png/jpg/jpeg from an absolute local path (**max 5 MB**) and returns an `IMAGEID_<id>` URI (e.g. `attachedImageUri` for `generate_procedural_model`). |
| `upload_image` | **HTTP URLs → asset IDs.** Uploads a *batch* of images **fetched from HTTP(S) URLs** and returns an `imagePath → assetId` map. Not interchangeable with `store_image`. |

### Documentation, skills, and feedback

| Tool | What it does |
|---|---|
| `http_get` | Fetches Roblox documentation **from an allowlist only** (`create.roblox.com/docs`, `github.com/Roblox/libmp`; URL must end in `.md` or be `llms.txt` — `llms-full.txt` and `openapi.json` are rejected). Use `query` + `context_lines` for token efficiency. *(Note: `github.com/Roblox/libmp/blob/….md` returns GitHub HTML; fetch `raw.githubusercontent.com/Roblox/libmp/main/…` with host fetch/`curl`, or use `get_roblox_skill("rbx-perf-profiling")`.)* |
| `list_roblox_skills` | Lists all **18** built-in `rbx-*` skills in Studio `0.749` (and any user skills). Read-only. *(Older 0.745–0.746 hosts exposed `list_skills`.)* |
| `get_roblox_skill` | Loads Roblox's first-party guide for a named `rbx-*` or user skill (`skill_name`, `studio_id`). *(Older 0.745–0.746 hosts and `studio/mcp.md` name `skill`.)* |
| `create_skill` | Creates and publishes a **user** skill (`skill_name`, `skill_description`, `skill_body`; may not start with `rbx-`). Account-scoped persistent state outside the place — ask before calling. |
| `edit_skill` | Renames or replaces the full body of a user-created skill (no diff; cannot edit `rbx-*` skills; no MCP delete tool — delete in **Assistant Settings → Skills**). Ask before calling and read with `get_roblox_skill` first. |
| `submit_feedback` | Sends feedback **about Roblox Studio and its MCP tools only** — never about the user's game or user (`feedback` ≤4000 bytes, `studio_id`). One specific issue per call; **never** send source code, PII, or credentials; do not call if the user opted out; report in one short sentence after succeeding. |
| `open_cloud_invoke` | Calls `https://apis.roblox.com` endpoints using short-lived Studio-scoped tokens (no API key). See [mcp-skills-and-open-cloud.md](mcp-skills-and-open-cloud.md#open-cloud-open_cloud_invoke--mcp-permissions). |

> For the complete **18 built-in `rbx-*` skills routing & stale-step verification matrix**
> (including the new `rbx-ugc-validation` skill) and **Open Cloud / MCP Permissions**, see
> [mcp-skills-and-open-cloud.md](mcp-skills-and-open-cloud.md).

### Session management

| Tool | What it does |
|---|---|
| `list_roblox_studios` | Lists connected Studio instances with `id`, `name`, `mode` (`Edit`/`Play`), `state`, `persistedToCloud`, and `placeId`, `universeId`, or `file` depending on how the place is saved. |
| `save_place` | Saves the open place (`studio_id`, optional `notes` version-history label, ignored for local `.rbxl`/`.rbxlx` files). Works with Roblox places (**including Team Create**) and local files. Returns `status`: `Saved`, `NotNeeded`, `NeedsUserAction` (requires a first manual save via dialog if never saved, then later calls work), `Busy`, or `Failed`. **Never publishes.** Call only when requested — each save to Roblox creates a version-history entry. |

### Present in this build but undocumented officially

| Tool | What it does |
|---|---|
| `generate_texture` | **Re-textures an existing** MeshPart or Model from `textPrompt` (optional `hintImage`; `model` `Fast` 1K diffuse or `Quality` 4K PBR single MeshPart only) and **replaces the source in place**. Duplicate the source first if the original should be kept. |
| `segment_mesh` | Splits an existing **single `MeshPart`** into up to **5** named `parts` and inserts the result as a **new Model next to the source**. Passing a multi-MeshPart `Model` fails with `Studio.Assistant.SegmentMesh.SegmentRequiresSingleMeshPart`. |

> Treat undocumented tools as unsupported: they may change or vanish without a release note (for
> example, `list_plugin_guis` and `capture_plugin_gui` appeared in Studio 0.742 and were removed in
> 0.743+).

### Known tool defect

> **`script_grep` line numbers need confirming.** Measured 2026-09-06: it placed a match 15 lines
> off from `script_read`. Use `script_grep` to find *which* script holds a string, then
> `script_read` to find *where*. Do not feed a `script_grep` line number into an edit.

---

## Recommended Workflows

### 1. Read-Before-Write

```text
1. list_roblox_studios  →  get the studio_id once, and reuse it deliberately
2. get_studio_state     →  confirm Edit is available (multi_edit needs it)
3. search_game_tree     →  find the relevant services / folders
4. script_search        →  locate the target script (≤10 fuzzy results)
5. script_read          →  read current source, with real line numbers
6. multi_edit           →  exact-match edits, one script per call
```

**Why:** `multi_edit` matches `old_string` verbatim, and blind whole-script rewrites break
references and discard work done outside the agent session.

### 2. Test-After-Change

```text
1. multi_edit            →  apply changes (Edit datamodel)
2. get_console_output    →  catch syntax / load errors before playing
3. start_stop_play       →  begin playtest
4. get_console_output    →  runtime errors and print output
5. screen_capture        →  visual check (optional; use video_capture for motion/flicker)
6. start_stop_play       →  stop playtest
```

### 3. Debug Loop

```text
1. get_console_output    →  read the error and stack trace
2. script_read           →  read the offending script
3. execute_luau          →  query live state (datamodel_type: Server or Client)
4. start_stop_play       →  STOP the playtest first
5. multi_edit            →  apply the fix (Edit datamodel only)
6. start_stop_play       →  restart and confirm via get_console_output
```

> **Step 4 is mandatory.** `multi_edit` accepts `datamodel_type: "Edit"` only. Inspecting live
> state with `execute_luau` in `Server` / `Client` during Play is fine.

### 4. Legacy Pattern Detection

```text
1. script_grep("spawn(")     →  find legacy spawn calls (≤50 matches, verify line numbers)
2. script_grep("wait(")      →  …and legacy wait (also matches task.wait — read before replacing!)
3. script_grep("delay(")     →  …and legacy delay
4. script_read (each hit)    →  confirm the real location and context
5. multi_edit                →  one call per script, replace_all where unambiguous
6. start_stop_play           →  verify nothing broke
```

### 5. Read Roblox's Own Skill First

For debugging, device-form-factor UI testing, MicroProfiler or heap analysis, scene analysis,
streaming, analytics, Open Cloud, permissions, `ProcessReceipt` audits, or UGC validation, call
`list_roblox_skills` and then `get_roblox_skill` with the matching `rbx-*` name before hand-rolling
an approach. Cross-check their steps against the **18-skill matrix** in
[mcp-skills-and-open-cloud.md](mcp-skills-and-open-cloud.md#18-built-in-rbx--skills-routing--stale-step-matrix)
before executing (e.g., pass `studio_id` instead of phantom `set_active_studio`, and
`get_roblox_skill` instead of `skill`).

### 6. Concept-Image & Generative Asset Pipeline

```text
1. store_image                →  local png/jpg/jpeg (≤5 MB) → IMAGEID_<id> (~3 s; NOT upload_image)
2. generate_procedural_model  →  attachedImageUri + async: true; segmentation auto/none/explicit (≤8 partNames) (~101–107 s)
   OR generate_mesh           →  maxTriangles (12–20000), size {x,y,z}, async: true (~99 s)
   OR generate_material       →  baseMaterial + materialPattern + async: true (~24 s → BaseMaterial + Name)
   OR generate_scene          →  images / textPrompt + boundingBox* + useMeshGen; runs script in DataModel (~80 s)
3. wait_job_finished          →  poll jobId in a loop while status == "Running" (45 s per-call cap for external clients)
4. Post-process (optional):
   - generate_texture         →  DUPLICATE target first (replaces in place; Fast ~62 s, Quality single MeshPart only)
   - segment_mesh             →  target a SINGLE MeshPart (~41 s, ≤5 parts; multi-MeshPart Model fails SegmentRequiresSingleMeshPart)
   - generate_animation       →  textPrompt or R6 inputAssetId, duration 1–30 s, instance_path (uploads/modifies rig)
5. Inspect & verify           →  search_game_tree / inspect_instance / screen_capture
```

### 7. Automated Playtest, Input & Physics/Visual Verification

```text
1. get_studio_state       →  confirm Edit is ready, then start_stop_play (start playtest)
2. Drive inputs (Client)  →  character_navigation (navmesh-reachable target), user_keyboard_input, or user_mouse_input
3. Assert state           →  execute_luau (Server & Client): read ServerStorage attributes or return structured tables
                             directly instead of relying on LogService / get_console_output (512-line truncation)
4. Visual verification    →  screen_capture (default for static checks) OR video_capture in Play Client
                             (is_start: true → action → is_start: false; returns mp4 + manifest.json + pts.json
                             for motion, stutter, timing, or flicker — verified working in Studio 0.749.0.7491426)
5. start_stop_play        →  stop playtest before any multi_edit fix
```

**Observed caveats:**
- `character_navigation` fails with `Can not find a route to the destination` when the target lacks
  a walkable navmesh path from spawn; verify terrain/floor continuity before navigating.
- In `Edit`, `screen_capture` requires `[x, y, z]` arrays for `camera_position` and
  `look_at_position` passed together, and captures a dark backdrop if a non-viewport tab is focused.

---

## Best Practices

### General

- **One logical change per `multi_edit` call.** Easier to verify, easier to roll back.
- **Always read before writing** — with `multi_edit` this is a hard requirement.
- **Check `get_studio_state` before anything that takes `datamodel_type`.**
- **Pin the `studio_id` deliberately** via `list_roblox_studios`; nothing warns if you target the
  wrong open Studio window.

### Performance

- **Batch edits to the same script** into one `multi_edit` call.
- **Use `http_get`'s `query`** instead of pulling whole doc pages into context.
- **Avoid large `execute_luau` loops** without `task.wait()` yields — Studio may freeze.

### Safety

Summary only — the full threat model is in [agent-safety.md](agent-safety.md).

- **`execute_luau` is the command bar.** Plugin-level privilege, no timeout, no undo guarantee, no
  dry-run.
- **Never delete services** (`Workspace`, `ReplicatedStorage`, …) and never `game:ClearAllChildren()`.
- **Confirm the target place before the first mutation**, especially with several Studio windows open.
- **Don't overwrite work you have not read.**

### Debugging

- **`execute_luau` returns its result** — use return values first; add `print()` +
  `get_console_output` for progressive output.
- **Check `get_console_output` after every change** for warnings and deprecation notices.
- **Use `inspect_instance`** rather than guessing defaults (e.g., `BasePart.Anchored` defaults to `false`).

---

## Corrections Log

Errors that were in this file (or shifted across Studio builds) and are now fixed:

| Wrong / superseded claim | Reality | Verified |
|---|---|---|
| `run_as_job` is a tool | **No such tool.** Async is a per-tool `async: true` argument returning a `jobId`; `wait_job_finished` consumes it. | Docs + live schemas, 2026-09-25 |
| `multi_edit` edits multiple scripts with `{scriptPath, newSource}` or works during Play | **One script per call** (`file_path` + `edits[{old_string, new_string, replace_all}]`), atomic, **`Edit` datamodel only**. | Live schema + docs |
| "MCP tools do not return Luau values directly" | `execute_luau` **returns the result or the error**. | Live schema + docs |
| `upload_image` uploads a local image file | Uploads a **batch from HTTP(S) URLs** → assetId map. Local files use `store_image` → `IMAGEID_` URI (≤5 MB). | Live schemas |
| `http_get` fetches any URL | **Allowlisted** to Roblox docs domains; must end in `.md` or be `llms.txt` (`llms-full.txt` / `openapi.json` rejected). | Live schema |
| `list_plugin_guis` / `capture_plugin_gui` exist | Appeared in Studio 0.742, **removed in 0.743+**. Replaced in 0.749 by `list_plugin_actions` + `open_plugin` (for toggling built-in Studio plugins). | Live tool list, 2026-10-17 & 2026-12-06 |
| `list_skills` / `skill` as primary names | Renamed to **`list_roblox_skills`** / **`get_roblox_skill`** in Studio 0.748+ (older 0.745–0.746 hosts and `studio/mcp.md` still show old names). | Live schemas, 2026-11-23 |
| `segment_mesh` works on any `Model` | Studio 0.748 fails on a multi-MeshPart `Model` with `SegmentRequiresSingleMeshPart`; pass a single `MeshPart`. | Studio 0.748.0.7481526 |
| `wait_job_finished` waits up to 600 s in one call | Schema `timeout` defaults to 600 s, **capped at 45 s per call for external MCP clients**; loop while `status == "Running"`. | Live schema + Studio 0.748 |
| `video_capture` fails in Play `Client` (`Target is not reachable`) | **Fixed in Studio 0.749.0.7491426:** `is_start: true` → `false` in Play `Client` returned `status: "completed"`, `warnings: []`, and local `mp4` + `manifest.json` + `pts.json` paths (it had failed in 0.748.0.7481526). | Studio 0.749.0.7491426, 2026-12-06 |
| 39 live tools / 17 `rbx-*` skills (Studio 0.748) | **41 live tools** (`+list_plugin_actions`, `+open_plugin`; **30** in `studio/mcp.md` `2026-11-24`) and **18 `rbx-*` skills** (`+rbx-ugc-validation`) in Studio `0.749.0.7491426`. | Live schemas + Studio 0.749, 2026-12-06 |
| `set_active_studio` is a tool | Does not exist. Targeting is per call via `studio_id`. | Official docs |
