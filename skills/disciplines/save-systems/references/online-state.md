# Online state

Read when a save spans devices, grants a daily reward, or submits leaderboard scores.
A local save can cache online progress, but it is not the authority for rewards or scores.
Keep offline-only fields separate from server-owned state.

## Server time and reset boundaries

- Identify the player from the authenticated session, not a player ID supplied by the client.
- Define the reset rule explicitly (for example, midnight UTC). Use trusted server time when
  accepting the claim, not a device clock or the time an asynchronous worker runs it.
- Store the accepted period with the operation. A request accepted before reset and processed
  after it still belongs to the original period. A new request after reset belongs to the new
  period. For a local-time reset, specify the time zone and daylight-saving behavior.
- Return the server's next reset time for the UI. The countdown is informational; it does not
  authorize a grant.

## Daily reward: one grant per player per period

There are two different duplicate checks:

| Key | Prevents |
| --- | --- |
| Player + operation/request ID | Retrying the same operation after a lost reply |
| Player + reward campaign + reset period | Two separate claims for the same reward, including from different devices |

Persist the request receipt, unique grant and balance change in one transaction (or equivalent
atomic server operation). A repeated request returns its stored outcome even across reset.
A different request ID in the same period must not grant again. A uniqueness constraint or
conditional write at the authority is necessary: a client-side "already claimed" flag or
read-then-write check cannot prevent races. Scope each key to its player and operation;
reject incompatible reuse of a request ID. Keep receipts for the supported retry window,
including across reset.

If a response is lost, retry with the same request ID and reload the authoritative balance.
Do not grant locally or infer a grant from a successful HTTP response alone.

## Two devices saving the same profile

- Keep the save schema version separate from the server record revision. Return the revision
  with each read.
- On a write, compare the supplied revision and update the record plus revision atomically.
  If the revision no longer matches, reject the write and return or reload the current record.
- Keep the revision a local save is based on next to that save, so a device that was offline or
  restarted still sends the old one. Fetching the current revision just before writing defeats the check.
- Give each save an ID and store the last accepted one. A save whose reply was lost is refused on
  the retry because it already went through; if the stored ID is its own, treat it as accepted.
- After a conflict, merge only fields with an explicit merge rule or ask the player to choose.
  Never blindly resubmit an old full snapshot with the new revision.
- Do not let a profile save overwrite currency, daily claims, purchases or other server-owned
  fields. Use explicit server operations for those. A newer device timestamp does not make an
  older snapshot correct.

## Leaderboard score checks

- Derive the player from authentication and the board/season from server configuration.
- Accept only the expected score type and range. Reject missing, negative, non-finite or
  impossibly high scores as appropriate to the game.
- For a competitive board, verify the score against a server-owned run or independently
  verified gameplay evidence. A valid numeric range alone is not evidence of legitimate play.
- Bind each accepted run to its player and board. Make retries idempotent; for a best-score
  board, keep the best approved score atomically. For cumulative scores, record each run
  exactly once instead of adding every submission.
- Return the authoritative entry. Do not treat client-side ranking or score caches as proof.

## Check it locally

From the save-systems directory, run with Python 3.10+ (standard library only):

```bash
python scripts/check_online_state.py
```

The script uses a temporary SQLite database, a controlled UTC clock and separate connections
for two simulated devices. It checks:

- simultaneous claims from two devices on the same day grant once; the same request sent again
  after midnight returns its original receipt; a new day grants again;
- an injected transaction failure rolls back the claim and balance update;
- a stale revision cannot overwrite a newer save, another player's profile or the reward balance,
  and a save repeated after a lost reply is accepted without being applied twice;
- invalid or foreign-run scores are rejected, repeated submissions do not increase the
  best score, and a lower verified score cannot replace it.

Pass means all tests pass, with a zero exit status. Read the stored rows using a separate
connection, rather than trusting only the operation's return value.

This is a local reference model for a single daily reward campaign and a single best-score
board. It does not test an actual backend, network retries, authentication, distributed
transactions or device sync. Repeat the same cases against your game's real server using
disposable players, including a dropped successful response and real concurrent requests.
