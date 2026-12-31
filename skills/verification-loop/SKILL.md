---
name: verification-loop
description: Choose how to prove a code change works, and write tests that catch real bugs. Use before writing, adding, reviewing, fixing, speeding up or pruning tests in any repo, and when deciding how to verify a change, even if nobody says "test strategy". Triggers include "add tests for this", "are these tests any good", "how do I verify this", "prove it works", "is this covered", "should I mock this", "the suite is slow", "which tests can we drop", flaky or brittle tests, Playwright or end-to-end checks, and property-based tests, fuzzing or model checking.
---
# Verification loop

A check is worth having if it fails when the behavior breaks and stays quiet when it doesn't. Green
tests prove only what they assert, so choose the check on purpose.

The repo's own rules win: read its `CLAUDE.md`, `AGENTS.md`, README and CI workflow first.

## 1. Pick the check

Say in one sentence what would be wrong for a user, a caller or the data if this change were broken.
Then use the cheapest check that would notice.

| The change | Check it with |
|---|---|
| Logic with a few known cases | Example tests through the public function or endpoint |
| Parser, normalizer, serializer, or logic that exists twice | Those, plus a property test: [references/property-tests.md](references/property-tests.md) |
| Database, queue or API code | The real thing locally, or a faithful fake (section 3) |
| A flow users depend on (sign in, pay, approve) | A browser test, such as Playwright, of that flow |
| Layout, copy or styling | Run it and look; attach a screenshot |
| Shared state changed by concurrent actors | Random command sequences against a simple model |

Match the rigor to what a failure costs. Payments, sign-in, migrations and deleting data deserve
more than one kind of check. An internal page may need one test and a look.

Model checking (TLA+) is for a critical concurrent state machine, after random command sequences
have proved too weak. A model can drift from the code, so a verified model isn't verified code. Skip
proof languages for everyday work: their tooling is too young.

## 2. Test behavior, not implementation

Assert what a caller or user can observe: return values, responses, stored rows, what the page does.
Avoid:

- matching source text, exact markup or CSS
- large snapshots that get re-accepted whenever they change
- asserting which internal function was called, when the result can be checked instead

Ask: would a correct refactor break this test? Would a real bug slip past it? Either yes means
rewrite it. The exception is text that is itself the contract, such as a public API's error code.

**Don't copy a pattern because it's nearby.** Agents imitate the tests they find, so one weak
pattern becomes twenty. Copy the best test in the repo, not the closest.

## 3. Keep fakes faithful

A lenient mock hides the very bugs it stands in front of. In order of preference: the real
dependency, a fake with real behavior (a real SQL engine running the real migrations), then a small
stub at the network edge.

A fake must also **refuse** what production refuses: limits, constraints, timeouts, bad input. When
production rejects something the tests accepted, teach the fake that rule in the same fix.

If a test needs many stubs to reach the code, test one level up.

## 4. See it fail

A test that has never failed hasn't shown it can. Before you trust a new one:

1. Undo the fix, or break the code on purpose, in the working tree only.
2. Run the test, and check that it fails for the reason you expect.
3. Restore the code, run it again, and check that the diff holds only what you meant to change.

Do this for async assertions above all: a missing `await` can report a failure as a pass.

## 5. Use the changed thing

"N tests passed" doesn't show that the feature works. When the change has a surface, drive it: load
the page and click through, call the endpoint, run the command. Try one unhappy path too. Attach the
evidence, with screenshots for anything visual, and look at them yourself first.

If you couldn't run it, say so, and name what is unproven.

## 6. Keep the loop fast

A slow loop gets skipped. Time it before you change anything, fix the slowest part, then time it
again and report both numbers. The usual wins are running test files in parallel, caching the linter
and type checker, and sharing expensive setup. While working, run the tests nearest the change; run
the full suite before you hand over.

Speed must not come from checking less.

## 7. Prune by proposal

Never delete, skip or loosen a test on your own to get green or go faster. Propose it to the user:
the test, what it claims to protect, why it doesn't, and what covers that behavior instead. Prefer
replacing a weak test to removing it. Some repos forbid removal outright.

## Report

Give what you checked and how, the evidence, whether you saw each new test fail, and what remains
unproven.

[references/example.md](references/example.md) shows what these rules turned up in a real suite.
