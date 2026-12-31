# Property tests

A property test states a rule and lets the tool hunt for an input that breaks it. It suits pure
functions with many possible inputs. It adds to example tests; it doesn't replace them.

## Rules worth stating

| Rule | Example |
|---|---|
| Round trip | `parse(format(x))` equals `x` |
| Idempotence | `normalize(normalize(x))` equals `normalize(x)` |
| X makes no difference | Adding a tracking tag to a link doesn't change its normalized form |
| Two copies agree | The server's and the browser's version give the same answer |
| Always true of the output | Never empty, never over the limit, no duplicates |

Don't restate the implementation as the property: it would share the bug.

## Aim the inputs

Uniformly random strings almost never hit the interesting cases. Build inputs from the pieces the
code treats specially (separators, escapes, spaces, mixed case, empty values, sizes around a limit).

## fast-check

Checked on 5.0.1. Other versions may differ, so check the one installed.

```ts
import * as fc from "fast-check";   // no default export
import { test } from "node:test";

const tag = fc.array(fc.constantFrom("#", " ", "a", "B", "é"), { maxLength: 8 }).map((c) => c.join(""));

test("normalizing a tag twice changes nothing more", async () => {
  await fc.assert(                  // returns a promise: without await, a failure can pass
    fc.property(tag, (t) => normalizeTag(normalizeTag(t)) === normalizeTag(t)),
    { seed: 20261230, numRuns: 500 },
  );
});
```

- **Always `await fc.assert`.** Without it, `node --test` marks a failing property `ok`. Break the
  rule on purpose once, to see it go red.
- There is no `fc.check` in this version. Older snippets may use it.
- **Fix the seed in CI**, so a red check comes from the change and not from luck. Explore with other
  seeds locally or on a schedule.
- When it finds something, keep the shrunk counterexample as a plain example test. Then decide
  whether the code or the rule is wrong.

Go has this built in: `func FuzzX(f *testing.F)`, run with `go test -fuzz=FuzzX -fuzztime=30s`. Plain
`go test` replays the seeds and the saved failures.

## State, not just inputs

For something with states (a queue, a review flow), generate random sequences of commands, run each
against the real code and a very simple model, and compare after every step. In fast-check that is
`fc.commands`. Try this well before a model checker.
