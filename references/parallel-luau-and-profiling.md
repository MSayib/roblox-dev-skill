# Parallel Luau & Performance Profiling

> **Source**: Roblox official multithreading and profiling documentation  
> https://create.roblox.com/docs/en-us/scripting/multithreading  
> https://create.roblox.com/docs/en-us/performance-optimization/microprofiler  
> https://create.roblox.com/docs/en-us/performance-optimization
>
> For part counts, mesh/collision fidelity, rendering, streaming, script optimization, object pooling,
> `RaycastParams.Margin`, and `CollectionService:CreateCollection`, see [`performance-optimization.md`](performance-optimization.md).

## Table of Contents

1. [Parallel Luau with Actors](#1-parallel-luau-with-actors)
2. [MicroProfiler & LibMP](#2-microprofiler--libmp)
3. [Scene Cost Analysis (`SceneAnalysisService`)](#3-scene-cost-analysis-sceneanalysisservice)
4. [Luau Heap Profiling (`HeapProfilerService`)](#4-luau-heap-profiling-heapprofilerservice)
5. [Device & Network Testing](#5-device--network-testing)

---

## 1. Parallel Luau with Actors

### Actors as Unit of Parallel Execution

`Actor` instances (an `Actor` is a `Model`: `Actor` → `Model` → `PVInstance` → `Instance`) are the unit of execution isolation.
Scripts under different Actors can run on multiple CPU cores simultaneously.

- Scripts under the **same Actor** always execute sequentially with respect to each other
- Scripts under **different Actors** can run in true parallel
- Actors should be placed in appropriate containers or replace top-level entities (NPCs)

### Fixed-step parallel callbacks

`RunService:BindToSimulationParallel(fn, frequency?, priority?)` and `BindToAnimationParallel` run a
callback in parallel without you calling `task.desynchronize()`. They refused until 0.746.0.7461264
and work since (*tested* 2026-11-07, Studio 0.746.0.7461269; unchanged in 0.749). The calling script must be under an
`Actor`: from a plain Script they fail `The calling script must be rooted under an Actor.` Inside the
callback, reading `part.Position` works and writing fails `Property BasePart.Transparency is not safe
to write in parallel`, like any other parallel code.

### `task.desynchronize()` / `task.synchronize()`

By default, code under Actors still runs serially. You must explicitly switch to parallel.
**The Script must be a descendant of an `Actor`**: outside one, `task.desynchronize()` and
`ConnectParallel` fail ("Scripts that connect in parallel must be rooted under an Actor", seen in
Studio 0.742).

```luau
--!strict
--@skilltest: actor
-- A Script inside an Actor.
local RunService = game:GetService("RunService")

RunService.Heartbeat:Connect(function()
    task.desynchronize()
    -- This runs in PARALLEL (can read the DataModel, limited writes)
    -- ... expensive computation ...

    task.synchronize()
    -- This runs SERIALLY (can modify instances freely)
    -- ... apply results to the DataModel ...
end)
```

**Alternative**: `signal:ConnectParallel()` starts the callback already in parallel, so it needs no
`task.desynchronize()` (same Actor requirement).

> **Warning**: You cannot use `require()` in a desynchronized parallel phase.
> Require modules first in a serial context.

### Thread Safety Levels

| Safety Level    | Properties                        | Functions                         |
|-----------------|-----------------------------------|-----------------------------------|
| **Unsafe**      | Cannot read or write in parallel  | Cannot call in parallel           |
| **Read Parallel** | Read only in parallel          | N/A                               |
| **Local Safe**  | Read/write within the same Actor; other Actors may read but not write in parallel | Call within the same Actor; other Actors cannot call in parallel |
| **Safe**        | Read and write freely             | Call freely                       |

Check thread safety tags on the API reference for each member.

### Master-Worker Pattern

From the official Parallel Luau docs — a master script creates worker Actors and
distributes tasks via `Actor:SendMessage()`:

```luau
--!strict
-- Master script: creates workers and dispatches tasks
local Workspace = game:GetService("Workspace")

local WORKER_COUNT = 32
local actor = script:GetActor()
if actor == nil then
    -- This is the master: create workers
    local workers: { Actor } = {}
    for i = 1, WORKER_COUNT do
        local workerActor = Instance.new("Actor")
        script:Clone().Parent = workerActor
        table.insert(workers, workerActor)
    end

    for _, worker in workers do
        worker.Parent = script
    end

    -- Distribute work across workers
    task.defer(function()
        local rand = Random.new()
        for taskIndex = 1, 100 do
            local workerIndex = rand:NextInteger(1, #workers)
            workers[workerIndex]:SendMessage("DoWork", taskIndex)
        end
    end)
    return -- Master exits; workers handle the rest
end

-- Worker script: receives and processes tasks
actor:BindToMessageParallel("DoWork", function(taskIndex: number)
    -- Parallel computation here
    local result = taskIndex * taskIndex -- example work

    task.synchronize()
    -- Apply results to DataModel (serial)
    print("Task", taskIndex, "result:", result)
end)
```

**Best practice from docs**: Use more Actors than CPU cores. Even on 4-core devices,
64 Actors enables better load balancing. But don't use so many that they become
unmaintainable.

---

## 2. MicroProfiler & LibMP

The MicroProfiler (`Ctrl+F6` / `⌘+F6`) is the primary tool for identifying frame-time
bottlenecks. It shows per-frame timing of engine subsystems and supports search (`Ctrl+F` in Detailed mode).

For guided profiling workflows via Studio MCP, read `get_roblox_skill("rbx-perf-profiling")`.

### Key Scopes to Watch

| Scope                          | What it means                          |
|--------------------------------|----------------------------------------|
| `RunService.PreRender`         | Code on PreRender event                |
| `RunService.PreSimulation`     | Code on Stepped event                  |
| `RunService.PostSimulation`    | Code on Heartbeat event                |
| `physicsStepped`               | Overall physics computation            |
| `worldStep`                    | Discrete physics steps per frame       |
| `Prepare and Perform`          | Overall rendering                      |
| `ShadowMapSystem`              | Shadow mapping cost                    |
| `updateInvalidatedFastClusters`| Avatar instantiation/modification      |
| `ProcessPackets`               | Incoming network packet processing     |

### Full Scope Catalog (`LibMP`)

For every scope beyond the table above, the MicroProfiler tag table links LibMP's
[`ALL-SCOPES.md`](https://github.com/Roblox/libmp/blob/main/docs/ALL-SCOPES.md) (2026-10-20).
Read it as raw text (`https://raw.githubusercontent.com/Roblox/libmp/main/docs/ALL-SCOPES.md`)
with `curl` or a raw HTTP fetch tool. MCP `http_get` accepts the `github.com/…/blob/…` URL, but on
2026-10-21 it returned GitHub's HTML page (~1 MB in 7 lines) rather than raw markdown.

### Custom Profiling in Scripts

```luau
--!strict
local function expensiveOperation()
    debug.profilebegin("MyExpensiveOperation") -- custom MicroProfiler label
    -- ... work ...
    debug.profileend()
end
```

---

## 3. Scene Cost Analysis (`SceneAnalysisService`)

`SceneAnalysisService` works from a game Script (*tested* 2026-11-23, Studio `0.748.0.7481526`; unchanged in `0.749`), and
`get_roblox_skill("rbx-scene-analysis")` builds a full audit on it.

Available methods (each returns a table of nested `{ Name, Children, Size }` nodes):

- `GetInstanceCompositionAsync`
- `GetScriptMemoryAsync`
- `GetUnparentedInstancesAsync`
- `GetAnimationMemoryAsync`
- `GetAudioMemoryAsync`
- `GetTriangleCompositionAsync` (depends on what the camera sees; each entry holds `Sizes.Triangles` and `Sizes.Drawcalls`)
- **`GetCollisionGeometryMemoryAsync`** (flipped usable in 0.748 with `FFlagSceneAnalysisCollisionGeometryMemoryEnabled = True`; works in Play `Server`/`Client`/`Actor` and in `Edit` mode, measured 5.14 ms in Play Server)

---

## 4. Luau Heap Profiling (`HeapProfilerService`)

`HeapProfilerService` takes a full Luau heap snapshot, and it is **plugin-only**: a game `Script` fails
with `lacking capability Plugin`.

- Through MCP `execute_luau` in the `Server` datamodel during a playtest,
  `HeapProfilerService:ServerRequestDataAsync()` returned a JSON string of 1.6 MB with the keys
  `Report` and `Refs` in 0.24–0.4 s — summarize it in Luau rather than returning the raw JSON to the agent.
- **In `Edit` mode it never returns:** the call hangs until `Request timeout`.
- For memory leaks, take a snapshot before and after repeating the suspect action and diff the retained references; see
  `get_roblox_skill("rbx-luau-heap-profiling")`.
- For reacting to memory pressure at runtime in a server Script, see `game.ServerLowMemoryWarning` in [`performance-optimization.md`](performance-optimization.md#server-memory-pressure-monitoring-serverlowmemorywarning).

---

## 5. Device & Network Testing

Always test on target devices, especially mobile and low-end hardware:

- **Mobile devices** have significantly less memory and CPU — test with Device Emulator
  in Studio and on physical devices
- **Roblox targets 60 FPS** (one frame every 16.67ms) — monitor frame budget
- Use **Developer Console** (`F9`) to monitor:
  - `LuaHeap` — high/growing suggests memory leak
  - `InstanceCount` — growing count suggests leaked references
  - `PlaceScriptMemory` — per-script memory breakdown
- Enable **Render Stats** (`Shift+F2`) to see draw calls and frame timing in-client
- Test with lower graphics quality settings to match low-end device experience
- From an MCP client, `get_roblox_skill("rbx-device-simulator-lua")` switches devices and orientation through
  `StudioDeviceSimulatorService` (plugin-only; `GetDeviceListAsync()` returned 43 devices), and
  `get_roblox_skill("rbx-network-simulator")` adds latency and packet loss to a playtest
