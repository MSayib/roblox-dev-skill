# Solar Wake

A solo hovercraft time trial. Fly through the gold diamond at each cyan gate. A red barrier costs one of three lives and resets your streak. Each clean gate pays 100 points, plus 25 per consecutive hit up to 200 per gate. A perfect run is worth 3,350 points.

![Recorded Studio run](play.gif)

## Run it

From the repository root with [Rojo](https://rojo.space/) installed, build a separate place.

```bash
rojo build examples/solar-wake/default.project.json -o SolarWake.rbxl
```

Open the file in Roblox Studio and press **Play**. The course appears on the client at runtime. The place is self-contained and needs no asset uploads, DataStores or API access.

| Action | Keyboard | On screen | Gamepad binding |
|---|---|---|---|
| Start or retry | Space | Start or Retry | A |
| Switch lanes | A / D or arrows | Left / right | D-pad |

## What to change

- [Race.server.luau](Race.server.luau) generates a new route each round. Adjacent gates are at most one lane apart. The server checks presence, command, phase and timing. It resolves overdue gates before accepting movement. Best scores last until disconnect.
- [Pilot.client.luau](Pilot.client.luau) draws the ship, solar disc and track locally and reuses the next four gates. Change the palette or geometry here. [default.project.json](default.project.json) holds the Input Action System bindings.
- The implementation follows [server validation](../../references/worked-examples.md#1-add-a-server-authoritative-feature), [input](../../references/input-action-system.md), [UI](../../references/ui-systems.md) and [playtest verification](../../references/mcp-integration.md). All game art is made of parts and UI. No external models or libraries are required.

## Repeat the playtest

1. In a fresh session, send an invalid command and a movement before Start. The player should have no race state on the server.
2. Press Space. Observe `Route`, `Lane`, `Gate`, `Hull` and `Score` on the server's Player. The route uses lanes 1–3 from left to right. Match the current gate before it reaches the ship.
3. Miss three gates. Expect Wipeout. Retry and verify the score resets while Best remains.
4. Match all 18. Expect Finish, 3 hull, a streak of 18 and 3,350 points. Repeating Start during the run must not reset it.

[Studio evidence](../../docs/verification-0.751.md) covers desktop Play. Test gamepad, real mobile devices, latency, accessibility and multiple players before public release. The route is visible to clients. Keep scores recreational unless you add protections against automated play.
