# Luau Language Fundamentals

> Reference for AI coding skill — verified against official Roblox documentation and Luau language release specs (**v0.751**, released 2026-12-18, engine `0.751.0.7511598`, re-tested 2026-12-24).
> Sources: https://create.roblox.com/docs/luau, https://luau.org, https://roblox.github.io/lua-style-guide/

## Table of Contents
- [Language Overview](#language-overview)
- [Type System & Inference Modes](#type-system--inference-modes)
- [New Type Solver & Type Functions](#new-type-solver--type-functions)
- [Type Annotations](#type-annotations)
- [Type Operators & Type Constructors](#type-operators--type-constructors)
- [Buffer and Vector Native Libraries](#buffer-and-vector-native-libraries)
- [Native Code Generation (`--!native`)](#native-code-generation---native)
- [Naming Conventions](#naming-conventions)
- [Modern Task Library & Fast pcall](#modern-task-library--fast-pcall)
- [Guard Clauses](#guard-clauses)
- [String Interpolation](#string-interpolation)
- [Generalized Iteration](#generalized-iteration)
- [Table Methods & Immutability](#table-methods--immutability)
- [LEGACY Patterns](#legacy-patterns)

---

## Language Overview

Luau is the scripting language used in Roblox Studio — a fast, safe, gradually
typed language **derived from Lua 5.1**. Key additions over Lua 5.1:
- Gradual type system with annotations, inference, and user-defined type functions
- `continue` keyword, compound operators (`+=`, `-=`, `*=`, `/=`, `%=`, `^=`, `..=`)
- String interpolation with backtick strings (`` `value: {val}` ``)
- Generalized iteration (`for k, v in table`)
- `if-then-else` expressions (ternary)
- `table.freeze`, `table.isfrozen`, `table.clone`, `table.clear`
- High-performance `buffer` and `vector` native libraries
- Native code generation (`--!native`) and fast `pcall`/`xpcall` VM execution (`LOP_FASTPCALL`)
- No `goto` statement

### What landed in 0.736 through 0.751 (source: luau-lang/luau release notes)

Most releases below are **fixes, VM internals, and flag-gated prototypes**; the notable features now **GA in Roblox** are `coroutine.finally` (since 0.745) and **`if local` / `if const` + `while local` / `while const`** (graduated to GA across all 6 apps by 0.749, 2026-12-06). Everything else is listed so nobody mistakes an internal or Studio-only flag for a shippable feature.

| Release | Change | What it means for your code |
|---|---|---|
| 0.736 | Better generalization of lambdas defined in table literals; fewer internal errors on generics | Some previously-annotated tables may now infer correctly on their own |
| 0.736 | Modules without a `return` can join cyclic groups; better cyclic-require errors | Cycle mistakes report more usefully |
| 0.737 | Type arguments are now typechecked in explicit instantiation | Code that passed a bad explicit type argument may now error — a **fix**, not a regression |
| 0.737 | `keyof` produces unions in lexicographic order | `keyof` results are stable across platforms |
| 0.737 | Table indexers no longer leak their generics into unsealed tables passed as arguments | Fewer spurious inference results |
| 0.737 | The require-cycle length limit was removed | Long cycles no longer hit an arbitrary cap (they are still bad design) |
| 0.737 | Fixed upvalue handling in `repeat..until` loops using `continue` | A real miscompile; if you hit odd upvalue behaviour there, it was this |
| 0.738 | Free types now generalize at the enclosing *function* scope, not the block | Fewer "could not generalize" false positives inside `if`/`for` blocks |
| 0.738 | Generic-to-`unknown` replacement narrowed to generics used exactly once in negative position | `local function get(model) model:Find("leg") end` now infers `<T...>` instead of `unknown` |
| 0.738 | Read-only table indexers infer better; integer types exposed to user-defined type functions | Inference fixes only |
| 0.738 | Linter reports deprecation inside union/intersection types | `A | DeprecatedThing` now warns where it used to be silent |
| 0.738 | Bidirectional inference for table literals passed to `setmetatable` (`setmetatable({}, { test = nil })` against `setmetatable<{}, { test: DateTime? }>`) | Fewer annotations needed on metatable-based classes |
| 0.738 | Zero-trip-count loop unrolling is now free; SCCP pass improved; `luaV_equalval` `__eq` metatable fix | Internals |
| **0.739** | **Generics are typechecked more strictly *inside* function bodies** | The one item here that can surface **new errors in code that used to pass**. `local function call<T>(fn: (T) -> T) fn(nil) end` was wrongly accepted and now errors. If `--!strict` starts complaining after a Studio update, check calls made *to* a generic parameter inside its own function body. It is a **fix**, not a regression — the old code was unsound |
| **0.739** | Better error when indexing a value whose type was refined to `table` | Clearer diagnostic, same code |
| **0.739** | VM: Luau→Luau metamethod calls inlined; table get/set slow paths faster; **metamethod lookup cache on frozen metatables** | Metatable-heavy code gets faster with no edit. `table.freeze` on a metatable now also buys cheaper metamethod dispatch — see `performance-optimization.md` |
| **0.739** | Fixed an integer overflow after `table.move` that caused an out-of-bounds access | A real memory-safety bug. Drop any workaround you had for odd `table.move` behaviour on large ranges |
| **0.740** | Function normalization no longer uses argument types as return types — `local z: () -> () = x` where `x: (() -> string \| number) & (() -> number \| boolean)` used to be accepted and now errors | Like 0.739, a soundness **fix** that can surface new errors in code that used to pass, here around intersections of function types. Fix the annotation; do not loosen to `--!nonstrict` |
| **0.740** | Fixed an internal error on exceptionally large types ("Internal recursion counter limit exceeded in ReferenceCountInitializer") | If huge generated types used to crash the type checker, this was it |
| **0.740** | VM: OOM during table re-hash or freeze no longer leaves the table in a bad state; A64 array-iteration fast path in `FORGLOOP`; faster `string.split`; x64 register-allocation spill fix | Internals, no edit. The `FORGLOOP` fast path is in native-code lowering, so it only touches `--!native` code compiled for ARM64 — not ordinary interpreted loops |
| **0.741** | Analysis: jump-to-definition now works on function **return** annotations; fixed a crash on a type assertion inside `typeof(...)` inside a type alias (`type T = typeof(x :: Foo)`) | If the type checker used to crash on that pattern, this was it |
| **0.741** | Compiler reuses a local's register after its last use; GC allocation-rate underflow fixed when the heap shrinks between cycles; NCG buffer range-check bug fixed | Internals, no edit. The buffer fix only touches `--!native` code that uses `buffer` |
| **0.742** | Analysis: better scope handling in the strict-mode checker, MLStruct-style unifier rewrite rules, a `~nil` refinement of blocked types that never simplified, grouped `error` calls in control-flow analysis, autocomplete for function statements | Inference fixes, no edit expected. The release notes do not call any of them a soundness change; if `--!strict` reports something new after a Studio update, these are where to look |
| **0.742** | `string.gsub` is faster when the pattern has no special characters; compiler and NCG (`--!native`) correctness fixes, including constant propagation on tables with metamethods | No edit. Plain-text `gsub` calls get faster on their own |
| **0.742** | `coroutine.finally` is no longer behind a `Debug` flag in the open-source VM | **On in Roblox since the 0.745 build.** It was `nil` in Studio 0.742, 0.743 and 0.744; in Studio 0.745 it is a function, and `FFlagLuauCoroutineFinally` is `True` in the published flags of Studio and of every player client (checked 2026-10-29). See [`coroutine.finally`](#coroutinefinally--cleanup-when-a-coroutine-ends) below. |
| **0.743** | `table.find` is faster, most on small arrays and when the value has no `__eq` metamethod; clearer analysis error when a read-only table (e.g. one passed through `table.freeze`) is given to a parameter whose type needs a read-write property; type-only cyclic modules with a conditional early return fixed | No edit. The new message names the read-only property instead of printing two identical-looking types |
| **0.743** | Compiler: a local no longer counts toward the **200-local limit** after its last use, even in the same block; at debug level 2 constant locals are no longer kept | **Active in Studio 0.744, not in 0.743.** In Studio 0.743.0.7431133 a Script with 210 sequential locals, each used only on the next line, failed with `Out of local registers when trying to allocate v200: exceeded limit 200`. In Studio 0.744.0.7441077 the same Script with 210 and with 300 such locals ran. **The limit itself is unchanged:** 210 locals that all stay in use until the last line still fail with the same message in 0.744. The open-source gate (`LuauBytecodeSlotAlloc`) still defaults to off and is not in Studio's published flags, so the engine build is what changed, and live servers were not measured. A module that `return`s a table built from all its locals keeps every one alive: put the values in a table as you go, scope groups in `do ... end` blocks, or split the function |
| **0.744** | Correctness fixes to `bit32.lrotate` and the `integer` library's `lrotate` / `extract` / `replace`; a dead-store-elimination bug, an Arm64 crash on functions with more than 256 constants, a `FORGLOOP` register bug and a compiler `uint8_t`→`int8_t` cast fixed | No edit. In Studio 0.745 `bit32.lrotate(0x80000001, 1)` is `3`, `lrotate(1, 33)` is `2`, `lrotate(0xF0000000, -4)` is `0x0F000000` and `lrotate(0x12345678, 8)` is `0x34567812` *(Studio)*. The `integer` library is still `nil` in Roblox |
| **0.744** | Type system: width subtyping no longer injects `nil` for a stand-in property; type-pack handling in a call's tail argument fixed in nonstrict | Inference fixes, no edit |
| **0.744** | Prototype: runtime support for **private class fields** | Part of the classes prototype, still behind `DebugLuauUserDefinedClasses` (off). Not usable |
| **0.745** | Syntax: **`while local` / `while const`** loops, one binding scoped to the condition and body | **GA in 0.749 (2026-12-06).** Was off in 0.746–0.748; `FFlagLuauExperimentalWhileLocalSyntax` and `FFlagLuauExperimentalWhileLocalAnalysis2` are now `True` across Studio and all player clients, and `--!strict` scripts execute it cleanly in Studio `0.749.0.7491426` *(Studio)*. See [`if local` / `while local`](#if-local--if-const-and-while-local--while-const-ga-in-0749) below |
| **0.745** | `table.create` and `table.clear` are fast calls; native codegen can auto-promote hot functions by call and loop counts | No edit for the fast calls. Auto-promotion was gated by `LuauRuntimeFeedback` (absent in 0.746) and replaced in 0.747 by **`LuauCodegenRuntimeFeedback`** + **`LuauPromoteProto`**, which are now **`True` across Studio and all player clients** (`clientsettingscdn`, 2026-11-23). Keep `--!native` / `@native` explicit where guaranteed native compilation is needed, as the docs still require the pragma |
| **0.745** | Type checking: negated intersection types normalized; class method context reset in type functions; analysis blow-up on large table-like literals fixed. C API: `lua_EmbedderGc` returns `int` | Inference fixes, no edit. The C API change does not reach game code |
| **0.746** | Analysis: globals read and never assigned no longer leak a blocked type; globals in type functions no longer affect outer inference; iteration over unions containing non-table tables errors. Runtime: string-table hash salting (`lua_setpointerencodekey`); functions calling `require` skipped from runtime inlining. NCG: tag-guided runtime recompilation. Classes RFC fixes (`DebugLuauUserDefinedClasses*`, off) | Inference and runtime internals, no edit. `while local` remains off |
| **0.747** | `buffer.readvectorf32x2/x3` and `buffer.writevectorf32x2/x3` (RFC #198); **all in-progress `integer` library/type code clipped** (RFC #269); `luau_loadlazy`; analysis rejects iterating over non-iterable unions (`boolean \| number \| vector \| {}`); NCG direct userdata access, frozen metatable cache, lower promotion thresholds (`LuauCodegenRuntimeFeedback` / `LuauPromoteProto`); Classes `local`/nested classes | `buffer.readvector*f32` / `writevector*f32` are behind `DebugLuauBufferVectorLibrary` / `DebugLuauBufferVectorFastcalls` and remain **`nil` in Studio `0.749.0.7491426`** *(Studio)*. `integer` remains `nil` and its prototype flags were removed from Luau |
| **0.748** | Embedded builtin definitions refactored (`LuauEZAddBuiltins`); `LuauDecomposeIntersectionOfFreeType` reverted; type functions no longer leak expression globals (`X = 42` inside `type function`); inlined captured-call clobber fix; NCG constant-load sinking | Inference, runtime, and NCG fixes; no edit |
| **0.749** | `@noinline` function attribute; `coroutine.wrap` finalizer fix (`LuauCoroWrapFinalizeClear`); `AssignIndexConstraint` union handling; generic bounds capture `any`; `types` library autocomplete; fp64 vector GC/allocation optimization; self-referential metatable iteration fix | **Do NOT ship `@noinline` in published games yet:** `FFlagLuauNoInline = True` in `PCStudioApp`/`MacStudioApp` ONLY — NOT set on live client apps (`PCDesktopClient`, `MacDesktopClient`, `AndroidApp`, `iOSApp`, checked 2026-12-06). All other items are automatic analysis/VM fixes |
| **[0.750](https://github.com/luau-lang/luau/releases/tag/0.750)** | Vector buffer library moved off the debug flag. Analysis fixes include generic bounds and empty packs from `select`. | Both vector widths round-tripped on Studio 0.751. The library and fastcall flags were true on all six apps checked. |
| **[0.751](https://github.com/luau-lang/luau/releases/tag/0.751)** | Fixes for overflowing shifts, extreme `table.find` offsets, native code generation and debugging inside `xpcall`. | Upstream release notes. Do not infer the exact VM revision from the Studio version. |

### `if local` / `if const` and `while local` / `while const` (GA in 0.749)

**Graduated to GA (verified 2026-12-06).** `if local` / `if const` (formerly the "If Local/Const Bindings" Studio beta) and `while local` / `while const` are now enabled across **all 6 apps** (`PCStudioApp`, `MacStudioApp`, `PCDesktopClient`, `MacDesktopClient`, `AndroidApp`, `iOSApp`):

- `FFlagLuauIfLocalBetaFeature = False` in Studio (the opt-in beta gate is retired), while `FFlagLuauExperimentalIfLocalSyntax2 = True`, `FFlagLuauExperimentalIfLocalAnalysis3 = True`, `FFlagLuauExperimentalWhileLocalSyntax = True`, and `FFlagLuauExperimentalWhileLocalAnalysis2 = True` across all 6 apps (`clientsettingscdn`, 2026-12-06).
- Real `--!strict` server `Script` and client `LocalScript` instances compiled and executed `if local`, `if const`, and `while local` cleanly in Studio `0.749.0.7491426` *(Studio)*.
- Each binding declares a single variable scoped to that `if` / `elseif` branch (or `while` condition + body), with its type automatically narrowed to non-nil:

<!-- skilltest: expect local-bindings -->
```luau
--!strict
local queue = { 2, 3, 5 }
local total = 0
if local first = queue[1] then
    print(first)
end
local label = if const last = queue[#queue] then tostring(last) else "empty"
while local item = table.remove(queue) do
    total += item
end
```

- **Syntax limits:** one name, one value per binding (`if local ok, err = pcall(f) then` and compound conditions like `if local x = a(); local y = b() then` are not supported).
- The static suite uses `luau-lsp 1.71.0` with the binding syntax and analysis flags enabled.
- **Still Studio-only beta:** **Luau Modularity** (`FFlagLuauModularityBetaFeature = True`, `RolloutPercent = 0`, `RoleSet = 4`, DevForum topic `4988432` — export values and cyclic requires) remains an opt-in Studio beta and must **not** be relied upon in published games yet.

### Other experimental features — NOT usable in published Roblox games

Checked against the Luau **0.749** source and Studio/client published settings
(`clientsettingscdn.roblox.com/v2/settings/application/*` for `PCStudioApp`, `MacStudioApp`, `PCDesktopClient`, `MacDesktopClient`, `AndroidApp`, `iOSApp`; re-checked **2026-12-06** on Studio `0.749.0.7491426`). `coroutine.finally` (0.745) and `if local` / `if const` + `while local` / `while const` (0.749) graduated out of this table; none of the items below is shippable to live players:

| Prototype | Gate in 0.749 | Notes |
|---|---|---|
| **`@noinline` attribute**, 0.749 | `FFlagLuauNoInline` | **`True` in `PCStudioApp`/`MacStudioApp` ONLY — NOT set on live client apps** (`clientsettingscdn`, 2026-12-06). Do **not** ship `@noinline` in published games |
| **Exact tables by default** — `{ x: number }` rejects extra fields, `{ x: number, ... }` allows them (RFC luau-lang/rfcs#11), 0.740 | `DebugLuauParseExactTables`, `DebugLuauExactTableTypes` | Experimental; do not write `...` in a table type for Roblox |
| **Classes** RFC prototype | `DebugLuauUserDefinedClasses`, `DebugLuauUserDefinedClassesRuntime` (in source since at least 0.737) | 0.744 added private class fields, 0.747 added `local`/nested classes, still behind the same off gate |
| **`integer`** library (`LuauIntegerLibrary`) | **Clipped in 0.747** (RFC #269); flags removed from open-source Luau | Remains **`nil` in Studio `0.749.0.7491426`** *(Studio)*. Not a Roblox API |

The 2026-12-24 settings still showed `FFlagLuauNoInline` only in the two Studio apps. Keep it out of published code. The vector buffer helpers are covered below.

### `coroutine.finally` — cleanup when a coroutine ends

**Usable in Studio 0.745** from a Script, a LocalScript and `execute_luau` (tested 2026-10-29), and
`FFlagLuauCoroutineFinally` is `True` in the published flags of Studio and of the Windows, Mac,
Android and iOS clients. Roblox does not publish its game servers' flags, so a server Script in a
live game was not measured. `coroutine.finally(co, callback)` registers a callback that runs once
when `co` ends:

| How the coroutine ended | Callback arguments *(Studio)* |
|---|---|
| Returned | `"finished"`, then every return value (`return a + b, "x"` with 2, 3 gave `"finished", 5, "x"`) |
| Errored | `"error"`, the error value. `coroutine.resume` still returns `false, err` |
| `coroutine.close(co)` or `task.cancel(co)` | `"cancelled"` and nothing else |

What else the Studio run showed, matching the `coroutine` reference page:

- Callbacks run **last-registered first** (LIFO), at most once.
- `coroutine.resume` / `close` return only after the callbacks have run. If a callback errors,
  `resume` returns `false` and that error, and the callbacks after it do not run.
- Registering on a **dead** coroutine errors `cannot register a finalizer on dead coroutine`.
- A coroutine from **`coroutine.wrap`** that ends with a callback registered errors
  `cannot run finalizers from a wrapped coroutine`. Use `coroutine.create` or `task.spawn`.
- For a thread the engine resumes (`task.spawn` + `task.wait`, `task.delay`), the callback runs on
  a separate thread. When that thread errors, the callback still gets `"error"` and the error is
  also printed to the output as a script error.

<!-- skilltest: expect coroutine-finally-cleanup -->
```lua
--!strict
-- Destroy a temporary effect however its animation thread ends: it finished,
-- it errored, or someone called task.cancel on it.
local function startPulse(part: BasePart, seconds: number): thread
	local highlight = Instance.new("Highlight")
	highlight.Parent = part

	local thread = task.spawn(function()
		local started = os.clock()
		while os.clock() - started < seconds do
			highlight.FillTransparency = 0.5 + 0.5 * math.sin(os.clock() * 6)
			task.wait()
		end
	end)

	coroutine.finally(thread, function(status: string)
		highlight:Destroy()
	end)
	return thread
end

local part = Instance.new("Part")
part.Anchored = true
part.Parent = workspace
local pulse = startPulse(part, 10)
task.wait(0.5)
task.cancel(pulse) -- the Highlight is destroyed now, not after 10 seconds
```

Register the callback right after `task.spawn` returns, while the thread is still suspended: a
thread that never yields is already dead by then. To keep code working on a build without it,
check `if coroutine.finally then` and fall back to cleaning up in a `pcall` around the work.

---

## Type System & Inference Modes

### Inference Modes
Set on the **first line** of any Script/LocalScript/ModuleScript:
| Directive | Effect |
|---|---|
| `--!strict` | Checks ALL types (inferred and explicit). Mandatory for new code |
| `--!nonstrict` | Only checks explicitly annotated types (the default) |
| `--!nocheck` | Disables type checking entirely |
| `--!native` | Compiles the script to native code (can sit on the line after the mode directive) |

**Put nothing else on a directive line.** `--!strict -- my comment` is not a strict script: the
analyzer reports "Comment directive with the type checking mode has extra symbols at the end of the
line" and **ignores the directive**, so the file is checked in the default nonstrict mode (verified
with luau-analyze 0.742: a type error in such a file goes unreported). Write the comment on the next
line.

### Core Types
<!-- skilltest: prelude some-function -->
```luau
--!strict
local name: string = "Player1"                -- Primitives: string, number, boolean, nil
local target: Part? = nil                     -- Optional: type? means type | nil
local part: Part = Instance.new("Part")       -- Roblox classes are types
local material: Enum.Material = part.Material -- Enums are types
local bufferData: buffer = buffer.create(64)  -- Buffer type
local vec: vector = vector.create(1, 2, 3)    -- Vector native type
local value = someFunction()
local str: string = (value :: any) :: string  -- Type cast with ::
```

---

## New Type Solver & Type Functions

The **New Type Solver** is the standard type engine for Luau (GA since November 2025):
- Unlocks **built-in type functions** (`keyof`, `rawkeyof`, `setmetatable<T, M>`)
- Supports **user-defined type functions** (`type function`). In Luau 0.742 their runtime has the
  base library, `pcall`/`xpcall` included; only `gcinfo`, `getfenv`, `newproxy` and `setfenv` are
  removed (`TypeFunctionRuntime.cpp`). Older analyzers reject `pcall` there (luau-lsp 1.69: "this
  function is not supported in type functions")
- Relabels inferred generics cleanly (`T`, `U`, `V`, `W` instead of `a`, `b`, `c`)
- Deep bidirectional control-flow narrowing and refined table indexer resolution
- Config: Studio → Workspace Properties → Scripting → `LuauTypeCheckMode` (Properties window only:
  a game Script cannot write it — "lacking capability PluginOrOpenCloud", tested in Studio 0.742)

> **Is it on in your place?** At general release (2025-11-20, DevForum topic 4084991) Roblox turned
> it on by default for **nonstrict and nocheck** scripts only; strict-mode users opt in. Studio
> 0.742 still publishes `DFFlagStudioLuauNewSolverOptOutPlacesWithStrictScripts = True`, so a place
> with `--!strict` scripts keeps the old solver until you set **`Workspace.UseNewLuauTypeSolver`**
> (Properties window, Scripting; `NotScriptable`). The features above need it, and this skill's
> examples are type-checked with it on.

```luau
--!strict
-- Standardized generic definitions
type Result<T, E> = { success: true, value: T } | { success: false, error: E }

-- Metatable type constructor
type ClassImpl = { __index: ClassImpl, greet: (self: Class) -> () }
export type Class = setmetatable<{ name: string }, ClassImpl>
```

---

## Type Annotations

### Functions
```luau
--!strict
local function add(x: number, y: number): number
	return x + y
end

-- Multiple returns use parentheses
local function divide(a: number, b: number): (number, boolean)
	if b == 0 then return 0, false end
	return a / b, true
end

-- Functional type definitions
type Callback = (player: Player, score: number) -> ()
type Validator = (value: string) -> (boolean, string?)
```

### Custom Types and Generics
```luau
--!strict
type PlayerData = {
	Name: string,
	Score: number,
	Inventory: { string },
	Metadata: { [string]: any },
}

type Result<T> = { Success: boolean, Value: T?, Error: string? }

local function wrapResult<T>(value: T): Result<T>
	return { Success = true, Value = value, Error = nil }
end
```

### Exports, Unions, Intersections
```luau
--!strict
export type WeaponConfig = { Name: string, Damage: number, FireRate: number }
type StringOrNumber = string | number
type Named = { Name: string }
type Scored = { Score: number }
type NamedAndScored = Named & Scored
```

---

## Type Operators & Type Constructors

### `typeof` — infer type from a runtime value
```luau
--!strict
type Car = typeof({ Speed = 0, Wheels = 4 })
--> Car: { Speed: number, Wheels: number }
```

### `keyof` — extract keys as union
```luau
--!strict
type Config = { Volume: number, Brightness: number, Language: string }
type ConfigKey = keyof<Config>  --> "Volume" | "Brightness" | "Language"
```

### `setmetatable` — typed OOP metatables
```luau
--!strict
local Account = {}
Account.__index = Account

export type Account = setmetatable<{ balance: number }, typeof(Account)>

function Account.new(initial: number): Account
	local self = setmetatable({ balance = initial }, Account)
	return self
end
```

---

## Buffer and Vector Native Libraries

Luau features high-performance native libraries for binary data and SIMD-accelerated 3D vectors.

### Buffer Library (`buffer.*`)

Studio 0.751 round-tripped vectors in server, client, Actor and Edit. The two-component read
sets Z to zero. Offsets are bytes. Use individual float reads on hosts without these helpers.

<!-- skilltest: expect buffer-vectors -->
```luau
--!strict
local packet = buffer.create(20)
local position = vector.create(1, 2, 3)
buffer.writevectorf32x3(packet, 0, position)
buffer.writevectorf32x2(packet, 12, position)
local xyz = buffer.readvectorf32x3(packet, 0)
local xy = buffer.readvectorf32x2(packet, 12)
```

Buffers are fixed-size, mutable byte arrays designed for fast binary serialization, networking packets, and memory storage:
```luau
--!strict
-- Create a 16-byte buffer
local b = buffer.create(16)

-- Write typed numeric values
buffer.writeu8(b, 0, 255)
buffer.writei32(b, 1, 100000)
buffer.writef32(b, 5, 3.14159)
buffer.writestring(b, 9, "HELO")

-- Read values back
local header = buffer.readu8(b, 0)
local count = buffer.readi32(b, 1)
local pi = buffer.readf32(b, 5)
local tag = buffer.readstring(b, 9, 4)
```

### Vector Library (`vector.*`)
Native SIMD-optimized vector type with zero table allocation overhead:
```luau
--!strict
local v1 = vector.create(10, 20, 30)
local v2 = vector.create(1, 2, 3)
local v3 = v1 + v2
local dotProduct = vector.dot(v1, v2)
local magnitude = vector.magnitude(v1)
```

---

## Native Code Generation (`--!native`)

For compute-intensive algorithms (pathfinding, procedural generation, ray marching, heavy math), enable Luau Native Code Generation.

> **Server scripts and Android clients only.** Since 2026-11-03 the docs say "only supported for
> server-side scripts and client-side scripts on Android devices"; the published flag agrees
> (`FFlagLuauCodegen` is `True` for Android, `False` for the Windows, Mac and iOS clients, checked
> 2026-11-05). So `--!native` in a LocalScript speeds up Android players at most, and was not
> measured on a device. Only the script's *functions* are compiled; top-level code usually runs
> once and does not benefit.

```luau
--!strict
--!native
-- Functions in this script are compiled to machine code (server-side)
local function calculateNoiseGrid(width: number, height: number): { number }
	local grid = table.create(width * height, 0)
	for x = 1, width do
		for y = 1, height do
			grid[(y - 1) * width + x] = math.noise(x * 0.1, y * 0.1, 0)
		end
	end
	return grid
end
```

Per-function opt-in, when a whole-script pragma is too blunt:

```luau
@native
local function hotPath(x: number): number
	return x * x + 1
end
```

> **Best Practice**: Use `--!native` on math-heavy or tight numerical server loops. UI and simple
> event handler scripts do not benefit. Roblox publishes **no speedup figure** — the docs tell you to
> measure with and without, using the Script Profiler, and they list real costs: longer server
> startup, extra memory for the compiled code, and a native-code size limit past which compilation
> **silently stops** and the remainder runs as ordinary bytecode.

---

## Naming Conventions

Official Roblox Lua Style Guide (https://roblox.github.io/lua-style-guide/):

| Convention | Use For | Example |
|---|---|---|
| **PascalCase** | Classes, ModuleScripts, Enums, Constructors | `PlayerManager` |
| **camelCase** | Variables, functions, parameters, methods | `playerName`, `getScore()` |
| **UPPER_SNAKE_CASE** | Constants | `MAX_HEALTH`, `DEFAULT_SPEED` |

**Acronym rule:** Do NOT capitalize full acronyms — treat them as words:
<!-- skilltest: prelude json-response; expect json-decode -->
```luau
--!strict
-- CORRECT: JsonTable, HttpResponse, XmlParser
-- WRONG:   JSONTable, HTTPResponse, XMLParser
local jsonData = HttpService:JSONDecode(response)
```

---

## Modern Task Library & Fast pcall

**Always prefer `task.*` over legacy globals.** No throttling, precise frame timing.

```luau
--!strict
-- task.spawn: runs immediately in a new thread
task.spawn(function()
	print("Immediate execution")
end)

-- task.defer: runs at end of current resume cycle
task.defer(function()
	print("Deferred execution")
end)

-- task.delay: resumes on a Heartbeat step at least N seconds later -- never earlier,
-- and later than N under load. Do not treat the delay as exact.
local thread = task.delay(5, function()
	print("5 seconds later")
end)

-- task.cancel: cancel a scheduled thread
task.cancel(thread)

-- task.wait: yields for N seconds, returns actual elapsed time
local elapsed = task.wait(1)  -- Yields ~1 second
```

### Fast `pcall` / `xpcall` (`LOP_FASTPCALL`)
In Luau 0.735+, the VM introduces `LOP_FASTPCALL`. The release note's exact claim is that
`pcall`/`xpcall` overhead is *"around two times lower"* — **halved, not free.** Wrap fallible
operations without agonizing over the call cost, but do not treat `pcall` in a hot inner loop as
zero-cost, and do not quote a bigger number: `performance-optimization.md` carries the same
correction.

<!-- skilltest: prelude datastore; expect call-succeeded -->
```luau
--!strict
local success, result = pcall(function()
	return DataStoreService:GetDataStore("PlayerData"):GetAsync(playerKey)
end)
if not success then
	warn(`[DataStore] Failed to fetch data: {result}`)
end
```

---

## Guard Clauses

Prefer early returns to reduce nesting:
```luau
--!strict
local function processPlayer(player: Player?)
	if not player then return end
	local character = player.Character
	if not character then return end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if not humanoid then return end
	humanoid.Health = humanoid.MaxHealth
end
```

---

## String Interpolation

Use backticks with `{expression}` — **prefer over `..` concatenation**:
```luau
--!strict
local name = "Builder"
local score = 42
local message = `Hello {name}, your score is {score}!`
local doubled = `{name} has {score * 2} double points`
local escaped = `Literal \`backtick\` and \{braces\}`
```

---

## Generalized Iteration

Iterate directly over tables without `pairs()`/`ipairs()`:
```luau
--!strict
-- A table literal with named keys is a sealed record type; under --!strict, iterating it errors
-- with "Cannot iterate over a table without indexer". Annotate it as a map to iterate it.
local inventory: { [string]: number } = { Sword = 1, Shield = 2, Potion = 5 }
for item, count in inventory do
	print(`{item}: {count}`)
end

local names = { "Alice", "Bob", "Charlie" }
for index, name in names do
	print(`{index}. {name}`)
end
```

---

## Table Methods & Immutability

<!-- skilltest: prelude original-table; expect table-library -->
```luau
--!strict
-- table.find: returns index or nil
local fruits = { "Apple", "Banana", "Cherry" }
local idx = table.find(fruits, "Banana")  --> 2

-- table.create: pre-allocate with optional fill
local zeros = table.create(10, 0)  -- { 0, 0, ..., 0 }

-- table.clear: empty an existing table without reallocating memory
local reusableTable = { 1, 2, 3 }
table.clear(reusableTable)         -- {} (retains capacity, 0 GC pressure)

-- table.freeze: make read-only (shallow)
local CONFIG = table.freeze({ MaxPlayers = 50, RoundTime = 300 })
-- CONFIG.MaxPlayers = 100         --> ERROR: Attempt to modify a readonly table

-- table.isfrozen: check immutability status
local isProtected = table.isfrozen(CONFIG) --> true

-- table.clone: shallow copy
local copy = table.clone(original)
```

---

## LEGACY Patterns

### Deprecated Globals → Modern Replacements

| Legacy (deprecated) | Modern | Notes |
|---|---|---|
| `wait(n)` | `task.wait(n)` | Legacy throttles; modern is precise |
| `spawn(fn)` | `task.spawn(fn)` | Legacy delays ≥1 frame |
| `delay(n, fn)` | `task.delay(n, fn)` | Legacy throttles timing |
| `pairs(t)` / `ipairs(t)` | `for k, v in t` | Generalized iteration |
| `"a" .. b .. "c"` | `` `a {b} c` `` | String interpolation |
| `results = {}` in loop | `table.clear(results)` | 0 GC memory reuse |

```luau
--!strict
-- LEGACY → MODERN
-- wait(1)                       → task.wait(1)
-- spawn(function() end)         → task.spawn(function() end)
-- delay(5, function() end)      → task.delay(5, function() end)
-- for k, v in pairs(t) do end  → for k, v in t do end
-- name .. " scored " .. tostring(score) → `{name} scored {score}`
```
