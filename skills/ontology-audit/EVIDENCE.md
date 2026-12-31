# ontology-audit - evidence log

Why the rules in `SKILL.md` exist. **No run reads this file top to bottom.** Grep it when a rule looks
wrong, or before changing one.

This repo is public. Projects appear as numbers, never by name, and with no private detail. The
numbers are local to this file.

---

## 2026-12-28 to 2026-12-31: the same prompt, run on four projects

The prompt each time: "Orchestrate an audit of my codebase. Enumerate all the places we have code to
work around an underlying ontological issue."

| Project | Finders + skeptics | Found | How it was fixed |
|---|---|---|---|
| 1 | 6 + 3 | 44 roots, 919 sites, 14 wrong results | One small PR and one session per fix |
| 2 | 6 + 3 | 51 roots, 685 sites, 33 roots reproduced as wrong behaviour | Many roots in one large PR, then a small follow-up |
| 3 | 6, then rechecked by the lead session | About 60 sites, 7 roots, 15 wrong outputs confirmed | Eight fixes in separate PRs |
| 4 | 5 + 1 gap finder + 3 planned | No result found in its session record | None seen |

Project 4's gap finder therefore has no evidence for or against it, and isn't in the pipeline.

### Finding and checking

- **The skeptics mostly narrow.** Project 1: 90 candidates, 59 confirmed, 27 narrowed, 4 refuted.
  Project 2: 83 candidates, 24 narrowed, 1 refuted. Skipping the step would have kept about 30%
  of claims too broad. (Phase 3)
- **The symptom-first finder earned its place.** In project 1 its findings fed several merged roots,
  including the sentinel and "queue" roots. (Phase 2)
- **Reproducing beats rereading.** Project 2 ran its own code against a test database and could state
  which bugs were real. Project 1 only reread the code, and had to say so. (Phase 3)
- **Merging lost data twice.** In project 1 one finding was left out of every root, and sites were
  dropped because some agents gave absolute paths. A scripted check caught the first. (Phases 2 and 3)
- **Wrong "latest" definition.** A search for `create or replace function` missed a later plain
  `create function`. (Phase 2)
- **Refused files.** A privacy hook blocked two scripts in project 3. The audit worked from their
  output and listed the gap. (Guardrails)

### Fixing

- **One big PR was hard to land.** Project 2's carried 23 migrations. `BASE` moved under it and it
  needed conflict fixes. A late review still found three real bugs after three earlier reviews. It
  merged and deployed cleanly, but the migrations had never run against a copy of live data, and nobody
  could review it in one sitting. The owner of project 1 asked for the smallest PRs possible.
  (Phase 6)
- **Small PRs in large batches have their own cost.** Project 1 had seven open together. Two pairs
  clashed after a clean git merge: two PRs added the same constant, and one PR's new guard refused
  another's test data. The owner then set the limit of **5 at a time**. (Config, Phase 7)
- **Conflicts need an order.** Two of project 3's fixes touched the same files, so the order was
  written down and the second session was told what to expect. (Phase 5)
- **"I feel like I already fixed a lot of these."** Two days after project 1's audit, several fixes had
  merged and the owner couldn't tell what was left. Each open item was rechecked against `BASE`.
  (Phase 5)
- **A red `BASE` stops everything.** An unrelated build error on project 1's main branch blocked six
  finished fixes until it was repaired. (Phase 8)
- **Reviews add commits after approval.** In project 1 a review bot pushed two real fixes and a
  migration after the owner had said "merge if green". The migration's date was older than ones already
  merged. The merge was held, the date corrected, and the checks rerun. (Phase 8)
- **Data fixed, generator not.** In project 3 the published figures were corrected, while two collector
  scripts still held the old rule and could have brought the errors back. (Phase 6)
- **Fixes turn up more errors.** Project 3's district fix exposed two unrelated wrong statements, and
  fixing those exposed a third. Each became its own item. (Phase 6)
- **Product questions arrive in clumps.** Project 1's first three root fixes raised several between
  them. Asked together, with a suggested answer each, they took the owner one reply. (Phase 5)
- **The report nearly vanished.** Both project 1 and project 3 kept it only in a temporary folder.
  (Phase 4)

## 2026-12-31: dry run of the skill text

A fresh agent read `SKILL.md` and answered ten scenarios without running anything. It found no route
when the report was missing, no protection against two sessions each filling the limit, and a removal
step that could drop a column the live version still wrote. All three were fixed. The revised text has
not been run on a repo.
