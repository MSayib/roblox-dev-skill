# Verification · 24 December 2026

[Overview](../README.md) · [Reproduction steps](testing.md) · [Studio probe results](studio-0.751.csv)

## What changed

MacStudio, WindowsStudio64 and Studio `version()` agreed on `0.751.0.7511598`. The [WindowsStudio64 endpoint](https://clientsettings.roblox.com/v2/client-version/WindowsStudio64) supplied the [full dump](https://setup.rbxcdn.com/version-f4c79f07a7ec40d0-Full-API-Dump.json). The comparison goes directly from the previous local snapshot `0.749.0.7491426` to this build. It cannot identify the intermediate build that introduced each change.

The diff produced 272 events. The original filter surfaced 187. Fixing mixed getter/setter security surfaced two more, leaving 189 for review and 83 filtered out. The split contained 983 classes, 682 enums, 281 files ending in Service, 363 Service-tagged classes, 48 deprecated classes and 586 deprecated members.

| Probe | Observation |
|---|---|
| Mixed security | Player.Presence read Connected during Play. Terrain.TerrainDelta is tagged NotScriptable and failed lookup despite a write security field of None. |
| Vector buffers | Both widths round-tripped. Reading two components returned Z = 0. The library and fastcall flags were true on PC and Mac Studio, PC and Mac desktop clients, Android and iOS. |
| Serialization | Binary preserved a table with score 37 in all four contexts. Json encode and decode and Luau encode reported unimplemented. |
| CSG | NegateAsync and SeparateAsync returned tables in Edit. Game scripts lacked PluginOrOpenCloud. The probe did not verify mesh quality. |
| Camera | A new Camera kept Perspective and size 35 after requesting Orthographic and 43. Check readback on the target build. |
| MCP | 50 tool schemas, 21 Roblox guides retrieved, 33 tool rows in the [Studio guide](https://create.roblox.com/docs/studio/mcp) dated December 18. An Edit change during Play left the running server source unchanged. |

The [CSV](studio-0.751.csv) separates lookups from calls and values. A function lookup shows presence, not authorization to call it. If construction or service lookup failed, child members were not exercised. A nil result on a setter means it returned without throwing. Actor denotes a Script under an Actor, not a claim of parallel thread safety. No publishing, purchases, generation uploads or permission changes were exercised. [Luau 0.750](https://github.com/luau-lang/luau/releases/tag/0.750) and [0.751](https://github.com/luau-lang/luau/releases/tag/0.751) are upstream releases checked separately from Studio.

## Studio and Rojo

The first local run exposed missing universe services and default chat channels. The final suite ran in a dedicated published test universe through Rojo 7.8.1 on 34871. The plugin cases ran in Edit. The server total includes one Actor. The legacy image placeholder and mismatched asset ID produced load errors even with green script counters. Their replacements now have explicit image load assertions.

```text
[SKILLTEST] DONE server cases=108 ok=108 runtime-error=0 infinite-yield=0 late=0 expect-pass=30 expect-fail=0
[SKILLTEST] DONE client cases=28 ok=28 runtime-error=0 infinite-yield=0 late=0 expect-pass=7 expect-fail=0
[SKILLTEST] DONE plugin cases=3 ok=3 expect-pass=2 expect-fail=0
```

The 147 extracted blocks included 62 with preludes or expectations. Strict analysis with luau-lsp 1.71.0 reported zero unresolved names and zero unexplained findings. Eight blocks were explicitly excluded from runtime by the suite rules. API audit reported zero defects and nine informational capability notes.

The coin example retained all three coins after malformed requests and 50 out-of-range calls. One nearby claim plus a repeat left two coins, including the distant one. Two B presses toggled the shop from hidden to visible and back.

## Solar Wake

A separate local Rojo build ran in Studio Play. Invalid inputs before Start created no race attributes. A keyboard-driven run followed the server's route `232212123232212323` to Finish with 18 hits, 3 hull and 3,350 points. Clicking Retry and Right produced lane 3 and reset score to zero while preserving Best. Three misses then produced Wipeout. Studio video capture returned completed with no warnings. The [silent GIF](../examples/solar-wake/play.gif) shows a segment of that run. This test did not publish the game or exercise physical mobile or gamepad devices.

## Codex discovery

Codex CLI 0.179.0 ran [nine selected prompts](testing.md#evals) out of 120 in isolated, read-only sessions. Cases 25, 84, 91, 112, 117, 118 and 119 returned matching text from the installed guides. Neither Unity (116) nor Kotlin (120) did. That gives seven true positives and two true negatives with no observed routing errors in the sample.

This measures guide discovery. It does not certify every answer. For example, case 25 suggested stopping Play first, though this Studio build allowed editing the Edit copy during Play. The normal user catalog exceeded Codex's skill context budget, so the isolated result does not establish automatic discovery there. See the [explicit path workaround](installation.md). ChatGPT upload was not tested.
