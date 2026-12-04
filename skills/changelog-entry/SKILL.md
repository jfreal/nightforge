---
name: changelog-entry
description: Write the changelog entry for the current pull request, in the shared one-file-per-change format that each site publishes as a JSON Feed at /changelog.json. Reads the diff against the base branch, decides the size (major, medium, minor, or no entry), writes changelog/YYYY-MM-DD-<slug>.md in plain words for the product's users, and mentions it in the PR body. Use when a PR needs a changelog entry, the user asks "what goes in the changelog", or invokes /changelog-entry.
---

# Changelog entry

Writes the one changelog file a pull request owes its users, or decides it owes none.

## The format

One file per change, at the repo root: `changelog/YYYY-MM-DD-<kebab-slug>.md`.

```markdown
---
title: Shared links open on the right page
date: 2026-12-03
size: medium
pr: 142
---

- Links you share now open on the page you were looking at, not the home page.
```

- `title`, `date` (YYYY-MM-DD) and `size` are required. `pr` (the number) is optional.
- Wrap the title in double quotes if it contains a colon, `#`, or starts with a quote or bracket,
  so the front matter still parses as YAML.
- Then 1-3 short bullets, each starting `- `.
- Each site builds a public JSON Feed 1.1 at `/changelog.json` from these files, with the size in
  `_changelog.size`. Other sites read those feeds, so keep the front matter exactly this shape.

## Sizes

| Size | When |
|---|---|
| `major` | A new feature, or a change users will notice everywhere |
| `medium` | A visible improvement or fix to an existing feature |
| `minor` | Small polish or a small fix |

A PR with a major or medium user-visible change must add one entry. Minor is optional.
Internal-only PRs (CI, refactors, tests, developer docs) add none.

## Steps

1. **Check the repo takes entries.** Look for a `changelog/` folder at the root and for the code
   that builds `/changelog.json` from it. If either is missing, say so and stop. Don't create
   the folder or invent a feed pipeline.
2. **Read the change.** Diff against the base branch (`git diff <base>...HEAD`, base from
   `gh pr view --json baseRefName` or `origin/HEAD`), plus `git diff HEAD` for uncommitted work,
   and read the PR title and body if there is one. Work out what a user sees differently.
3. **Decide the size**, or decide on no entry. If nothing user-visible changed, say "no changelog
   entry: internal only" and stop.
4. **Write the file.** First look for an entry this branch already added (a `changelog/` file in
   the diff, or one whose `pr:` matches). If there is one, edit it in place and keep its file name
   and date. Otherwise use today's date, a short slug from the title, and the PR number if one
   exists. If that file name is taken, add `-2` to the slug.
5. **Check the voice** (below). Run the `unslop` skill on the draft if it is available.
6. **Mention it in the PR body**: one line naming the file and its size. With no PR open yet,
   give that line to the user to paste when they open it.

## Voice

Write for the product's users, not its developers.

- Say what changed and why it matters to them, in plain words.
- No internal names: no component, file, table, service or branch names.
- No PR jargon: no "refactor", "PR", "merge", "bump", "fix #123".
- The title is the outcome ("Exports finish in seconds"), not the work ("Optimize export job").
- Keep bullets to one sentence each. Leave out anything a user would not notice.
