---
name: asset-budget
description: >
  Prices a batch of generated game media before spending: per-call quote ceilings, a budget file the
  agent checks between calls, and a spend log. Use for "how much will 40 sprites cost", a fixed
  credit balance, or when a generation batch must stop at a number. Not for art direction or QA of
  the output (create-game-assets), or mixing sound (audio-design).
---

# Asset Budget

A generated asset set has a price, and it is discoverable before the batch starts. Get the
ceiling per call, write it into a budget file, refuse calls that would pass it, and keep a log
so the total is a number you can show rather than a surprise on an invoice.

## When to use

- Before a batch of generated sprites, tiles, portraits, voice lines or music.
- When the user names a ceiling ("keep it under $5", "I have N credits left").
- When a provider prices per call and the price varies by model or by output size.

**Not for:** choosing the art direction or fixing what came back (`create-game-assets`); sound
design once the files exist (`audio-design`); engine import settings (`godot-tilemap`,
`unity-tilemap-2d`).

## Workflow

1. **Find the pricing surface before generating anything.** Prefer a tool that quotes a price
   for the exact call. On MartLLM, `quote` returns `cost_usd` and `max_cost_usd` and
   `generate_*` takes the returned ceiling back as `max_cost`, so the server refuses rather
   than overspends. The model list and prices are readable with no key. On a provider with no
   quote endpoint, price one cheapest call, multiply, and say that the total is an estimate
   from one sample.
2. **Write the budget file first.** Copy `assets/budget.json` and set `ceiling_usd`, the batch
   item list, and the model per item. Nothing is generated until the file exists.
3. **Quote each item, then check it.** Run `python scripts/budget_check.py budget.json --quote`
   to see which items fit and where the batch crosses the ceiling. Drop or downgrade items
   until it passes; a batch that needs a wider ceiling is a decision for the user, not a
   silent overspend.
4. **Generate one item and reconcile.** A quote is a bound, not an invoice. Compare the actual
   charge with the quote and record both. If a provider returns a real charge over its own
   quoted ceiling, stop the batch and say so.
5. **Generate the rest, cheapest first.** Write each result into the log as it lands, so an
   interrupted batch still reconciles. On failure, retry once and count the retry, because a
   failed call can still be charged.
6. **Check the batch.** Run `python scripts/budget_check.py budget.json --reconcile` and read
   the total. Report the spent figure, the remaining balance, the item count and anything
   dropped. Hand the files on to `create-game-assets` for normalization and QA.

## Patterns

Label the batch with the item it belongs to, so the log can be reconciled against the manifest:

```json
{"item": "player-idle", "model": "…", "quote_usd": 0.02, "max_cost_usd": 0.02}
```

## Gotchas

- **A quote bounds one call, not the batch.** Ten calls at a two-cent ceiling can spend twenty
  cents. The ceiling has to be multiplied by the item count, then checked against the balance.
- **Generated retries are billable.** A timed-out call may still charge and may still deliver.
  Poll for the result before retrying, or pay twice.
- **A ceiling is enforced per call by the server, not by the arithmetic in the prompt.** Pass
  the quoted value back as `max_cost`; a model that quietly returns a pricier variant then
  gets rejected instead of billed.
- **Prices move per model and per size.** Never hard-code a price into a script; always quote.
  A batch priced last week can be wrong today.
- **The balance can be lower than the batch.** Read the balance before the quote loop and stop
  early when the remaining items no longer fit.
- **Prepaid credit is not a subscription.** It does not roll over on a date and it is gone when
  spent. Treat the balance as the hard ceiling for the whole session.

## Resources

- Copy `assets/budget.json` when starting a batch; it carries the fields the checker reads.
- Run `scripts/budget_check.py --help` before the first use.
- Read `references/quote-contract.md` when the provider's quote fields are not `cost_usd` and
  `max_cost_usd` and have to be mapped.

## Related skills

- `create-game-assets` owns the style guide, generation briefs, normalization, QA and licence
  records; this skill only decides what may be spent.
- `audio-design` for how generated speech and music get used once they exist.

## Version notes

Last verified 2026-12-25.

- MartLLM `quote` returns `cost_usd` and `max_cost_usd`; the same value goes back as `max_cost`.
  Keyless browse and quote at `https://api.martllm.com/mcp/public`, generation behind a Bearer
  key. Prepaid balance, no free tier.
- `scripts/budget_check.py` is standard-library Python 3.10+; `--quote` works from the budget
  file alone and needs no network.
