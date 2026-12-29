# Fleet card template

<!-- docKey: coderabbit-sweep-card -->

A **fleet card** is the only input the `coderabbit-sweep` skill needs. Everything else — PR
discovery, the throttle gate, the complete-vs-starved test, priority-then-oldest ranking, the
single trigger, and the ledger — lives in the shared skill.

Put the card in the scheduled task's `SKILL.md`. There is one card for the whole account, not one
per repo, because CodeRabbit's review allowance is **per developer across every repo**. A card per
repo would recreate the exact problem this sweep exists to fix: several triggers racing for one
hourly slot, each unaware of the others.

**Keep the card out of a public repo** — it names private repo slugs and local filesystem paths.
Not credentials, but not worth publishing. The ledger and reports stay private for the same reason.

---

```markdown
---
name: coderabbit-sweep
description: Hourly sweep for open PRs CodeRabbit never finished reviewing; triggers a full review on one — a priority-labelled PR if there is one, the oldest otherwise.
---

**Run the `coderabbit-sweep` skill against the fleet card below.** The pipeline lives at
`<path to>/skills/coderabbit-sweep/SKILL.md` — read it first; it is the whole procedure.

## Fleet card

| Field | Value |
|---|---|
| **Owner** | `<github login or org>` — one card may list several, comma-separated |
| **Exclude repos** | `<repo>`, `<repo>` — <why, one clause each> |
| **Exclude PRs** | `<slug>#<n>` — <why> |
| **Include drafts** | **no** (default) / yes |
| **Trigger phrase** | `@coderabbitai full review` |
| **Priority labels** | `coderabbit-priority` (default) — a PR carrying one is fired at before any unlabelled PR |
| **Cooldown** | **<n> minutes** — a PR fired inside this window is not re-fired |
| **Paused quiet** | **<n> minutes** (120) — a PR on a branch CodeRabbit paused waits until its head has sat unchanged this long |
| **Barren backoff max** | **<n>** (3) — how many times a PR's cooldown may double after consecutive reviews that found nothing |
| **Retention** | **<n>** (40) — `fired` entries kept. Must be at least `cooldown x 2^backoff max` in **hours**, since at most one fire lands per hour |
| **Ledger** | `<abs path>/ledger.json` |
| **Board template** | `<abs path>/board-template.html` |
| **Report** | `<abs path>/reports/<YYYY-MM-DD>.md` |
| **Evidence** | `<path to>/skills/coderabbit-sweep/EVIDENCE.md` |

### Per-repo notes

Add a row the run you learn one.

| Repo | Note |
|---|---|
| `<repo>` | <what is different about it> |
```

## Filling in the fields

**Owner** — one `gh search prs --owner <owner>` covers every repo it owns, so this is the whole
roster. For several owners, list them all in the one Owner row: `--owner` is repeatable, so they
become `--owner <a> --owner <b>` in a **single** search, not one card each and not one search per
owner. The one-trigger-per-run cap spans every owner on the card, because the allowance is per
developer, not per owner — and a second card would be a second runner fighting the first for the
same slot, which is the problem this sweep was built to end.

**Exclude repos** — repos where CodeRabbit is not installed. They cost an API round trip per run
and can never produce a candidate. A repo with no CodeRabbit comment on any PR is the tell.

**Include drafts** — leave this `no` unless the CodeRabbit config actually reviews drafts. A draft
gets a *Review skipped* comment instead of a review, so triggering one can spend the hourly slot and
buy nothing. It matters most when other automation opens draft PRs in bulk: they are numerous and
they are old, so oldest-first ranking would hand them every slot.

**Priority labels** — the hand-operated override. Label a PR and the next run picks it ahead of
everything the sweep worked out for itself, whatever its tier or age; that is the whole point, since
the sweep cannot know which PR is blocking a release. Create the label in each repo that needs it —
GitHub labels are per-repo — and keep it to one or two names, because a label applied to half the
fleet ranks nothing at all.

It is also the only way to get a second review. A PR gets one, whatever is pushed later; adding the
label after that review asks for one more, once something new has been pushed. Leaving it on does
not keep asking.

It reorders the queue; it does not unlock a guard. A labelled PR still waits out its cooldown, a
churning paused branch, and the give-up flag, because those are what stop one PR eating the whole
allowance. The run names the guard holding a labelled PR in its report, so a label that appears to
do nothing always has a stated reason. Set the field to an empty list to turn the feature off.

**Cooldown** — long enough to cover a queued review landing, short enough that a swallowed trigger
gets retried the same day. Somewhere near the review interval is the safe default; shorter than the
run interval defeats the purpose.

**Paused quiet** and **barren backoff max** — the two guards against one busy PR eating the fleet's
budget. Raise *paused quiet* on a fleet where agents push in long bursts; it only delays a PR whose
branch CodeRabbit has already flagged as churning, and never a quiet one. Raise *barren backoff max*
where PRs get relabelled often, lower it where an extra review costs little.
`0` disables the backoff. Neither can retire a PR — only the give-up flag does that.

Whatever these become, **retention must outlast the longest window they can produce**
(`cooldown x 2^max`), because cooldowns are read from the ledger's `fired` list and a trimmed entry
is a cooldown that silently stops applying.

State that floor in **entries**, which is what retention actually counts. At most one fire lands per
hour, so the minimum is the widest window in hours, plus a few for the reconcile tail: 90 minutes
doubled 3 times is 12 hours, so 16 entries — the default 40 covers it comfortably. Raise the cap to
6 and the window becomes 96 hours, needing 100 entries; leave retention at 40 there and the PR fires
after about 40 hours with nothing saying why. The script checks this at startup and raises retention
rather than refusing to run, but the card should carry the right number so the check stays quiet.

**Ledger** — the only memory between runs: `throttledUntil`, the published `boardUrl`, the
`fired` list, the three records that must outlive `fired` — `barren` (each PR's run of reviews that
found nothing), `refusals`, and the `gaveUp` list — and a `{sha, at}` head record per open PR, which
is how the paused-quiet guard ages a head that a rebase or force-push just moved. `fired` is the part
that grows, and its size is governed by **retention** above, not by a separate judgement call — the
floor there is the binding constraint, and the sweep drops entries past the cap when it writes the
ledger back. It once grew to 90KB and cost about 6k tokens of read on *every* hourly run, which is
why the cap exists at all. It follows that `fired` is not a lifetime record — never compute totals
or streaks off it; anything that has to survive the trim lives beside it as its own keyed object.

**Board template** — the HTML the run fills in to publish the board Artifact. It lives on disk
precisely so the sweep never has to fetch the published board to recover its own design: fetching
returns the artifact runtime preamble, roughly 12k tokens of framework JavaScript, for CSS that was
already sitting in this file.

**Evidence** — the path to `EVIDENCE.md`, the dated case-law log beside the pipeline. Dated
observations and worked examples are appended there; the pipeline file keeps only the rules. Grep it
for the case you need — never read it whole.

**Trigger phrase** — `@coderabbitai full review` re-reviews the entire PR from scratch;
`@coderabbitai review` is an incremental pass over what changed since the last review. Full is right
for a PR that was never reviewed at all, which is the common case here.

## Where a learned gotcha goes

- About a **repo or the fleet** (a repo without the app, a PR to leave alone, a phrase that behaves
  differently on one repo): the card.
- About **CodeRabbit or the pipeline** (a new marker in the summary comment, a change to the
  rate-limit block, a better completeness test): `skills/coderabbit-sweep/SKILL.md`, so every fleet
  running the sweep inherits it.

Never only in a run report. Nothing reads last hour's report.
