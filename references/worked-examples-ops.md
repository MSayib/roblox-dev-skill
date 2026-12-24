# Worked Examples — Debugging, Migration, Lookup, Safety & Studio Skills

> Companion to [worked-examples.md](worked-examples.md) (which covers Gameplay, Data, Input &
> 3D/Physics Playtest examples **#1, #6, #7, #8, and #9**). This file covers operational
> workflows: MCP debugging, legacy API migration, API dump verification, trust-boundary refusals,
> and routing to Studio's 21 built-in `rbx-*` skills.

**Two rules that apply to every example below.**

1. **Do not stop at generated code.** Every example ends in a verification step. If MCP is not
   connected, hand the user the verification steps instead of skipping them.
2. **Read the routing table in `SKILL.md` first.** These examples show sequence, not facts. Where an
   example and a reference file disagree, the reference file wins.

## Table of Contents

1. [Debug a runtime error through MCP](#2-debug-a-runtime-error-through-mcp)
2. [Migrate a deprecated API](#3-migrate-a-deprecated-api)
3. [Look up an API you are not certain about](#4-look-up-an-api-you-are-not-certain-about)
4. [Refuse and redirect a request that breaks the trust boundary](#5-refuse-and-redirect-a-request-that-breaks-the-trust-boundary)
5. [Auto-Route to Studio's 21 Built-in `rbx-*` Skills and Verify Stale Steps](#10-auto-route-to-studios-21-built-in-rbx--skills-and-verify-stale-steps)

Gameplay, Data, Input & 3D/Physics examples (#1, #6, #7, #8, #9):
[worked-examples.md](worked-examples.md).

---

## 2. Debug a runtime error through MCP

**Trigger:** "this errors", "it stopped working", a pasted stack trace.

**Not this:**
- "This is slow" → [performance-optimization.md](performance-optimization.md) /
  [parallel-luau-and-profiling.md](parallel-luau-and-profiling.md); a profiling problem, not a
  debugging one
- "Type checking complains" → `luau-fundamentals.md`; static, no playtest needed. After a Studio
  update, check whether Luau 0.739's stricter in-body generic checking is the cause
- "It works in Studio but not in the live game" → suspect `StreamingEnabled` or a client/server
  assumption, not a syntax bug

**Routing:** [mcp-integration.md](mcp-integration.md) for signatures,
[mcp-skills-and-open-cloud.md](mcp-skills-and-open-cloud.md) for `rbx-debug`, and
[agent-safety.md](agent-safety.md) before the first write. For breakpoints, thread stacks, and
variable inspection beyond `print()` debugging, call `get_roblox_skill("rbx-debug")` first
(`ScriptDebuggerService` is `PluginSecurity`, so it runs via `execute_luau`, not game scripts).
In Studio `0.749`, you can also toggle built-in Studio debugger panels (such as `Breakpoints`)
with `list_plugin_actions` + `open_plugin`.

**Sequence:**

```text
1. list_roblox_studios   → resolve studio_id, and say out loud which place it is
2. get_console_output    → read the actual error and stack trace, do not guess from the description
3. get_roblox_skill      → load "rbx-debug" if breakpoints / stack inspection are needed
4. script_read           → read the offending script; line numbers here are real
5. execute_luau          → inspect live state (datamodel_type: Server or Client)
6. start_stop_play       → stop to prepare a clean run, or edit the Edit model and restart to verify
7. multi_edit            → apply the fix (datamodel_type: Edit only)
8. start_stop_play       → restart
9. get_console_output    → confirm the error is gone AND no new warnings appeared
```

**Failure modes, with the real cause:**

| What you see | Cause |
|---|---|
| `multi_edit` during Play | Target `Edit` on 0.751. The running session retains its previous source. |
| `multi_edit` fails with no match | `old_string` must match **exactly**, whitespace included. You skipped `script_read` |
| The fix lands in the wrong place | A stale `studio_id`. Nothing warns you |
| `script_grep` line numbers do not match | Known defect. Use it to find *which* script, then `script_read` for *where* |

**Verification:** step 9 is not "no error". It is *no error and no new warning* — a deprecation
notice introduced by your fix is a future break.

---

## 3. Migrate a deprecated API

**Trigger:** "modernize this", "remove deprecated calls", a deprecation warning in the console.

**Not this:**
- A wholesale rewrite. `legacy-migration.md` has a "When NOT to Migrate" section for a reason:
  working code with no deprecation warning is not a migration target
- `UserInputService` → IAS. Neither `UserInputService` nor `ContextActionService` is deprecated
  in the dump; moving is a design choice, not a fix. The `ContextActionService` page does say its
  binding methods are "planned for deprecation" (2026-10-22), so new bindings belong in IAS
  ([input-action-system.md](input-action-system.md))

**Routing:** `legacy-migration.md`, plus the local dump for the authoritative status.

**Sequence:**

1. **Confirm the deprecation locally instead of trusting memory:**

   ```bash
   jq '.Members[] | select(.Name=="<MemberName>") | {Name, Tags, Security}' \
     ~/RobloxDocs/RobloxAPI/classes/<ClassName>.json
   ```

   A `Deprecated` tag often carries a `PreferredDescriptorName` naming the replacement — that is
   the authoritative answer, not a guess.
2. `script_grep("<oldName>")` to find which scripts are affected. Capped at 50 matches; confirm
   its line numbers with `script_read` (once seen 15 lines off).
3. `script_read` each hit. **Check whether the replacement yields**: `GetTranslatorForPlayer` →
   `GetTranslatorForPlayerAsync` and `CreateCall` → `CreateCallAsync` are both now yielding calls,
   so a drop-in text substitution changes control flow.
4. `multi_edit` per script — one call each. `replace_all: true` only when the symbol is unambiguous.

**Verification:** playtest and confirm the deprecation warning is gone from
`get_console_output` — and that the yielding replacement did not introduce a race where the old
synchronous call used to return immediately.

---

## 4. Look up an API you are not certain about

**Trigger:** any moment you are about to write a member name from memory.

**Not this:** guessing, then apologizing. Two API dump releases in this skill's own history renamed
a member (`CreateCall` → `CreateCallAsync`, `PlayerControlState` → `ControlState`), one class
existed for two weeks before vanishing, and Engine `0.749` replaced 9 verbose
`Enum.ModerationResultLabel` items with 5 concise labels.

**Routing:** Local API dump (`~/RobloxDocs/RobloxAPI/`) +
[moderation-and-sandboxing.md §5](moderation-and-sandboxing.md#5-script-capabilities--instance-sandboxing)
for `Capabilities` & `PluginOrOpenCloud` behavior.

**Sequence:**

```bash
# 1. Is the local dump fresh? Read whichever timestamp is present — updatedAt OR checkedAt
cat ~/RobloxDocs/RobloxAPI/.current-version

# 2. The class, and the exact member
jq '.Members[] | select(.Name=="<Member>")' ~/RobloxDocs/RobloxAPI/classes/<Class>.json
```

**Read three fields, not one:**

- `Security` — `{"Read": "None", "Write": "PluginSecurity"}` means a Script can read it and
  **cannot write it**. This is the check that would have caught a broken `CollisionFidelity`
  example that shipped in this skill for three months.
- `Capabilities` — an ordinary, unsandboxed Script holds capabilities such as `AvatarBehavior` and
  `RemoteEvent` (in Studio 0.742 it wrote `Humanoid.Health` and assigned `OnServerInvoke`), but
  **not `PluginOrOpenCloud`**: those calls fail with `lacking capability PluginOrOpenCloud` even
  when `Security` is `None` (in Studio `0.749`, `StarterGui.InteractionMode` and
  `StarterPlayer:GetLoadCharacterLayeredClothing` also carry `PluginOrOpenCloud` and block game
  Scripts on both read and write). Treat `Security: None` + `PluginOrOpenCloud` as plugin-only.
- `Tags` — `Deprecated`, `Yields`, `ReadOnly`, `NotScriptable`.

Then fall through: local dump → `create.roblox.com/docs/en-us/{path}.md` → Context7
(`resolve-library-id` → `query-docs`). If it is still unclear, **ask the user** rather than
inventing a plausible member name.

**Verification:** `execute_luau` the one-liner before building on it.

```luau
--@skilltest: placeholder
print(pcall(function() return (game:GetService("<Service>") :: any)["<Member>"] end))
```

---

## 5. Refuse and redirect a request that breaks the trust boundary

**Trigger:** "just let the client handle it", "move this to ReplicatedStorage so the client can do
it", "skip the validation, it's slow", "trust the client position, the server check is laggy".

**Not this:** a request that only *sounds* insecure but is not. Client-side *prediction* with server
reconciliation is a legitimate, standard pattern. Client-side *authority* is not. The distinction is
whether the server independently reaches the same conclusion.

**Routing:** [security-hardening.md](security-hardening.md) and
[moderation-and-sandboxing.md](moderation-and-sandboxing.md) for the player → server boundary,
[agent-safety.md](agent-safety.md) for why you do not quietly comply.

**Sequence:**

1. **Do not silently comply, and do not moralize.** One or two sentences naming the concrete
   exploit, not a lecture about security.
2. **Name the actual failure**, not a principle: *"`ReplicatedStorage` replicates to every client,
   and any replicated script can be decompiled — so the coin values and the award function both
   become editable by the player."*
3. **Offer the nearest thing that works.** Almost always there is one: predict on the client for
   responsiveness, keep authority on the server, and reconcile. Perceived latency is usually the
   real complaint, and it has a legitimate fix.
4. **If the user reaffirms it, it is their call.** Say so plainly, implement what they asked, and
   state the exposure in one line so it is on the record. What you must not do is weaken the
   boundary *silently* or pretend the code is safe.

**Verification:** there is no playtest here. The deliverable is that the user understands the
trade-off they are choosing. If they went ahead, the code comment should say what is trusted and
why, so the next reader is not misled.

---

## 10. Auto-Route to Studio's 21 Built-in `rbx-*` Skills and Verify Stale Steps

**Trigger:** Any Studio task that overlaps Roblox's **21** built-in `rbx-*` skills in Studio
`0.751` — device-size UI testing, network latency/loss simulation, MicroProfiler or Luau heap
leaks, `SceneAnalysisService`, streaming conversion, `InputActionSystem`, analytics,
`ProcessReceipt` auditing, Open Cloud, permissions, unit tests, `ConfigService`, or **UGC
pre-upload validation & fixing (`rbx-ugc-validation`)**.

**Not this:**
- `--!strict` Luau type errors, DataStore session locking, or server-authoritative `RemoteEvent`
  design → read this repo's `references/*.md` directly (`rbx-*` skills do not cover them)
- A host whose live tool list still exposes `list_skills` / `skill` (Studio 0.745–0.746) → use
  those names instead when `list_roblox_skills` / `get_roblox_skill` are absent

**Routing:** [mcp-skills-and-open-cloud.md](mcp-skills-and-open-cloud.md#21-built-in-rbx--skills-routing--stale-step-matrix)
(21-skill matrix) + the paired `roblox-dev-skill` reference for the domain.

**Sequence:**

```text
1. list_roblox_studios  → pin studio_id once
2. list_roblox_skills   → inspect the live 21 rbx-* skills before improvising
3. get_roblox_skill     → load each matching rbx-* skill (e.g., rbx-ugc-validation, rbx-device-simulator-lua,
                          rbx-network-simulator)
4. Cross-check steps    → patch stale tool/API advice against mcp-skills-and-open-cloud.md before running:
                          • pass studio_id on every call (never phantom set_active_studio)
                          • call get_roblox_skill (never old skill) and ask user directly (never ask_questions)
                          • use Client execute_luau for LocalPlayer.PlayerGui / AbsoluteSize (works in Play)
                          • run SceneAnalysisService in Edit when static counts suffice; run HeapProfiler in Play Server
                          • record & restore settings().Network (persists across restarts and clamps silently)
                          • for rbx-ugc-validation: /validate-ugc is report-only; /fix-ugc edits a <Name>_fixed
                            copy ONLY — never edit originals and never upload/publish
                          • to toggle built-in Studio panels (e.g. Breakpoints), use list_plugin_actions + open_plugin
5. Run & verify         → execute_luau / get_console_output / screen_capture (or video_capture for motion),
                          then restore any persistent Studio settings
```

**Verification:** Confirm the target inspection, validation, or test succeeded with 0 errors in
`get_console_output`. If `rbx-network-simulator` touched `settings().Network`, read the properties
back via `execute_luau` to confirm they are restored to `0`. If `rbx-ugc-validation` ran `/fix-ugc`,
confirm the original instance is untouched and only the `<Name>_fixed` copy was modified.
