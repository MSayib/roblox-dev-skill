# File Formats & Asset Management

> **Source:**
> https://create.roblox.com/docs/projects/place-files ·
> https://create.roblox.com/docs/studio/importer ·
> https://create.roblox.com/docs/projects/assets ·
> https://create.roblox.com/docs/projects/assets/manager ·
> https://create.roblox.com/docs/projects/assets/packages ·
> https://create.roblox.com/docs/projects/external-tools

## Table of Contents

1. [1. Roblox Native File Formats](#1-roblox-native-file-formats)
2. [2. Saving & Exporting](#2-saving--exporting)
3. [3. Importing / Inserting](#3-importing--inserting)
4. [4. Universal Importer Settings (3D Models)](#4-universal-importer-settings-3d-models)
5. [5. Asset Management](#5-asset-management)
6. [6. Place File Troubleshooting](#6-place-file-troubleshooting)
7. [7. Auto-Recovery Files](#7-auto-recovery-files)
8. [8. External Tools & File Mapping (Rojo)](#8-external-tools--file-mapping-rojo)
9. [9. Community Specifications](#9-community-specifications)
10. [Quick Reference: All Supported File Types](#quick-reference-all-supported-file-types)

---

## 1. Roblox Native File Formats

### Place Files (Entire Game Level)

| Format | Type | Description |
|--------|------|-------------|
| `.rbxl` | Binary | Standard compact format for saving entire game places. Smaller on disk, not human-readable. **Default save format.** |
| `.rbxlx` | XML | Human-readable XML format for places. Larger on disk but useful for version control (diff-friendly). |

**Key Facts:**
- Roblox supports places up to **100 MB** (104,857,600 bytes)
- The data uploaded to Roblox is slightly smaller than the `.rbxl` file — export to `.rbxl` to gauge size
- Studio uploads place data when you **Save to Roblox** or **Publish to Roblox**
- For local copies: **File → Save to File** or **File → Download a Copy**

### Model Files (Individual Assets / Groups)

| Format | Type | Description |
|--------|------|-------------|
| `.rbxm` | Binary | Standard compact format for individual models, scripts, or asset groups. |
| `.rbxmx` | XML | Human-readable XML format for models. Useful for inspecting model internals or version control. |

**Key Facts:**
- Models can contain any hierarchy: Parts, MeshParts, Scripts, Folders, etc.
- `.rbxm` files are the most common format for sharing models between projects
- Community addons, pre-built systems, and marketplace downloads often come as `.rbxm`

### When to Use Binary vs XML

| Scenario | Recommended | Why |
|----------|-------------|-----|
| Normal development & saves | `.rbxl` / `.rbxm` | Compact, fast to load/save |
| Git/version control (Rojo, etc.) | `.rbxlx` / `.rbxmx` | Human-readable diffs |
| Sharing models between projects | `.rbxm` | Standard exchange format |
| Debugging file internals | `.rbxmx` / `.rbxlx` | Can open in text editor |
| Automated CI/build pipelines | Either | Rojo can produce both |

#### Binary Compression: ZSTD vs LZ4

The Roblox binary format (`.rbxl`/`.rbxm`) compresses data **per chunk**. Two
algorithms are supported:

| Algorithm | Magic Bytes | Status |
|-----------|------------|--------|
| ZSTD | `28 B5 2F FD` | **Current default**: every compressed chunk of a place Studio saved in August 2026 used it (when Studio switched is not documented) |
| LZ4 | (no magic) | **Legacy** — older files and some tools still use LZ4 |

**Why this matters for tooling:**
- `rbx_binary` (Rust) defaults to LZ4 when writing — produces files **72% larger**
  than Studio output. Explicitly use `CompressionType::Zstd` when writing.
- Detection: check first 4 bytes of each chunk payload for ZSTD magic `28 B5 2F FD`;
  anything else is LZ4.
- `rbx-dom` (Rust): ✅ supports both ZSTD and LZ4
- `rbxfile` (Go): ⚠️ LZ4 only — will fail on ZSTD chunks

> Measured on `Starship.rbxl` (saved 2026-08-09; recounted 2026-10-11): 2,983 chunks ZSTD, plus the
uncompressed `END` chunk.
> Rewriting with LZ4 default: 2.9 MB → 5.0 MB (+72%).

---

## 2. Saving & Exporting

### Save/Export Place File
1. **File → Save to File** — saves current place locally
2. **File → Download a Copy** — creates a copy without changing the working file
3. Choose `.rbxl` (binary) or `.rbxlx` (XML) format

### Save/Export Model
1. Select object(s) in the **Explorer** window
2. Right-click → **Save to File...**
3. Choose `.rbxm` (binary) or `.rbxmx` (XML) format
4. Choose destination on disk

> **Note:** If "Save to File" is missing from the context menu, check
> **File → Beta Features** and ensure "Next Gen Studio Preview" is disabled —
> this has been known to hide certain context menu options in some versions.

---

## 3. Importing / Inserting

### Import Roblox Models (.rbxm / .rbxmx)

**Method 1 — Drag and Drop (simplest):**
- Drag the `.rbxm` file from Finder/Explorer directly into the 3D viewport or Explorer panel

**Method 2 — Insert from File:**
1. Right-click in the **Explorer** panel (on Workspace or target parent)
2. Select **Insert from File...**
3. Browse to the `.rbxm` or `.rbxmx` file
4. Click **Open**

**Method 3 — Via MCP (programmatic):**
```lua
-- The insert_asset MCP tool can insert assets by ID
-- For local .rbxm files, use drag-and-drop or Insert from File
```

### Import 3D Meshes (Universal Importer)

> **Studio MCP workflows for 3D, UGC & concept-image assets:**
> - **Importing from Blender / Maya / local `.fbx` / `.gltf` via MCP:** call
>   `get_roblox_skill("rbx-import-asset")` (from `list_roblox_skills`) before uploading — the
>   importer alters scale, rotation, colors, and anchoring, and Open Cloud uploads require an
>   approved directory (`mcp-skills-and-open-cloud.md`).
> - **Validating or fixing UGC accessories, body parts, and full bodies before upload:** call
>   `get_roblox_skill("rbx-ugc-validation")` (new in Studio `0.749`; see
>   `mcp-skills-and-open-cloud.md`) — `/validate-ugc` is report-only and `/fix-ugc` edits only a
>   `<Name>_fixed` copy (never edits originals, never uploads/publishes). Cannot validate makeup,
>   emotes, animations, or classic shirts/pants.
> - **Generating 3D objects, PBR materials, textures, or animations from concept images:** see
>   Workflow #6 (*Concept-Image & Generative Asset Pipeline*) in `references/mcp-integration.md`
>   (`store_image` → `generate_procedural_model` / `generate_mesh` / `generate_material` /
>   `generate_texture` duplicate-first / `segment_mesh` single `MeshPart` / `generate_animation` +
>   `wait_job_finished` loop).

The **Universal Importer** handles all third-party 3D asset imports.

**Access methods:**
- **File → Import**
- **Ribbon Bar → Import button**
- **Keyboard:** `Cmd+M` (Mac) or `Ctrl+M` (Windows)
- **Asset Manager → Import button** (routes to Universal Importer)

**Supported 3D formats:**

| Format | Features |
|--------|----------|
| `.fbx` | Hierarchies, rigging, skinning, animation, PBR textures, vertex colors, cage meshes. **Recommended for complex assets.** |
| `.gltf` / `.glb` | Same features as FBX. Open standard format. glTF text + separate files, glb single binary. **Recommended for complex assets.** |
| `.obj` | Static geometry only. No rigging/animation/hierarchy. Best for simple static meshes. |

**glTF imports with a different hierarchy than FBX** (Importer page, 2026-10-21), so code that
walks an imported model must not assume one shape:

| | `.fbx` | `.gltf` / `.glb` |
|---|---|---|
| Mesh | a `MeshPart` directly inside the top-level `Model` | a `Model` inside the top-level `Model`, holding **one `MeshPart` per glTF primitive** |
| Cage meshes | a `WrapLayer` inside the `MeshPart` | the `WrapLayer`, plus an extra `Model` per inner and outer cage node (safe to delete) |

When a glTF node and its mesh share a name (`Cover`), one of them gets a `_Node` suffix
(`Cover_Node`). Find parts with `FindFirstChild(name, true)` or by class, not by a fixed path.

### Import Images

| Format | Notes |
|--------|-------|
| `.png` | Recommended. Supports transparency. |
| `.jpg` | Smaller file size, no transparency. |
| `.gif` | Accepted by the Importer (official page). Whether an animated GIF plays is not documented and was not tested here. |
| `.tga` | Common from 3D tools. Supports alpha. |
| `.bmp` | Legacy format. Largest file size. |

**Uses:** Textures, decals, UI image labels, mesh textures, custom materials, special effects.

#### Modern Decal & Texture Capabilities (v736+)
- **Emissive Decals**: Decals now support `EmissiveMaskContent`, `EmissiveStrength`, and `EmissiveTint` for glowing surfaces, neon signage, and futuristic sci-fi displays without extra light sources. Documented on the `Decal` page since 2026-10-22: the mask is a grayscale image (white glows, black does not) and assigning one makes the decal PBR. A Script can set `EmissiveStrength` and `EmissiveTint`, but writing `EmissiveMaskContent` fails `lacking capability Plugin` (Studio 0.745), so set the mask in the Properties window.
- **Runtime Asset Creation**: `AssetService.CreateDecalAsync` and `AssetService.CreateTextureAsync` enable dynamic creation of decals and textures from buffer/image data at runtime.

### Import Audio

| Format | Notes |
|--------|-------|
| `.mp3` | Most common. Good compression. |
| `.ogg` | Open format. Good quality/size ratio. |
| `.wav` | Uncompressed. High quality, large file. |
| `.flac` | Lossless compression. |

**Constraints:**
- Single track/stream only
- Max **20 MB** file size
- Max **7 minutes** duration
- Sample rate **48 kHz or lower**

### Import Video

| Format | Notes |
|--------|-------|
| `.mp4` | Standard video format. |
| `.mov` | Apple QuickTime format. |

Must meet requirements documented at `https://create.roblox.com/docs/ui/video-frames`.

---

## 4. Universal Importer Settings (3D Models)

When importing 3D models, the Importer provides these key settings:

### File General
| Setting | Default | Description |
|---------|---------|-------------|
| Import Only As Model | Enabled | Imports as single asset even with multiple children |
| Upload to Roblox | Enabled | Adds to Toolbox & Asset Manager. Disable for local-only testing |
| Import as Package | Disabled | Creates a reusable, auto-updating package |
| Add to Workspace | Enabled | Inserts into Workspace and grants experience permission |
| Anchored | Disabled | Sets `Anchored = true` on all imported MeshParts |
| Scale Unit | Studs | Units the model was built in (Studs, Meters, Centimeters, etc.) |
| Merge Meshes | Disabled | Merges all MeshParts into a single MeshPart |

### Rig Settings (if rigging data detected)
| Setting | Options | Description |
|---------|---------|-------------|
| Rig Type | R15, Custom, No Rig | Type of rig association |
| Rig Scale | Default, Rthro, Rthro Narrow | Body type scaling for R15 rigs |
| Validate UGC Body | — | Opens Avatar Setup tool after import (via MCP, run `get_roblox_skill("rbx-ugc-validation")` for pre-upload checks) |

---

## 5. Asset Management

### Asset Manager
- Access: **View → Asset Manager**
- Manage all assets in the current experience: images, meshes, audio, video, packages
- Bulk import via Import button (routes to Universal Importer)
- Right-click assets for options: Copy ID, Insert, Rename

### Packages
- Reusable asset hierarchies that auto-update across experiences
- Create: right-click object → **Convert to Package**
- Publish updates: right-click package → **Publish**
- All instances of a package update when the source is published
- Great for shared UI components, modules, or prefab models
- Docs: `https://create.roblox.com/docs/projects/assets/packages`

### Asset Privacy
- All imported assets enter a **moderation queue**
- Assets must be approved before visible to others in published experiences
- Use **Asset Privacy** settings to control who can use your assets
- Docs: `https://create.roblox.com/docs/projects/assets/privacy`

### Creator Store
- Browse and insert community/Roblox-made assets
- Access: **View → Toolbox** or visit `https://create.roblox.com/store`
- Includes models, plugins, images, meshes, audio, video

#### MeshContent — New-Generation Asset Reference

Roblox is migrating asset reference properties to `Content`-typed properties with
new names:

| Legacy Name | New Name | Parent Class |
|-------------|----------|-------------|
| `MeshId` | `MeshContent` | `MeshPart` |
| `SoundId` (`Sound`), `Asset` (`AudioPlayer`) | `AudioContent` | `Sound` / `AudioPlayer` |
| `AnimationId` | `AnimationContent` | `Animation` |
| `TextureID` / `Texture` | `TextureContent` | `Decal` / `MeshPart` |

The two names are one value: in Studio 0.743.0.7431133 (from `execute_luau`), writing
`Sound.AudioContent` changed `SoundId` and the reverse, and writing `AudioPlayer.AudioContent`
changed `AudioPlayer.Asset`. **`AudioPlayer` has no `SoundId`** (indexing it errors "is not a
valid member"); an earlier version of this table listed `SoundId` for both classes. Both
`AudioContent` properties carry the `Hidden` tag in the 0.743 dump, which keeps them out of the
Properties window; 0.744 removed it. In Studio 0.744.0.7441077, writing `Sound.AudioContent`
still sets `SoundId`.

**Important for asset scanning:** which name a file stores is not documented, so check both.
Measured on `Starship.rbxl` (saved by Studio 2026-08-09): its PROP chunks use the **legacy** names
(`MeshId`, `TextureID`, `SoundId`, `AnimationId`, `Image`) and one `*Content` name,
`EmissiveMaskContent`, which has no legacy twin. A scanner that only knew the `*Content` names
would have found almost nothing in it.

**Three URI forms** found in real files:
```
rbxassetid://113094071486363
https://assetdelivery.roblox.com/v1/asset/?id=865...
http://www.roblox.com/asset/?id=507770677
```

---

## 6. Place File Troubleshooting

If you hit the **100 MB place file limit**:

### Safety Check
- Inspect models and scripts for **obfuscated/unclear text** — may be malicious backdoors
- These don't compress well and bloat file size
- Report suspicious models from Creator Store

### Redundant Parts
- Export place → note size → remove suspect models → compare sizes
- Look for duplicate parts (same size, shape, position)
- Look for redundant `SurfaceAppearance` or texture instances

### Simplify Terrain
- Horizontal layers compress better than sloped layers
- Check for messy holes or misplaced water under surfaces (View → Show Wireframe Rendering)
- Community plugins exist for terrain optimization

### Collision Fidelity
- `Box` and `Hull` are more memory-efficient than default
- Select meshes → Properties → change `CollisionFidelity` as appropriate

### Teleports
- Break large places into multiple smaller places linked by `TeleportService`
- Serialization/upload happens per-place

---

## 7. Auto-Recovery Files

Studio automatically generates recovery files when saves fail.

| OS | Path |
|----|------|
| **Windows** | `C:\Users\<Username>\AppData\Local\Roblox\RobloxStudio\AutoSaves` |
| **Mac** | `/Users/<username>/Library/Application Support/Roblox/RobloxStudio/AutoSaves/` |

- With **collaboration enabled**: Studio keeps last 3 save attempts
- Without collaboration: frequency depends on **Auto-Recovery** setting in Studio Settings

---

## 8. External Tools & File Mapping (Rojo)

When using **Rojo** or similar external tools, file extensions map to Roblox types:

| File Extension | Roblox Type |
|----------------|-------------|
| `*.server.luau` | Server Script |
| `*.client.luau` | Client LocalScript |
| `*.luau` | ModuleScript |
| `default.project.json` | Rojo project configuration |

Rojo can produce both `.rbxl` and `.rbxlx` files via `rojo build`:

```bash
# Build binary place file
rojo build -o game.rbxl

# Build XML place file (version-control friendly)
rojo build -o game.rbxlx
```

For more on external tools: `https://create.roblox.com/docs/projects/external-tools`

---

## 9. Community Specifications

Roblox does **not** publish official binary format specs. Community resources:

| Resource | URL | Description |
|----------|-----|-------------|
| rbx-dom | `https://github.com/rojo-rbx/rbx-dom` | Binary format documentation by Rojo team |
| RobloxAPI/spec | `https://github.com/RobloxAPI/spec` | Reverse-engineered format specifications |

These are primarily useful for building third-party tooling, not for day-to-day development.

---

## Quick Reference: All Supported File Types

| Category | Formats | Import Method |
|----------|---------|---------------|
| **Places** | `.rbxl`, `.rbxlx` | File → Open from File |
| **Models** | `.rbxm`, `.rbxmx` | Drag-and-drop, Insert from File |
| **3D Meshes** | `.fbx`, `.gltf`, `.glb`, `.obj` | Universal Importer (File → Import) |
| **Images** | `.png`, `.jpg`, `.gif`, `.tga`, `.bmp` | Universal Importer |
| **Audio** | `.mp3`, `.ogg`, `.wav`, `.flac` | Universal Importer |
| **Video** | `.mp4`, `.mov` | Universal Importer |
| **Luau Scripts** | `.luau`, `.server.luau`, `.client.luau` | Rojo / Script Sync |
