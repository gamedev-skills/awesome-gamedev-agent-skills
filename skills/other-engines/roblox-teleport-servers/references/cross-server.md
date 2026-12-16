# Cross-server systems: registry, matchmaking, tiers and limits

Contents:
- Limits to design against
- Live server list
- Level-gated servers (Newbie, Normal, Pro)
- Matchmaking queue
- Testing

## Limits to design against

Checked 2026-12-06; Roblox says these can change.

MessagingService (delivery is best effort, usually within 1-2 seconds):

| Limit | Maximum |
|---|---|
| Message size | 1 kB |
| Topic name | 1-80 characters |
| Messages sent per server | 600 + 240 * players in the server, per minute |
| Messages received per topic | 40 + 80 * servers, per minute |
| Messages received for the whole game | 400 + 200 * servers, per minute |
| Subscriptions per server | 20 + 8 * players in the server |
| Subscribe requests per server | 240 per minute |

MemoryStoreService (quotas are per game, not per server):

| Limit | Maximum |
|---|---|
| Request units | 1,000 + 120 * concurrent users, per minute |
| Memory | 64 KB + 1.2 KB * users |
| Sorted map or queue | 1,000,000 items, 100 MB |
| Key and sort key (sorted map, hash map key) | 128 characters |
| Value | 32 KB |
| Expiration | up to 3,888,000 seconds (45 days) |
| `GetRangeAsync` count / `ReadAsync` count | 200 / 100 |

`GetRangeAsync` and `ReadAsync` cost one request unit per returned item, and `ReadAsync` costs one
more for every two seconds it waits. A sorted map or queue lives on a single partition, so shard a
very busy one (for example one map per tier). Paid Extended Services can raise memory store quotas.

## Live server list

Each game server writes a short-lived entry on a heartbeat. A server that crashes stops refreshing
and expires by itself.

```lua
local MemoryStoreService = game:GetService("MemoryStoreService")
local Players = game:GetService("Players")

local TIER = "Normal"
local HEARTBEAT, TTL = 30, 90
local servers = MemoryStoreService:GetSortedMap("Servers_" .. TIER)

if game.JobId ~= "" then  -- empty in Studio Test mode
    local key = game.JobId

    task.spawn(function()
        while true do
            local ok, err = pcall(function()
                servers:SetAsync(key, {
                    players = #Players:GetPlayers(),
                    max = Players.MaxPlayers,
                }, TTL, #Players:GetPlayers())
            end)
            if not ok then warn("heartbeat failed", err) end
            task.wait(HEARTBEAT + math.random() * 5)
        end
    end)

    game:BindToClose(function()
        pcall(function() servers:RemoveAsync(key) end)
    end)
end
```

In a lobby, read at most once every few seconds per server and send clients the cached result:

```lua
local MemoryStoreService = game:GetService("MemoryStoreService")
local servers = MemoryStoreService:GetSortedMap("Servers_Normal")
local cache = {}

task.spawn(function()
    while true do
        local ok, items = pcall(function()
            return servers:GetRangeAsync(Enum.SortDirection.Descending, 20)
        end)
        if ok then cache = items end  -- each item: key, value, sortKey
        task.wait(10)
    end
end)
```

Reserved servers cannot be reached by `JobId`. For them, key the entry by the reserved server ID
(`game.PrivateServerId` in production) and join with `ReservedServerId`. For public servers, key by
`game.JobId` and join with `ServerInstanceId`. A listed count is stale: expect `GameFull` and
`GameEnded`, and remove dead entries.

The client picks a row by sending an ID. Accept it only if it is in the server's cache, then check
eligibility again.

## Level-gated servers (Newbie, Normal, Pro)

Decide the tier on the server from saved data. Never accept a level from a remote or teleport data.

```lua
local TIERS = {
    Newbie = { min = 0, max = 19 },
    Normal = { min = 20, max = 79 },
    Pro = { min = 80, max = math.huge },
}

local function mayEnter(level: number, tierName: unknown): boolean
    if type(tierName) ~= "string" then return false end
    local tier = TIERS[tierName]
    return tier ~= nil and level >= tier.min and level <= tier.max
end
```

Whether high-level players may visit lower tiers is a design decision; encode it in the table.

Enforce twice:

1. **Lobby:** the teleport remote handler calls `mayEnter` with the server-loaded level.
2. **Arrival:** the destination loads the level itself and calls `mayEnter` for its own tier. If it
   fails, send the player back with a message.

Choose how a destination knows its tier:

- **One place per tier**: the place ID is the tier. Public servers work, but set the place's access
  control to server teleports within the experience, and still check on arrival.
- **Reserved servers**: the lobby creates the GUID and writes `reservedId -> tier` to a MemoryStore
  hash map or DataStore before teleporting. The match server reads it by `game.PrivateServerId`.
  Do not take the tier from teleport data. Refresh the record while the server lives, and handle
  the Team Test case where the two IDs differ.

Roblox's custom matchmaking attributes can instead bias public matchmaking by skill. That is a
preference score, not a gate.

## Matchmaking queue

A queue holds who is waiting. `TeleportAsync` can only move players who are in the calling server,
so lobbies do two jobs: one forms matches, and each lobby teleports its own players.

1. On join request: `queue:AddAsync(player.UserId, 60, 0)`, and refresh while the player waits.
2. A matcher loop reads a full group, writes each member's assignment, then removes the items.
3. Every lobby polls the assignment for its waiting players and teleports them to the same
   `ReservedServerId`.

```lua
local HttpService = game:GetService("HttpService")
local MemoryStoreService = game:GetService("MemoryStoreService")

local MATCH_SIZE = 4
local queue = MemoryStoreService:GetQueue("Match_Normal", 30)  -- invisibility timeout
local assignments = MemoryStoreService:GetHashMap("Assignments")

local function formMatch()
    local ok, items, readId = pcall(function()
        return queue:ReadAsync(MATCH_SIZE, true, 0)  -- all or nothing, do not wait
    end)
    if not ok or #items < MATCH_SIZE then return end

    local reservedId = HttpService:GenerateGUID(false)
    local wrote = pcall(function()
        for _, userId in items do
            assignments:SetAsync(tostring(userId), reservedId, 60)
        end
    end)
    if wrote then
        pcall(function() queue:RemoveAsync(readId) end)  -- before the invisibility timeout ends
    end
end
```

If writing fails, the items become visible again after the invisibility timeout. That also means a
player can be matched twice, so make assignment idempotent: a lobby ignores assignments for players
who are not waiting.

A queue cannot delete a specific unread item. For cancel or disconnect, keep a separate "waiting"
record (or accept short expiry) and have the lobby ignore stale assignments. Match servers should
start or return players after a timeout when fewer than `MATCH_SIZE` arrive.

A `MessagingService` publish can tell lobbies to check assignments sooner. Keep the poll as the
fallback, since the message may not arrive.

## Testing

- `MemoryStoreService` requires a published place. Studio data is isolated from production, and
  Studio quotas are small because there is one user.
- One Studio server cannot show cross-server behavior. Ask the user to run the published test place
  with at least two servers and report both Output logs.

Sources: `https://create.roblox.com/docs/cloud-services/memory-stores`,
`https://create.roblox.com/docs/cloud-services/memory-stores/queue`,
`https://create.roblox.com/docs/cloud-services/memory-stores/sorted-map`,
`https://create.roblox.com/docs/cloud-services/memory-stores/hash-map`,
`https://create.roblox.com/docs/reference/engine/classes/MemoryStoreQueue`,
`https://create.roblox.com/docs/reference/engine/classes/MessagingService`,
`https://devforum.roblox.com/t/2835576`.
