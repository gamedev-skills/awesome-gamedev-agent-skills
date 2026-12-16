---
name: roblox-teleport-servers
description: >
  Roblox teleporting and cross-server work: TeleportService TeleportAsync with TeleportOptions,
  reserved servers, party and follow teleports, teleport data, TeleportInitFailed retries,
  MessagingService announcements, MemoryStoreService server lists and matchmaking queues, level-gated
  servers, ping and server region. Use for lobby-to-match flows, "teleport failed", players landing
  in the wrong server, or cross-server messages. Not for saving player data or session locks
  (`roblox-datastores`) or RemoteEvents inside one server (`roblox-networking`).
---

# Roblox teleports and cross-server systems

Move players between places and servers, and let servers find each other, without trusting the
client or losing data. All patterns here are for server `Script`s unless marked otherwise.

**The code blocks are illustrative.** They leave out the validation, eligibility checks, data
saving and session recovery that only the project can supply (marked in comments). Do not paste
them into production as they are: implement those missing pieces, or tell the user which are still
open.

## Workflow

1. **Discover the project structure first.** Do not assume a `src` folder. Look for
   `default.project.json` or another Rojo config, or list the places and folders on disk; in Studio
   with the MCP server, list `ServerScriptService`, `ReplicatedStorage` and `ServerStorage` before
   editing. Use what you find as `<project-root>` below.
2. **Inventory what exists.**
   `rg -n "TeleportService|TeleportAsync|MessagingService|MemoryStoreService" <project-root>` (or the
   Studio MCP `script_grep` tool). Extend the project's teleport wrapper and retry handler if it has
   them; two `TeleportInitFailed` handlers retry the same player twice.
3. **Confirm the places.** `TeleportAsync` takes a place ID. Ask for real IDs instead of inventing
   them. Group teleports and Studio-test teleports work only inside one experience.
4. **Pick the destination type** from the table below, and decide on the server who may go there.
5. **Hand data off safely**: save and release the session first (see "Data safety").
6. **Handle both failure paths**: the call throwing, and `TeleportInitFailed` later. Use one retry
   budget and one in-progress guard per player (see "Failures and retries").
7. **Verify the destination.** The arrival server re-checks access; anyone can reach a public server
   through ordinary joins.
8. **Check** with the commands and Studio steps in "Final check".

## Destinations

| Goal | Set on `TeleportOptions` |
|---|---|
| Any public server of a place | nothing |
| A specific public server | `ServerInstanceId` = that server's `game.JobId` |
| A reserved (developer-controlled) server | `ReservedServerId` = a GUID you generate and keep |
| A player's VIP (private) server | `VipServerId` = that server's `game.PrivateServerId` |
| Public, ignoring an inferred VIP return | `ForcePublicServer = true` |

Set only one of these; combining them raises an error. `ShouldReserveServer`,
`ReservedServerAccessCode` and `ReserveServerAsync()` are deprecated. Existing code that uses them
still runs; write new code with `ReservedServerId`, and migrate old code only when asked.

### Party into one reserved server

```lua
local HttpService = game:GetService("HttpService")
local SocialService = game:GetService("SocialService")
local TeleportService = game:GetService("TeleportService")

local function sendParty(leader: Player, placeId: number)
    local group = { leader }
    if leader.PartyId ~= "" then
        group = SocialService:GetPlayersByPartyId(leader.PartyId)  -- only members in this server
    end

    local options = Instance.new("TeleportOptions")
    options.ReservedServerId = HttpService:GenerateGUID(false)  -- keep it to add players later
    options:SetTeleportData({ mode = "Normal" })

    return pcall(function()
        return TeleportService:TeleportAsync(placeId, group, options)
    end)
end
```

Pass the whole group in one call (at most 50 players) so they share a destination. A party is not
permission: check each member's eligibility before building the list.

A reserved server knows itself by
`game.PrivateServerId ~= "" and game.PrivateServerOwnerId == 0`. Its `PrivateServerId` equals the
`ReservedServerId` in production, but not necessarily in Team Test.

### Follow a player to their server

```lua
local TeleportService = game:GetService("TeleportService")

local function follow(player: Player, targetUserId: number)
    local ok, inThisServer, lookupError, placeId, jobId = pcall(function()
        return TeleportService:GetPlayerPlaceInstanceAsync(targetUserId)
    end)
    if not ok or inThisServer or not placeId or not jobId then
        return false, lookupError
    end
    local options = Instance.new("TeleportOptions")
    options.ServerInstanceId = jobId
    return pcall(function()
        TeleportService:TeleportAsync(placeId, { player }, options)
    end)
end
```

The lookup works only within the same experience, not in Studio testing, and its `JobId` cannot be
used to enter a reserved server (use that server's `ReservedServerId` from your own registry). When
`targetUserId` comes from a client, validate the type, rate limit it, and check that this player may
follow that one (friends or party, for example).

## Teleport data

`options:SetTeleportData(value)` travels through the client. Treat it like any client input.

- Send context: mode, map vote, party leader UserId, return place.
- Never send currency, items, stats, level, permissions or anything the destination would grant.
  The destination loads those from DataStores, or from MemoryStores for short-lived match state.
- Values only: booleans, numbers, strings, value types and tables of these without mixed keys.
  Instances and functions are removed.
- Roblox documents no byte limit for teleport data, so do not state one. Keep it to a few small
  fields; for anything larger send an ID and look the record up on arrival.

```lua
local Players = game:GetService("Players")

local APPROVED_SOURCES = { [1234567890] = true }  -- your place IDs
local MODES = { Newbie = true, Normal = true, Pro = true }

local function onArrive(player: Player)
    local join = player:GetJoinData()
    local mode = "Newbie"
    local data = join.TeleportData
    if APPROVED_SOURCES[join.SourcePlaceId] and type(data) == "table"
        and type(data.mode) == "string" and MODES[data.mode] then
        mode = data.mode                          -- a hint; eligibility is checked separately
    end
    player:SetAttribute("RequestedMode", mode)
end

Players.PlayerAdded:Connect(onArrive)
for _, player in Players:GetPlayers() do task.spawn(onArrive, player) end
```

`GetJoinData()` (server) only returns teleport data that a Roblox server sent with this player in
the past 48 hours, and it identifies the source place. The contents can still be abused.
`TeleportService:GetLocalPlayerTeleportData()` (client) has no such checks; use it for UI only.

## Failures and retries

A teleport fails in two ways: `TeleportAsync` throws, or it returns and `TeleportInitFailed` fires
later while the player is still in the server. Handle both, with one shared cap.

| `Enum.TeleportResult` | Retry? | Action |
|---|---|---|
| `Failure` | yes | back off and retry the same options |
| `Flooded` | yes, slowly | wait much longer (Roblox's sample uses 15 s) |
| `GameFull` | not blindly | pick another server, or retry a few times if this one is required |
| `GameEnded` | no | that server is gone: drop it from your registry, choose a new one |
| `IsTeleporting` | no | a teleport is already running; wait for it |
| `GameNotFound` | no | wrong or unavailable destination: log the place ID |
| `Unauthorized` | no | access settings or VIP permission: tell the player |
| `Success` | no | nothing to do |

The `Failure` and `Flooded` handling follows Roblox's sample; the other rows are judgment from what
each result means.

Two rules keep retries bounded and unique:

- **One budget per teleport operation.** The `TeleportAsync` wrapper and the `TeleportInitFailed`
  handler both spend from the same `attempts` counter, so their limits cannot add up. Every
  `TeleportAsync` call costs one attempt.
- **One operation per player.** A per-player guard rejects a second request while one is running,
  so overlapping requests and duplicate retries cannot start. Every way out goes through `abandon`
  (give up, with session recovery) or the release in `PlayerRemoving`.

```lua
local Players = game:GetService("Players")
local TeleportService = game:GetService("TeleportService")

local MAX_ATTEMPTS = 4          -- total TeleportAsync calls per operation, retries included
local OPERATION_TIMEOUT = 120   -- seconds; safety net so the guard cannot stay held forever

type Operation = { attempts: number, retrying: boolean }
local active: {[Player]: Operation} = {}   -- the guard and the budget, in one table

-- Project-specific: re-claim the player's data session, reload it, re-enable trades and
-- purchases, and tell the client. Not implemented here; see "Data safety around teleports".
local function recoverSession(player: Player, reason: string)
    warn("Teleport abandoned", player.UserId, reason)
end

-- The only give-up path. Releases the guard and recovers the session, once per operation.
local function abandon(player: Player, op: Operation, reason: string)
    if active[player] ~= op then return end   -- already finished, replaced or released
    active[player] = nil
    if player.Parent == Players then
        recoverSession(player, reason)
    end
end

-- Spends attempts from each player's operation. Returns true when TeleportAsync returned.
local function callWithBudget(ops: {[Player]: Operation}, placeId: number,
    players: {Player}, options: TeleportOptions?)
    while true do
        local used = 0
        for _, player in players do
            local op = ops[player]
            if active[player] ~= op or player.Parent ~= Players then
                return false, "cancelled"
            end
            used = math.max(used, op.attempts)
        end
        if used >= MAX_ATTEMPTS then return false, "retry budget exhausted" end

        for _, player in players do ops[player].attempts += 1 end
        local ok, result = pcall(function()
            return TeleportService:TeleportAsync(placeId, players, options)
        end)
        if ok then return true, result end

        used += 1
        if used >= MAX_ATTEMPTS then return false, result end
        task.wait(2 ^ (used - 1) + math.random())
    end
end

-- Entry point for every teleport. Call it only after eligibility checks and the data save.
local function teleport(placeId: number, players: {Player}, options: TeleportOptions?)
    for _, player in players do
        if active[player] then return false, "teleport already in progress" end
    end

    local ops: {[Player]: Operation} = {}
    for _, player in players do
        local op: Operation = { attempts = 0, retrying = false }
        ops[player] = op
        active[player] = op
        task.delay(OPERATION_TIMEOUT, function()
            abandon(player, op, "timed out")
        end)
    end

    local ran, success, result = pcall(callWithBudget, ops, placeId, players, options)
    if not ran then
        success, result = false, success   -- an error was thrown: success holds the message
    end
    if not success then
        for _, player in players do
            abandon(player, ops[player], tostring(result))   -- the initial call gave up
        end
    end
    return success, result
end

TeleportService.TeleportInitFailed:Connect(function(player, result, message, placeId, options)
    local op = active[player]
    if not op or op.retrying then return end    -- not ours, or a retry is already waiting
    if result == Enum.TeleportResult.IsTeleporting then return end

    local retryable = result == Enum.TeleportResult.Failure
        or result == Enum.TeleportResult.Flooded
    if not retryable or op.attempts >= MAX_ATTEMPTS then
        abandon(player, op, `{result.Name}: {message}`)
        return
    end

    op.retrying = true
    local base = if result == Enum.TeleportResult.Flooded then 15 else 1
    task.wait(base * 2 ^ (op.attempts - 1) + math.random())
    local ran, ok, err = pcall(callWithBudget, { [player] = op }, placeId, { player }, options)
    op.retrying = false
    if not ran then ok, err = false, ok end   -- an error was thrown: ok holds the message
    if not ok then
        abandon(player, op, tostring(err))      -- retry threw or the budget ran out
    end
end)

-- Success also ends here: the player leaves this server. Release the guard on every exit.
Players.PlayerRemoving:Connect(function(player)
    active[player] = nil
end)
```

A group teleport gives each player an operation with the same starting budget; the wrapper spends
one attempt from each per call. A retry from the handler moves only the failed player, so keep the
same `ReservedServerId` in the options when the group must stay together. The timeout abandons an
operation whose call succeeded but whose player never left and never got an event; raise it if
destinations load slowly.

Pass the event's `teleportOptions` back: it is rebuilt to reach the same destination with the same
teleport data. For group teleports the event fires once per failed player.

## Data safety around teleports

The destination server can load a player before the origin has finished saving, which is how items
roll back or duplicate. `$roblox-datastores` owns session locking and save code; this is the order
a teleport needs:

1. Mark the player as leaving, and stop trades, purchases and drops for them.
2. Save and release the session lock in one write. If it fails, cancel the teleport.
3. Only then call `TeleportAsync`. Stop autosave from re-claiming the released session.
4. The destination claims the lock before loading, waiting with backoff if it is still held.
5. If the teleport is abandoned, re-claim the session and reload before re-enabling actions. Run
   this from the single `abandon` function, so it covers the initial call running out of retries,
   a non-retryable result, an exhausted budget and the timeout alike.

`PlayerRemoving` still fires when a player teleports away; make that save a no-op once the session
has been released.

## Cross-server work

Read `references/cross-server.md` before building a server list, matchmaking queue, level-gated
servers or cross-server announcements. The choice of primitive:

| Need | Use |
|---|---|
| "something happened" to all running servers | `MessagingService` (best effort, 1 kB) |
| live list of servers, with expiry | `MemoryStoreService` sorted map |
| waiting line for matches | `MemoryStoreService` queue |
| anything that must survive | DataStores (`$roblox-datastores`) |

```lua
local MessagingService = game:GetService("MessagingService")

-- Subscribe once per server at startup, not once per player.
local ok, err = pcall(function()
    MessagingService:SubscribeAsync("Announce", function(message)
        local data = message.Data  -- also message.Sent (Unix seconds)
        if type(data) == "table" and type(data.text) == "string" then
            print("Announcement:", data.text)
        end
    end)
end)
if not ok then warn("subscribe failed", err) end

local sent, publishError = pcall(function()
    MessagingService:PublishAsync("Announce", { text = "Event starts in 5 minutes" })
end)
if not sent then warn("publish failed", publishError) end
```

Text typed by a player must pass Roblox text filtering before other players see it.

## Ping and region

`Player:GetNetworkPing()` returns round-trip latency **in seconds**. Compute it on the server and
replicate it so clients can show everyone's ping:

```lua
local Players = game:GetService("Players")

while true do
    for _, player in Players:GetPlayers() do
        player:SetAttribute("PingMs", math.round(player:GetNetworkPing() * 1000))
    end
    task.wait(2)
end
```

A `LocalScript` may call it only for `Players.LocalPlayer`.

What the platform allows for regions:

- `game.ServerRegion` is a read-only string holding a three-letter IATA airport code (for example
  `IAD`, `LAX`, `LHR`, `NRT` or `SYD`) for the datacenter region hosting the current server. It is
  an empty string in Studio, on the client, and when the server's region is unknown, so read it on
  the server, handle `""`, and send it through an attribute or remote if the UI needs it.
- Developers still cannot choose the hosting region. `TeleportOptions` has no region field, and a
  script cannot choose or move where a server runs, reserved servers included.
- `LocalizationService:GetCountryRegionForPlayerAsync(player)` returns the **player's** country
  from IP geolocation. It is not the server's location.
- Grouping players by country into reserved servers is possible, but it does not guarantee the
  server is near them, and it splits a small player base.
- For public servers, Roblox matchmaking already scores latency; its weight is adjustable in the
  Creator Dashboard matchmaking configuration. Prefer that over a hand-built region system.
- Matchmaking does not place players into reserved servers.

Do not promise players a region you cannot choose. If you show one, show what `game.ServerRegion`
reports (when it is not empty), with measured ping, and let players leave.

## Gotchas

- **Teleport does nothing, no error** → it failed after the call returned; connect
  `TeleportInitFailed` and log `result.Name` and `message`.
- **Items duplicate or progress rolls back after teleport** → destination loaded before origin
  saved; release the session lock before teleporting and claim it before loading.
- **Exploiter arrives with money or a Pro rank** → destination trusted teleport data; load from
  DataStores and re-check eligibility on arrival.
- **Error when setting up options** → two routing fields on one instance; use a new
  `TeleportOptions` per destination.
- **Party split across servers** → one call per member; pass them all in one `TeleportAsync`.
  Members in other servers must be teleported by their own server to the same `ReservedServerId`.
- **Can't rejoin a match** → the GUID was discarded; store it. `JobId` is per running instance and
  is not a reserved server ID.
- **Player returns from a match into a VIP server** → single-player teleports can infer it; set
  `ForcePublicServer = true` if that is not wanted.
- **Endless teleport loop** → retry handler without an attempt cap, two handlers, or wrapper and
  handler each with their own cap; share one budget per operation.
- **Player can never teleport again** → the in-progress guard was never released; every exit must
  reach `abandon` or `PlayerRemoving`, and keep the timeout.
- **Data not recovered after a failed teleport** → only the failure event recovered the session;
  the initial call giving up must call the same `abandon`.
- **Private-server logic wrong only in Studio** → `PrivateServerId` and `JobId` are empty in Test
  mode, and every Team Test server is private.
- **Cross-server message sometimes missing** → delivery is not guaranteed; keep the truth in a
  MemoryStore or DataStore and treat the message as a hint to re-read.
- **MemoryStore throttled as the game grows** → every lobby polls `GetRangeAsync`, which costs one
  request unit per returned item; cache per server and poll less often.
- **Public "Pro" server contains new players** → ordinary joins bypass your lobby; use reserved
  servers or validate on arrival and redirect.

## Final check

```bash
# <project-root> is the folder found in step 1. Expect no hits in new code: deprecated or client-side teleport APIs.
rg -n "ShouldReserveServer|ReservedServerAccessCode|ReserveServer(Async)?\(|TeleportToPlaceInstance|TeleportToPrivateServer|TeleportPartyAsync|TeleportService:Teleport\(" <project-root>
rg -n "TeleportAsync" <project-root>        # each call inside pcall, server scripts only
rg -n "TeleportInitFailed" <project-root>   # at least one capped handler if TeleportAsync is used
rg -n "TeleportData" <project-root>         # no hit may grant currency, items, stats or access
rg -n "(PublishAsync|SubscribeAsync|GetRangeAsync|ReadAsync|AddAsync)\(" <project-root>  # each inside pcall
```

Then playtest. Studio's **Test** and **Team Test** modes run `TeleportAsync` between places of the
same experience; with the Studio MCP server connected, use `start_stop_play`, trigger the
teleport, and read `get_console_output` on both sides. Deprecated teleport methods,
`GetPlayerPlaceInstanceAsync` and `VipServerId` teleports do not work in testing.

For those, and for real server IDs, party behavior and MemoryStore or MessagingService across
several servers, ask the user to publish a separate test place, join in the Roblox app (two accounts
or devices where a party or follow is involved), and report the Output and Developer Console lines
from both servers. Say which cases were run and which were not.

## Resources

- Read `references/cross-server.md` when building a server registry, matchmaking queue,
  Newbie/Normal/Pro server selection, or when sizing MessagingService and MemoryStore traffic.

## Related skills

- `$roblox-datastores`: saving, session locks, request budgets.
- `$roblox-networking`: validating the remote that asks to teleport.
- `$roblox-studio-workflow`: test modes, Studio MCP and reporting what was tested.

## Version notes

Last verified 2026-12-15.

- `ReservedServerId` and `VipServerId` were announced in late October 2026; the access-code fields
  and `ReserveServerAsync` are deprecated.
- `TeleportAsync` testing in Studio was announced in early November 2026. Older advice that
  teleports only work in the published game applies to earlier Studio versions and to the
  deprecated methods.
- `TeleportAsync`: at most 50 players per call.
- `DataModel.ServerRegion` (`game.ServerRegion`): read-only string, a three-letter IATA airport
  code of the datacenter region hosting the server; empty in Studio, on the client, or when the
  region is unknown. Developers still cannot choose the hosting region.

Sources: `https://create.roblox.com/docs/projects/teleport`,
`https://create.roblox.com/docs/projects/teleport-private-servers`,
`https://create.roblox.com/docs/reference/engine/classes/TeleportService`,
`https://create.roblox.com/docs/reference/engine/classes/TeleportOptions`,
`https://create.roblox.com/docs/reference/engine/enums/TeleportResult`,
`https://create.roblox.com/docs/reference/engine/classes/Player`,
`https://create.roblox.com/docs/reference/engine/classes/DataModel`,
`https://create.roblox.com/docs/reference/engine/classes/SocialService`,
`https://create.roblox.com/docs/reference/engine/classes/LocalizationService`,
`https://create.roblox.com/docs/reference/engine/classes/MessagingService`,
`https://create.roblox.com/docs/matchmaking`,
`https://create.roblox.com/docs/matchmaking/attributes-and-signals`,
`https://devforum.roblox.com/t/4963250`,
`https://devforum.roblox.com/t/4977640`.
