<p align="center">
  <img src="docs/logo.png" alt="NightForge logo" width="160">
</p>

# nightforge

Agentic "dark factory" tools and skills that I use across my repos.

## Install

Every skill under `skills/` ships as one Claude Code plugin named `nightforge`. Once it is
installed, the skills show up namespaced: `error-sweep` becomes `/nightforge:error-sweep`.

### How marketplaces work

Claude Code installs plugins only from a marketplace. You can't point it at a folder and say
"install this". A marketplace is a git repo (or a local path or URL) holding a
`.claude-plugin/marketplace.json` that lists plugins and where each one's files are.

This repo is its own marketplace, and it holds two files:

- `.claude-plugin/marketplace.json` is the catalog. It lists one plugin, `nightforge`, whose
  source is `./`, meaning this repo.
- `.claude-plugin/plugin.json` is the plugin's manifest: name, description, author.

So the plugin's full name is `nightforge@nightforge`, the plugin `nightforge` from the marketplace
`nightforge`. Installing takes two steps: register the marketplace, then install a plugin from it.

An installed plugin is a copy pinned to a commit, not a live link to the repo. A push to this
repo reaches you only after you update (see below).

### On your own machine

Run these once per machine. `--scope user` puts the plugin in `~/.claude`, so it loads in every
repo you open:

```bat
claude plugin marketplace add jfreal/nightforge
claude plugin install nightforge@nightforge --scope user
```

After a skill change is pushed, pull it in and restart Claude Code:

```bat
claude plugin marketplace update nightforge
claude plugin update nightforge@nightforge
```

To skip those steps, turn on auto-update. It is off by default for every marketplace except
Anthropic's, and it is set per marketplace and per machine. Run `/plugin`, open the
**Marketplaces** tab, select `nightforge`, and pick **Enable auto-update**. Repeat for any other
marketplace you want kept current. `claude plugin marketplace list` shows the ones you have. See
[Keep plugins updated](https://code.claude.com/docs/en/plugins/install).

### On claude.ai

Plugins in claude.ai and the Claude desktop app live under **Customize > Plugins**. Add this repo
with **Add > Add marketplace**, then install `nightforge` from it.

The plugin page's **Update** button stays greyed out until the marketplace has pulled your latest
push. To pull it, select **Check for updates** on the marketplace. To skip that, turn on **Sync
automatically**, which is offered for marketplaces you added yourself from github.com. Once the
marketplace syncs, the plugin updates on your account with nothing to accept. See
[Manage installed plugins](https://claude.com/docs/plugins/overview).

The plugin has no `version` in `plugin.json` or the marketplace entry, so each commit counts as a
new version. Adding a `version` would hold everyone on the old copy until that string changes.

### In another repo, for teammates

A repo can mark the plugin as the one to use, so everyone who works in it gets the same skills.
Commit this `.claude/settings.json` at the repo's root. If the repo already has one, merge in these
two keys:

```json
{
  "extraKnownMarketplaces": {
    "nightforge": {
      "source": { "source": "github", "repo": "jfreal/nightforge" }
    }
  },
  "enabledPlugins": {
    "nightforge@nightforge": true
  }
}
```

- `extraKnownMarketplaces` registers the marketplace for the repo. It takes effect after you
  trust the repo's folder.
- `enabledPlugins` turns the plugin on for the repo but **doesn't download it**. Each teammate
  installs it once on their own machine:

  ```bat
  claude plugin marketplace add jfreal/nightforge
  claude plugin install nightforge@nightforge --scope project
  ```

  Until they do, `/plugin` shows the error `Plugin "nightforge" is enabled in project settings but
  isn't installed here`.

This repo commits the same `.claude/settings.json`. No credentials are needed, because the repo is
public.

### Cloud sessions don't load plugins

Claude Code on the web (claude.ai/code) doesn't load plugins at all. That covers plugins installed
on your own machine and plugins a repo's `.claude/settings.json` turns on. A cloud session also
ignores `extraKnownMarketplaces`, because adding a marketplace needs the folder trust prompt, and a
cloud session never shows one. See
[Claude Code on the web](https://code.claude.com/docs/en/claude-code-on-the-web) and
[plugin loading](https://code.claude.com/docs/en/plugins/loading).

A cloud session reads only project skills committed under the repo's `.claude/skills/`. To use a
nightforge skill there, commit a copy of its folder into that repo, for example
`.claude/skills/codebase-cleanup/`. It then shows up as `/codebase-cleanup`, without the
`nightforge:` prefix. `unslop` is shipped that way already. Copies don't update themselves, so
copy the folder again after a change here.

### What this plugin connects to

The plugin has no server and sends no telemetry. Nothing contacts an outside service when it is
installed or loaded. Network traffic happens only when you run a skill or script, it goes through
CLIs you have already installed and signed in to, and it uses their credentials:

| Service | Used by | How | What it does |
|:---|:---|:---|:---|
| GitHub | every sweep, `tools/coderabbit-sweep` | `gh` CLI | Reads repos, PRs, issues, Actions runs and caches. Writes branches, PRs, issues, comments and labels in the repos you point it at. `ci-cost-sweep` can delete Actions caches. |
| CodeRabbit | `coderabbit-sweep`, `tools/coderabbit-sweep` | GitHub PR comments | Reads CodeRabbit's comments and posts review requests. There's no direct CodeRabbit API call. |
| Netlify | `error-sweep` (Netlify adapter) | `netlify` CLI | Reads function logs and site/deploy data. |
| Azure Application Insights | `error-sweep` (App Insights adapter) | `az` CLI | Reads exceptions and request telemetry. |
| Supabase | `error-sweep` (Supabase adapter) | read-only queries | Reads errors. The adapter forbids `supabase db push` and all DDL. |
| Your own sites | `error-sweep` (App Insights adapter) | `curl` | Sends `GET` requests to your own host to check that a fix took. |
| NuGet | `error-sweep` (App Insights adapter) | `curl` | Reads public package version lists from `api.nuget.org`. |
| OpenSEO | `index-sweep`, `internal-links` | OpenSEO MCP | Reads Google Search Console index status and search performance for your own sites' pages. Free. |
| Package registries (npm and others) | `check-for-stupid` | the repo's package manager | Reads package versions and downloads tools to try in a scratch folder. |
| Your own sites | `internal-links` | Python, `GET` | Reads the pages in your sitemap, only when the config names a sitemap instead of a build folder. |
| Omega Indexer | `index-sweep` | Omega Indexer MCP | Reads campaign history and credits. Creates indexing campaigns, at 1 credit per link. |
| Google Fonts | `tools/coderabbit-sweep` board | the browser | The generated `board.html` loads IBM Plex from `fonts.googleapis.com` when you open it. |

An adapter only runs when a project card names it. A repo with no Netlify card never calls
`netlify`. `tools/` holds Python 3.9+ with no third-party packages, so there are no
dependencies or install scripts to fetch.

### Pointing at skill files

A scheduled task that reads a skill by file path should point at a clone
(`<clone>\skills\error-sweep\SKILL.md`). The plugin copy lives under a folder named after a
commit hash, and that name changes on every update.

Install the ELI10 output style by hand, as its section below shows.

## `ELI10` output style

A Claude Code output style for end-of-day brains: plain English, jargon defined once, every report
structured as *what I did / did it work (with proof) / what I need from you* — and that last part is
skipped when nothing is left for you to do. Git commands never appear in the report; you get the
branch, the short hash, and the file count in words instead. Technical detail stays: paths, error
text, test counts, and versions are kept exact. Decisions come as two options max with a
recommendation.

```text
output-styles/ELI10.md
```

### Install

Copy the file into your global output-styles folder and select it:

```bat
mkdir "%USERPROFILE%\.claude\output-styles" 2>nul
copy output-styles\ELI10.md "%USERPROFILE%\.claude\output-styles\ELI10.md"
```

`copy` does not create parent directories, so the `mkdir` matters on a fresh install. It is
harmless when the folder already exists.

Then set `"outputStyle": "ELI10"` in `%USERPROFILE%\.claude\settings.json` to make it your
default everywhere. The standalone `/output-style` command is gone — as of 2.1.237 it just
redirects into `/config`.

`/config` works too, but mind the scope: it saves the choice to the **project-local**
`.claude/settings.local.json`, so it applies to that one repo and does not follow you to the
next. A global default means editing the global file.

For one session, persisting nothing:

```bat
claude --settings "{\"outputStyle\":\"ELI10\"}"
```

However you set it, the style is part of the system prompt, so it takes effect on a new
session or after `/clear`, never mid-conversation.

No clone handy? Paste this into any Claude Code session and it installs itself. An output
style becomes part of your system prompt in every later session, so read the file it fetches
before you let it be saved — that is what the "show me the file first" line is for:

> Set my Output Style to the one at
> https://raw.githubusercontent.com/jfreal/nightforge/main/output-styles/ELI10.md
> Show me the file first, and only if I say go: save it in my global
> output-styles folder as ELI10.md, set outputStyle to ELI10 in my global
> settings file without breaking the existing JSON, list the files you changed,
> and tell me to restart Claude Code.

## `error-sweep`

One pipeline for unattended production error sweeps, whatever the stack. It collects errors,
normalizes them to stable signatures, dedupes against a ledger *and* the issue tracker, triages each
survivor against the actual source, files an issue, and spawns a worktree-isolated fix agent that
opens a PR. It runs overnight and reports one line when there is nothing new.

```text
skills/error-sweep/
  SKILL.md                      the pipeline — steps 0-8, stack-agnostic
  adapters/netlify.md           functions, edge functions, failed deploys
  adapters/supabase.md          postgres/api/auth/edge logs, security advisors
  adapters/app-insights.md      exceptions, failed requests, traces, dependencies
  adapters/github-auto-issues.md  issues the app files about itself
skills/docs-sweep/
  SKILL.md                      the weekly docs sweep — discover, audit, fix, open PR
skills/coderabbit-sweep/
  SKILL.md                      the hourly CodeRabbit re-review sweep — find, gate, fire one
  EVIDENCE.md                   dated case law behind each rule — grepped, never read whole
skills/ga-traffic-report/
  SKILL.md                      the GA4 traffic report — gather, triage, keep audits on a cadence, publish
  build.py                      turns report.json into report.html and tracks open actions across runs
  template.html                 the report page the build fills in
skills/ci-cost-sweep/
  SKILL.md                      the CI-minutes pipeline — measure, profile, apply levers, prove
  adapters/github-actions.md    billing model, jobs-API measurement, cache inspection
  adapters/test-runners.md      per-test timings and parallelism, per runner
skills/index-sweep/
  SKILL.md                      the weekly indexing sweep: inspect, live-check, send to Omega Indexer
skills/internal-links/
  SKILL.md                      the internal-link pass: measure, judge, a small capped PR, before-and-after
  scripts/link_graph.py         reads the rendered pages: wrong, dead and missing links, and phrases to link
  scripts/test_link_graph.py    its tests
skills/check-for-stupid/
  SKILL.md                      the "what's the most stupid thing here" audit — measured, ranked, read-only unless asked to fix
skills/codebase-cleanup/
  SKILL.md                      the whole-repo audit — research, size, one PR per finding
skills/codebase-gardening/
  SKILL.md                      repeated mistakes from git history, each turned into a proven rule, one PR per weed
skills/ontology-audit/
  SKILL.md                      code that works around a wrong domain model — audit, then small PRs, 5 at a time
  EVIDENCE.md                   dated case law behind each rule — grepped, never read whole
skills/moat-sweep/
  SKILL.md                      the source-code test and 7 Powers on one product, ranked moat ideas, one PR per idea
skills/pr-sweep/
  SKILL.md                      the open-PR walk — still-needed check, review, fix, owner decides, merge when green
  EVIDENCE.md                   dated case law behind each rule — grepped, never read whole
skills/sync-docs/
  SKILL.md                      the docs-drift audit — one engine, a config per repo
skills/onboarding-sweep/
  SKILL.md                      the hourly onboarding sweep: dogfood board to fix PRs
skills/unslop/
  SKILL.md                      strips AI tells from prose and adds voice
skills/simple-issue-description/
  SKILL.md                      turns a rough report or PR into a plain-language issue
  agents/openai.yaml            display metadata for Codex-style agent hosts
skills/changelog-entry/
  SKILL.md                      writes the PR's changelog file, sized major/medium/minor, in users' words
skills/perceived-performance/
  SKILL.md                      makes a UI feel fast — time budgets, optimistic UI, skeletons, prefetch
skills/unslop-ui/
  SKILL.md                      cleans up an existing dashboard: audit, fix shared components, screenshot proof
skills/video-logo-intro/
  SKILL.md                      prepends an animated logo opening to a video with ffmpeg
  scripts/logo-intro.sh         the renderer: glow, wordmark, xfade, preview contact sheet
skills/short-form-video-edit/
  SKILL.md                      cuts one raw phone take into a vertical short from a TSV cut list
  scripts/transcribe.py         Whisper word timings, transcript with pauses and retake cues
  scripts/faces.py              OpenCV face track, so cuts frame the speaker and graphics find empty space
  scripts/render.py             the renderer: crop and zoom per cut, word captions, graphics, sync check
skills/postiz-post/
  SKILL.md                      posts one video to every channel in a Postiz group, copy tailored per channel
skills/content-week/
  SKILL.md                      a week of shorts per product: niche research, hooks, ffmpeg variants, Postiz drafts
.claude-plugin/
  plugin.json                   the repo as one plugin: every skill under skills/
  marketplace.json              the repo as its own marketplace, listing that plugin
.claude/settings.json           registers the marketplace and enables the plugin for local sessions in this repo
docs/project-card-template.md   the per-project input, and how to fill it in
docs/docs-sweep-card-template.md  the docs-sweep roster card, and how to fill it in
docs/coderabbit-sweep-card-template.md  the coderabbit-sweep fleet card, and how to fill it in
docs/ga-traffic-report-card-template.md  the ga-traffic-report card, and how to fill it in
docs/index-sweep-card-template.md  the index-sweep fleet card, and how to fill it in
docs/sync-docs.md               how sync-docs works, and how this repo configures it
docs/logo.png                   the NightForge logo shown at the top of this README
docs/index.html                 the marketing page, served by GitHub Pages from docs/
docs/.nojekyll                  empty marker: GitHub Pages serves docs/ as-is, without Jekyll
docs/sitemap.xml                lists the Pages site's pages; update it when adding a page
docs/a0b4cc5a5653b1278fbe1db5a316aaeb.txt  the IndexNow key, verified by the daily job in jfreal/johnf.build
.claude/sync-docs/              this repo's own sync-docs config and registry
```

**The split:** the pipeline is identical everywhere, collection is per-stack, and only identifiers
and conventions are per-project. Adding a project is one card. Adding a stack is one adapter. A
pipeline fix is one edit every project inherits.

### Install

Comes with the plugin (see [Install](#install)).

Then, per app: make a Notion board with the three databases the sweep remembers things in (runs,
signatures, knowledge — layouts in
[docs/project-card-template.md](docs/project-card-template.md)), write a project card that points
at them, and point a scheduled task at the card.

### What is deliberately not here

Project cards, dedup ledgers, run reports, and what the sweeps learn about each app. Cards carry
infrastructure identifiers; ledgers, reports, and lessons carry raw production log text, which
routinely includes capability URLs, tokens, and user data. The sweep keeps them in a private Notion
board per app and the card in the local scheduled task. A run never writes to this repo, so a night
of sweeping is never a pull request here.

### War stories

Every rule in here was paid for. The adapters carry the sharp edges inline, where you will hit them;
these are the ones worth reading before you write your own:

- **A sweep with no dedup ledger re-triages the same errors forever.** Three sweeps written by hand
  drifted into three different pipelines in about two months — one filed issues and opened PRs, one
  only filed issues, and one was a single sentence with no ledger at all, so it rediscovered its
  whole backlog nightly and its reports grew to 24 KB of the same findings. That drift is the reason
  this repo exists.
- **Dedupe against closed issues, not just open ones.** On this pipeline's first live run a
  duplicate-key error was new to the empty ledger and would have been filed — except the tracker
  search found an issue already closed by a PR merged fourteen minutes after the error's last
  occurrence. Signature dedup could not have caught it. That one check stopped a junk issue and a
  fix agent aimed at an already-merged fix.
- **A green collector is not evidence of health if it cannot see the failure class.** An
  exceptions-only sweep is structurally blind to a 404. One app served 404s to a live subscriber for
  21 hours while every scheduled run reported success.
- **A silently narrowed window looks exactly like a healthy app.** `az monitor app-insights query`
  defaults `--offset` to one hour and applies it *before* the KQL, so a `| where timestamp > ago(7d)`
  filter narrows nothing and widens nothing. One project ran green every day for a week while missing
  six of its eight live problemIds.
- **Fix agents cost money downstream.** Every PR branch pushed to a host that builds a preview per
  branch triggers a build. The per-project fix cap is a budget decision, not a safety rail — set it
  against that project's actual bill.
- **Knowledge left in a run report is knowledge you will pay for twice.** Nothing reads last night's
  report. Gotchas go in the app's Notion knowledge store, in the same run you learn them.
- **Knowledge written back into the skill is a pull request a night.** For a month the sweeps edited
  the adapters and their own cards whenever they learned something. The cards passed 100 KB, and the
  adapters filled with one app's function names and dates, each change a PR with review and CI. Now a
  run writes lessons to a database, and the skill changes only by hand.
- **A chip is a bug you found and decided not to fix.** For three weeks the sweeps opened one a
  night — the follow-up a fix agent left out of scope, the runtime scan nobody spawned — and the
  owner woke up to a queue of suggestions instead of PRs. Now every code change with a clear cause
  goes to a fix agent, every additive tracker comment is posted in the run, an issue closes only
  when a merged, deployed PR and quiet telemetry both prove it, and the report's *Needs you* list
  holds only decisions — the closures, failed tests, skips, and not-yet-actionable findings stay in
  the sections above it. The pipeline has no chip output at all.

Mechanical traps the adapters document, each of which fails *quietly*:

- `requests.success` is a **string** in App Insights; `dependencies.success` is a real bool. The
  wrong predicate errors out naming nothing.
- A multi-line `--analytics-query` runs only line 1 on Windows `az` and returns a plausible wrong
  table — the worst kind of failure.
- Piping `netlify logs` through a shell filter truncates the stream *and* returns a spurious
  non-zero exit, which reads as a dead collector when it worked.
- `min(timestamp)` aliased to `first` or `last` is rejected as a reserved word, with an opaque error
  that names nothing.

## `docs-sweep`

The weekly counterpart to `sync-docs` (below): where sync-docs keeps *one* repo's docs honest when
you remember to run it, `docs-sweep` runs it for you, across every repo that has it. It discovers
each local repo carrying a `.claude/sync-docs/config.json` (or, until it migrates, an old repo-local
`.claude/skills/sync-docs/` port), runs that repo's audit in a fresh worktree off the default branch,
and where the docs drifted, runs the fix scope and opens a **draft PR**. Clean repos get one line in the report; nothing is pushed to a
default branch and nothing is merged.

The split mirrors error-sweep, one level up: the pipeline is identical everywhere, and the per-repo
knowledge is not in a card — it is the target repo's own sync-docs config, versioned beside the docs
it guards. A repo joins the sweep by carrying the config; there is no registration step. The one
roster card (see `docs/`) only says where to scan, what to exclude, the PR cap, and per-repo
overrides like a docs build command.

### Install

Comes with the plugin (see [Install](#install)).

Then write the roster card into a weekly scheduled task (see
[docs/docs-sweep-card-template.md](docs/docs-sweep-card-template.md)).

## `coderabbit-sweep`

CodeRabbit's review allowance is **per developer, across every repo you own** — at sustained
activity it drops to one review per hour. PRs that open while it is spent get a *Review limit
reached* comment instead of a review, and nothing ever retries them. This sweep is the retry: once
an hour it lists every open PR the account owns, works out which ones never got a review, and
spends the one available review on **one** of them: a PR you labelled with one of the card's
priority labels if there is one, the single oldest starved PR otherwise. `coderabbit-priority` is the default label; a card can name others, or none. The label
is the one lever a human has over the queue — it reorders it, and never switches off a guard. A PR
gets **one** review, whatever is pushed later; adding the label after it asks for one more, once something new has been pushed.

One routine, one trigger per run, is the point. A trigger per repo is several jobs racing for one
account-wide slot, none of them aware of the others — which is how you get a queue where the newest
PR always wins and the oldest never gets reviewed at all. The sweep also refuses to fire inside a
known throttle window, because a trigger sent while the allowance is spent is consumed and buys
nothing.

Completeness is judged on evidence, not on the bot's own wording: a PR counts as reviewed only when
CodeRabbit has posted a review object with a non-empty body, or — when the pass found nothing and so
posted no review object at all — a `recent_review` block naming a commit of the PR. Those two are
the whole contract. A walkthrough is not one: it is a summary, and CodeRabbit posts one on PRs whose review was throttled. Neither is the
*"Full review finished."* reply, which is vendor-worded prose. The rate-limit banner is not a live
signal either — it stays in the comment body after a later attempt succeeds — and empty-bodied
"reviews" are just the bot replying in a thread.

### Install

Comes with the plugin (see [Install](#install)).

Then write the fleet card into an hourly scheduled task (see
[docs/coderabbit-sweep-card-template.md](docs/coderabbit-sweep-card-template.md)).

## `ci-cost-sweep`

Finds where a repo's CI minutes actually go, then cuts them without cutting coverage. Unlike the
other three this is **user-invokable, not scheduled** — you run it when a bill or a build annoys
you. `/ci-cost-sweep` measures and reports; `/ci-cost-sweep fix` implements the levers on a branch
and opens a PR.

The whole skill exists to enforce one rule: **measure, never assume.** Every plausible CI
optimisation in it has been wrong in some real repo. The worked example that produced it: a
dependency cache that "obviously" saved time was measured at **71 seconds per run slower** than no
cache at all, because the runner reached the package registry about as fast as it reached the
Actions cache — while the browser-binary cache in the same workflow was a clear win. "Caching is
good" is not a finding; per-cache numbers are.

Two measurement traps it encodes, both of which produce confidently wrong answers:

- **The billed-minutes endpoint lies.** `/actions/runs/<id>/timing` returns `total_ms: 0` on repos
  that are definitely being billed. Sum the jobs API and round each job up instead — because
  GitHub bills every job rounded **up** to a whole minute, which makes job *count* a cost driver
  independent of job *duration*.
- **You often cannot A/B from history.** To compare "cache hit" against "cold restore doing real
  work" you need runs of the second kind, and a high hit rate means there may be none — the only
  misses were jobs that short-circuited and did no work anyway. The answer is to *create* the arm
  with a temporary dispatch switch, run it twice against a warm control on the same commit, then
  delete the switch.

On the test side it profiles per-test timings and classifies the time before touching anything,
because the classification picks the lever: **blocked** time (app boots, retry backoff, sleeps)
parallelises past the core count, since a blocked worker holds no core, while CPU-bound time does
not. That distinction is the difference between a 27% and a 33% cut on the same suite. It also
knows where the floor is — when a runner keeps tests within a class sequential, no worker count
takes the suite below its slowest single class.

It will not shorten a retry-policy test's backoff or drop a matrix leg to make a number look
better. Those are coverage cuts wearing a performance costume, and they are on the hard-constraint
list.

### Install

Comes with the plugin (see [Install](#install)).

No card — the repo you point it at is the input.

## `check-for-stupid`

Answers "what's the most stupid thing we're doing in this repo?", then ranks everything else worth
changing: the wrong library, hand-written code a tool already does better, a slow compiler, work
repeated on every request, errors nobody hears about, code to delete. Subagents each take an area
and measure, trying the alternative in a scratch folder. The skill re-checks the biggest claims
itself and marks them ✓. The list also says which tempting upgrades aren't worth doing.

It changes nothing unless you ask. `/nightforge:check-for-stupid fix 3 7` opens one draft PR for
each finding you name, in small waves, after working out what the CI will cost. It never merges.

For a line-by-line bug audit use `codebase-cleanup`. For mistakes that keep coming back use
`codebase-gardening`.

### Install

Comes with the plugin (see [Install](#install)).

## `codebase-cleanup`

A full code-quality audit of one repo, then many small fixes. It reads the whole codebase first
(security, correctness, error handling, dead code, types, tests, perf, accessibility, docs drift),
writes every finding down with `path:line` evidence, and sizes each one S, M or L. Every shippable S or
M finding gets its own branch off the default branch and its own PR, with a regression test for
logic fixes and the exact test output in the body. L findings, and S or M findings that can't ship
directly, get an issue for a human, and no code. User-invokable: `/codebase-cleanup`, with config overrides as arguments.

It never merges, never touches production, and re-checks each finding against the current code
before fixing it — a finding that turns out wrong is recorded as rejected, not shipped.

### Install

Comes with the plugin (see [Install](#install)). Defaults (labels, title prefix, branch prefix)
sit in the config table at the top of the skill.

## `codebase-gardening`

Finds up to three "weeds" in a repo: classes of mistakes its history shows people or agents
making again and again. It mines fix and revert commits, fix-ups inside PRs, repeated review
comments and red-main runs, and counts a class only once it has happened at least twice. Each weed
gets fixed at the highest rung that works: one source of truth, then types, then a lint or CI
check whose error names what to use instead, then a test, with docs as the last resort. Every new
check is proven to fail on a real past commit that had the bug and pass on the fix, and that proof
goes in the PR body. One small draft PR per weed. It never merges, and opens fewer PRs
rather than inventing a weed. User-invokable: `/nightforge:codebase-gardening`.

### Install

Comes with the plugin (see [Install](#install)).

## `ontology-audit`

Finds the places where code works around a wrong model of its own domain: one field that means two
things, a real thing with no record, a magic value such as "round 0", or the same fact stored twice.
Finders split the repo by domain concept, one more starts from symptoms, and separate agents try to
refute what they find. The report leads with what users see wrong today, then ranks the root causes
and lists every site as `path:line`. `audit` (the default) only reports. `fix` repairs the findings
through draft PRs, each the smallest safe step, with **at most 5 open at a time**, and tests each wave
merged together. It never merges without the owner's word. User-invokable:
`/nightforge:ontology-audit`.

### Install

Comes with the plugin (see [Install](#install)).

## `verification-loop`

Decides how to prove a change works before anyone writes a test for it. It picks the cheapest check
that would notice the change breaking: example tests, property tests, a faithful fake, a browser
test, or running the app and looking. Tests assert what a user or caller can see, not source text or
markup, and each new one has to be seen failing before it counts. It proposes test removals with a
reason and never makes them. Claude loads it when it is about to write, review or prune tests. For
cutting CI minutes, use [`ci-cost-sweep`](#ci-cost-sweep). User-invokable:
`/nightforge:verification-loop`.

### Install

Comes with the plugin (see [Install](#install)).

## `moat-sweep`

Asks what a product would still have if every competitor had its source code, then helps build
more of it. It scores the product against Helmer's 7 Powers (network effects, lock-in, cornered
resource, brand, counter-positioning, scale, process power), separates the cheap-to-clone core
from what piles up with use, and ranks moat ideas by lock-in *and* by how many new users each
brings. Below about 10 users it ranks distribution first, and it ends with one cheap test of
demand. `audit` (the default) only reports. `build` gives each idea its own worktree, branch and
PR in parallel, with shared migration numbers assigned up front, public exposure opt-in, and
cross-customer data counts-only behind a minimum crowd and a guard against subtracting answers.
`build <n,n>` builds the ideas you picked from the audit you read, without reranking them. It never
merges, deploys or sets secrets. User-invokable: `/nightforge:moat-sweep`.

### Install

Comes with the plugin (see [Install](#install)).

## `pr-sweep`

Walks a repo's open PRs with you, one at a time, until each is merged, closed, or held. For every PR (drafts stay
drafts until you mark them ready) it checks the PR is still needed against current main (did main already do this? does
another open PR overlap it? for a bug fix, does the bug even reproduce without the fix?), merges
main in, runs a code review, verifies every finding against the code, fixes what holds up,
validates, and runs the repo's verification skill to drive the fix through the real app. Then it
hands you one fixed-shape write-up — what it does, still needed, findings fixed and dropped, tests,
what was verified (and what couldn't be), your call, recommendation — and waits. You answer merge, close, change, or hold. A held PR stays watched and green until you merge it.
User-invokable: `/nightforge:pr-sweep`.

While you read one write-up, background agents prep the rest of the queue in their own worktrees,
so the next PR is ready the moment you answer (`/nightforge:pr-sweep serial` turns that off). It
never merges or closes on its own, never merges until every check on the head is green, and never
rebases a PR branch.

The rule it exists to enforce: **an old PR is a claim about an old main.** In its first run, three of
eight PRs turned out to be half-done by main, overlapping another PR, or fixing a bug that no longer
reproduced, and a fourth would have broken deploy with a migration version main had since taken.

### Install

Comes with the plugin (see [Install](#install)). No card — the repo you run it in is the input.

## `onboarding-sweep`

The hourly onboarding-improvement loop. A bot signs up as a brand-new user and writes what it hit
to a Notion "Onboarding dogfood" board, as run rows and finding rows. This sweep reads the board,
turns every actionable finding into a worktree-isolated fix agent that opens a PR, and moves each
finding's status as its PR merges and deploys. It also files findings for failed runs nobody wrote
up. Same split as error-sweep: the pipeline lives here, and the board IDs, caps and repo live in
a per-project card inside the scheduled task.

### Install

Comes with the plugin (see [Install](#install)). Then write a project card into an hourly
scheduled task.

## `ga-traffic-report`

A traffic report across every site you track in OpenSEO. It pulls a week of GA4 data per site
(channels, sources, top pages, key events, search opportunities), flags what needs you (tracking
gaps, traffic drops, lost conversions, bot traffic, failing site audits), and republishes one
artifact page that marks each item NEW or "open since". It also keeps OpenSEO site audits on a
cadence: a plain crawl every few days and a JavaScript-rendered audit with Lighthouse less often.
The audits are the only step that spends OpenSEO credits, and the card sets a floor below which
the costly audits stop.

### Install

Comes with the plugin (see [Install](#install)). Needs the OpenSEO MCP server. Then write a report
card ([docs/ga-traffic-report-card-template.md](docs/ga-traffic-report-card-template.md)) into a
scheduled task.

## `internal-links`

Keeps the links between a site's own pages correct, then adds a few good ones at a time. A script
reads the rendered HTML and lists links whose words name one page and open another, dead and
redirecting links, pages nothing links to, and phrases already in the text that could link to a page
Search Console shows close to ranking. Claude reads each one in context and drops the bad matches.
Fix scope opens one PR with at most 15 new links, never rewrites a sentence, and logs each change so
the next runs can compare positions 28 days before and after.

### Install

Comes with the plugin (see [Install](#install)). Needs Python 3.9+, and the OpenSEO MCP server for
Search Console data (without it, it only makes corrections). Give each repo a
`.claude/internal-links/config.json`; the fields are in
[SKILL.md](skills/internal-links/SKILL.md#config). Run `/nightforge:internal-links` to audit,
`/nightforge:internal-links fix` to open a draft PR.

## `unslop`

Cuts AI tells from any prose a person will read, and adds voice back. Repos that want it on for
every contributor, cloud agents included, still carry their own copy in `.claude/skills/unslop/`.
Keep that copy the same as this one.

### Install

Comes with the plugin (see [Install](#install)).

## `simple-issue-description`

Turns a rough bug report, feature request, support note or PR into a short issue about the
problem and the behavior you want, with the implementation detail taken out. User-invokable:
`/simple-issue-description`.

### Install

Comes with the plugin (see [Install](#install)).

## `changelog-entry`

Writes the changelog entry for the current PR. Each change is one file,
`changelog/YYYY-MM-DD-<slug>.md`, with a title, date, size (major, medium or minor) and 1-3 short
bullets written for the product's users. Each site turns those files into a JSON Feed at
`/changelog.json`. The skill reads the diff, picks the size or decides the PR needs no entry,
writes the file and mentions it in the PR body. A repo with no `changelog/` folder gets told so,
not a new pipeline. User-invokable: `/nightforge:changelog-entry`.

### Install

Comes with the plugin (see [Install](#install)).

## `perceived-performance`

Makes a UI feel fast whether or not the backend gets faster. It inventories a screen's
interactions and loads, sorts each by how long it takes and how risky it is, and picks a pattern:
instant acknowledgment, optimistic UI with rollback, skeletons, keeping stale content during
refetch, prefetch on intent, stale-while-revalidate, streaming, or a background job. It ends with
a checklist run on a throttled network. Reviews come back as a table of interactions with a
recommended pattern and priority for each. User-invokable: `/nightforge:perceived-performance`.

### Install

Comes with the plugin (see [Install](#install)).

## `unslop-ui`

Makes an existing dashboard look deliberate without turning it into a different one. It audits the
running app and reports the problems before changing anything, then fixes layout, spacing,
typography, cards, charts and tables through the shared components. Features, data, routes and
permissions stay as they are, and it flags anything that would change product behaviour. It ends
with before-and-after screenshots at desktop, tablet and mobile widths. Attach a design reference
if you have one. User-invokable: `/nightforge:unslop-ui`.

### Install

Comes with the plugin (see [Install](#install)).

## `video-logo-intro`

Puts a short logo opening on a video. The logo fades and grows in with a coloured glow, an
optional wordmark appears under it, and an ffmpeg transition (a circle opening, by default)
reveals the footage. It previews the first few seconds as a contact sheet before the full
render, and it always writes standard yuv420p H.264, so Windows players open the result.
User-invokable: `/nightforge:video-logo-intro`. Needs `ffmpeg` and `python` on PATH.

### Install

Comes with the plugin (see [Install](#install)).

## `short-form-video-edit`

Turns one continuous phone take into a 15-60 second vertical short. Whisper times every word,
OpenCV finds the speaker's face, and Claude picks the cuts: the later take of a repeated line,
no "cut that out" moments, cuts just outside word edges, a mix of wide, mid and close shots. The
whole edit is a TSV file you approve before the render, so fixing a join means changing a number.
The render adds one-word-at-a-time captions and places a screenshot in the empty side of the
frame, then checks audio/video sync and writes one frame per cut to look at. Adapted from Brooke
Lacey's workflow on ChatPRD's *How I AI*. User-invokable: `/nightforge:short-form-video-edit`.
Needs `ffmpeg` and `ffprobe` (with libx264 and libass) and `python` with `openai-whisper` and `opencv-python`.

### Install

Comes with the plugin (see [Install](#install)).

## `postiz-post`

Posts one finished video to every channel in a Postiz group, such as "Personal", through the
Postiz MCP. It makes a small upload copy, writes text for each channel (X's 280 characters,
LinkedIn's long version, a YouTube title and tags, a TikTok caption), and waits for your yes
before anything goes out. After your yes it uploads the file through the Postiz public API
(with `POSTIZ_API_KEY` set) or has you pick it in the Postiz upload box, and one call publishes or
schedules every channel. It reports each post's preview link. The skill also lists the platform
settings that broke a post before, such as X's reply setting and TikTok's required toggles.
User-invokable: `/nightforge:postiz-post`. Needs the Postiz MCP connected, and `ffmpeg` for the upload copy. Optional: `POSTIZ_API_KEY` in the environment, to upload without the upload box.

### Install

Comes with the plugin (see [Install](#install)).

## `content-week`

Turns a week of filmed clips into a week of drafted posts for one product. It searches what went
viral in the niche that week, writes 6 hooks per video idea in the product's voice, lets you
fix the hooks, then cuts 6 Instagram variants and 1 TikTok cut per idea with ffmpeg, hook text
burned into the first 3 seconds. You add sound in Instagram's Edits app, then
`/nightforge:content-week schedule` puts every post into Postiz as a draft on its slot. It never
publishes or schedules; you approve on the Postiz calendar. Each product keeps its own content
folder with `brand.md` (voice, CTA, posting plan, banned words) and `hooks.txt` (winners the
skill reads every week); `/nightforge:content-week setup` makes one. Adapted from Nicholas
Calez's Codex skill. Needs `ffmpeg` and `ffprobe` and the Postiz MCP. Optional:
`POSTIZ_API_KEY`, as for `postiz-post`.

### Install

Comes with the plugin (see [Install](#install)).

## `sync-docs`

Keeps a repo's doc pages honest about the files they describe. Sources carry a `@doc:<key>` comment,
the page that explains them carries a matching `docKey:` marker, and a registry ties the two
together. The audit finds pages whose sources changed, tags nobody registered, pages no index links
to, and lists that no longer match disk. Fix scope repairs them, and never deletes a page or invents
a detail.

It is one skill for every repo. Each repo adds `.claude/sync-docs/config.json`, which says where its
sources and docs are and which checks apply (index, status, tests, inventory), plus its
`registry.json` and, if needed, a `rules.md`. This repo uses it on itself: `docs/project-card-template.md`
documents a card that the pipeline and every adapter *read*, so a new required field in an adapter
would otherwise make that page silently wrong.

### Install

Comes with the plugin (see [Install](#install)). Then give a repo its config and registry (see
[docs/sync-docs.md](docs/sync-docs.md)). Run `/nightforge:sync-docs` to audit,
`/nightforge:sync-docs fix` to repair. Full mechanism: [docs/sync-docs.md](docs/sync-docs.md).
