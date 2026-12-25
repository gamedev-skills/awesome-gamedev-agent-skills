# Quote contract

Read this only when a provider's quote fields are not `cost_usd` and `max_cost_usd`.

## The two values

A useful quote returns two prices for one call:

| Field | Meaning | Use |
|---|---|---|
| estimate | what the call usually costs | planning, and comparing models |
| hard maximum | the most the call can cost | passed back as the ceiling |

MartLLM names these `cost_usd` and `max_cost_usd`, and returns the second one to the API as
`max_cost`. The difference matters: the estimate tells you whether the model is affordable,
the maximum is what the server enforces.

When a provider returns only an estimate, treat it as the maximum too and add slack, because
without a server-side ceiling nothing but your own arithmetic stops a bigger charge.

## Mapping another provider

Set both budget-file fields from the provider's own names so `budget_check.py` keeps working:

- `quote_usd`: the estimate field.
- `max_cost_usd`: the maximum field, or the estimate times 1.25 when there is none.

Write the mapping down in the budget file's `log` entry rather than in a script, so the
reconciliation stays readable later.

## What a quote does not promise

- It is per call. It says nothing about how many calls a batch makes.
- It does not survive a model change. Quote again after every model switch.
- It may exclude storage, download or upscale steps. Check the pricing page for those before
  assuming the quote is the whole cost.
