# Worked example: a green suite with bugs inside

What the rules turned up in one TypeScript web app: about 4,000 tests, all passing, in about two
minutes, with a type check that takes two seconds.

**Measure before you apply general advice.** The app has no linter, so "cache the linter" would have
gained nothing.

**Property tests found two real bugs in minutes.** Seven rules over five small pure functions:

- *A tracking tag makes no difference to a link.* The link normalizer re-encoded the whole query when
  it removed a `utm_` tag. `?q=a%20b&utm_source=z` became `?q=a+b`, while the same link without the tag
  kept `?q=a%20b`, so one link counted as two.
- *Normalizing twice changes nothing more.* The hashtag normalizer turned `"# #"` into `"#"`, a tag
  with no text, because it stripped the leading `#` before it removed the spaces. A second copy of
  the function had the same bug.

Both functions looked simple. Nobody had thought to write those inputs down.

**A fake that learned from production.** The app runs on a hosted SQLite service. Its tests run the
real migrations on local SQLite, so they run the app's own SQL. But the host refuses `LIKE` patterns
over 50 bytes, and only once the statement meets a row. A migration passed every check on an empty
database, then stopped a deploy. The fix taught the fake that limit, and lets tests put old rows in
before a migration runs. Copy both ideas: production's limits, and data that is already there.

**A weak spot.** The browser code had no browser test. One test checked the server side of an Approve
button well, through the endpoint. For the page, it only matched the script's source text. Renaming a
variable breaks that test; a dead button doesn't. The better check opens the page, presses Approve,
and asserts that the item moved. The weak test is something to raise with the owner, with that
replacement, not something to delete.
