---
name: content-week
description: Plan, write, cut and draft one week of short-form videos for a product. Studies what went viral in the niche that week, writes hooks, on-screen text and per-platform captions in the product's voice, cuts several vertical variants per video idea from b-roll with ffmpeg, then puts every post into Postiz as a draft for approval. Each product keeps its own content folder with brand.md and hooks.txt. Use when the user invokes /content-week, or asks to plan, batch or schedule a week of TikToks, Reels or shorts for an app or product. Not for one finished video (postiz-post) or for editing one talking-head take (short-form-video-edit).
---

# Content week

One run turns a week of filmed clips into a week of drafted posts. Research and writing come
first, the cut happens next, sound goes on by hand in Instagram's Edits app, and the schedule
run puts drafts in Postiz. **Nothing is ever published or scheduled by this skill.** The user
approves every post on the Postiz calendar.

Adapted from Nicholas Calez's `content-week` Codex skill (X article, Dec 2026). Changes from
the original: one content folder per product instead of one hardcoded app, the settings live
in `brand.md` instead of the skill file, a check of the hooks before cutting, and the Postiz
step reuses what `postiz-post` learned.

## Mode

The words after `/content-week`:

| Mode | Runs |
|---|---|
| `setup` | [Setup](#setup) once per product |
| *(none)* | steps 1 to 4, then stops so the user can add sound |
| `schedule` | step 5 only, from the finished files in `ready/` |

## The content folder

One folder per product. Ask which product if the open folder doesn't make it obvious (look for
`brand.md`). John keeps clips in Google Drive so phone uploads sync to the PC, so expect a path
like `My Drive/content/<product>/`. Keep every path relative to the content folder.

```
<content folder>/
  brand.md          voice, audience, CTA, posting plan, banned words, captions that did well
  hooks.txt         one winning hook per line; the user adds to it, the skill reads it
  research/         links and screenshots the user saw doing well; week.md each run
  footage/in/<idea>/  this week's raw clips, one folder per video idea
  footage/out/<idea>/ copy.md and the cut variants
  ready/            the variants after sound was added in Edits, same file names
  archive/<week-start>/  a finished week's footage/, ready/ and logs, moved here by step 5
```

A file in `footage/in/` or `ready/` may still be syncing from Drive. A 0-byte file, or one
whose size changes between two `ls` calls a few seconds apart, is not ready: skip it and say so.

## Setup

1. Create the folders and an empty `hooks.txt`.
2. Ask these one at a time (or in one `AskUserQuestion` form where the answers are short).
   Check John's memory and the product's repo or site first, and offer what you find as the
   default instead of asking cold.
   - The product, in one line, and its niche.
   - The voice in three words, and the audience.
   - The line every Instagram caption ends on (the CTA).
   - Words never to use.
   - Posts per day and times: suggest 3 Instagram trial reels, 1 TikTok, 1 X post.
   - Timezone (John: America/New_York).
   - 3 to 5 captions that did well (optional).
3. Write `brand.md` under the headings **Product**, **Niche**, **Voice**, **Audience**, **CTA**,
   **Posting plan**, **Timezone**, **Banned words**, **Captions we liked**.
4. Check `ffmpeg`, `ffprobe` and the Postiz MCP (`integrationList`; load the Postiz tools with
   one `ToolSearch` `select:` call, they share an `mcp__<server>__` prefix). List the channels
   found. If Postiz isn't connected, say so and stop there; setup is otherwise done.

## 1. Study the week

Always read `brand.md` and `hooks.txt` first.

- `WebSearch` for the strongest short-form posts in the niche from the last 7 days on TikTok,
  Instagram Reels and X. Read every link and screenshot in `research/`.
- Write `research/week.md`: the 10 strongest hooks word for word, with the source link, the
  format behind each (length, shot, text style), and 3 ideas this product hasn't tried.
- TikTok and Instagram often block fetches. Say which sites blocked you and work from
  `research/` and what search returned. Never make up a view count or a hook.

## 2. Write

If `footage/out/` or `ready/` still holds a previous week (a `footage/out/week.md` with an
older date), stop and ask whether to archive it to `archive/<that week-start>/` first. Never
mix two weeks in these folders.

Ask for the date the week starts. Suggest the next Monday from `date`, but never assume it.
Save the confirmed date to `footage/out/week.md` (one line, `week-start: YYYY-MM-DD`): the
schedule run reads it from there.

For each folder in `footage/in/`:

- Look at the clips first: `ffprobe` each one, and pull a frame or two
  (`ffmpeg -ss 1 -i clip.mov -frames:v 1 f.jpg`) so the hooks match what was actually filmed.
- 6 hooks in the product's voice, at most 8 words, built from `research/week.md` and the
  winners in `hooks.txt`. Vary the angle: problem, payoff, number, contrarian, question, story.
- On-screen text per hook: at most two short lines.
- Captions, run through the `unslop` skill:
  - **TikTok:** one line and 3 to 5 niche hashtags. Title at most 90 characters.
  - **Instagram:** 1 to 3 short lines, then the CTA from `brand.md`.
  - **X:** one punchy line, no hashtags, under 280 characters. Count them.
- No banned word anywhere. Save to `footage/out/<idea>/copy.md`.

**Checkpoint.** Show the hooks for every idea as a short table and ask which to keep or change.
Cutting is the slow part, so fix the words here. If the user said to run unattended, keep going
and note that the hooks weren't reviewed.

## 3. Cut

For each idea, make 6 Instagram variants of 7 to 20 seconds and 1 TikTok cut of 7 to 11
seconds. Each variant changes the hook, the length and the clip order. Open on the strongest
shot for its hook; fill with b-roll. If the idea is one person talking to camera, use the
`short-form-video-edit` skill for the cut instead: word-level cuts matter there and a b-roll
montage doesn't.

Work in a scratch folder (`footage/out/<idea>/tmp/`) and delete it when done. All output is
1080x1920, 30 fps, H.264 yuv420p, AAC 48 kHz stereo.

Clip with audio:

```bash
ffmpeg -y -ss START -t SECONDS -i IN.mov \
  -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1,format=yuv420p" \
  -c:v libx264 -preset fast -crf 20 -c:a aac -ar 48000 -ac 2 seg_01.mp4
```

Clip without audio (adds silence so the join works):

```bash
ffmpeg -y -ss START -t SECONDS -i IN.mov -f lavfi -i anullsrc=r=48000:cl=stereo \
  -map 0:v:0 -map 1:a:0 -shortest \
  -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1,format=yuv420p" \
  -c:v libx264 -preset fast -crf 20 -c:a aac -ar 48000 -ac 2 seg_02.mp4
```

Join (`list.txt` holds one `file 'seg_01.mp4'` line per segment):

```bash
ffmpeg -y -f concat -safe 0 -i list.txt -c copy joined.mp4
```

Hook text for the first 3 seconds (`hook.txt` holds the text, two lines at most):

```bash
ffmpeg -y -i joined.mp4 \
  -vf "drawtext=textfile=hook.txt:expansion=none:fontfile='FONT':fontsize=64:fontcolor=white:borderw=5:bordercolor=black:x=(w-text_w)/2:y=h*0.2:enable='lt(t,3)'" \
  -c:v libx264 -preset fast -crf 20 -pix_fmt yuv420p -c:a copy FINAL.mp4
```

- `expansion=none` keeps a `%` in a hook ("Cut 40% of prep") as text; without it drawtext
  fails on a stray `%`.
- `FONT` is a bold font already on the machine. On Windows, `C:/Windows/Fonts/arialbd.ttf`
  works; in the filter, escape the drive colon as `C\:/Windows/Fonts/arialbd.ttf`.
- Name each file `<idea>_<hook-slug>_<ig|tt>_<seconds>s.mp4`.
- Check before reporting: one frame at 1 s from each variant (the hook text is on screen and
  not cut off), and `ffprobe` duration within the target range.
- If an idea's clips are too thin or too messy to cut 7 variants well, make fewer and say why.

## 4. Report and stop

List every file with its hook, platform and length, and the contact frames if the user is
looking. Then tell them the next move in plain words: add sound in the Edits app, export into
`ready/` with **the same file names** (Edits renames them), then run `/content-week schedule`.
Sound stays manual on purpose: it's a big lever, and Instagram seems to favour videos made in
Edits.

## 5. Schedule (schedule mode only)

Read the `postiz-post` skill first. Its platform notes (TikTok's required toggles, X's
`who_can_reply_post`, Instagram's `post_type`) and its upload steps apply here unchanged.

1. Read the week start from `footage/out/week.md` and confirm it with the user before
   assigning any slot. If the file is missing, ask for the date; never assume one.
   If `ready/` is empty, stop and say so. Match every file in `ready/` to a variant in
   `footage/out/` by name and to its caption in `copy.md`. Ask about any that don't match.
2. `integrationList` for the TikTok, Instagram and X channel ids for this product. If the
   product has a Postiz group, use it. If Postiz isn't connected, stop and say how to connect it.
3. `integrationSchema` once per platform. Instagram variants go out as **trial reels** if the
   schema offers a trial-reel setting; if it doesn't, post them as Reels and say so. TikTok
   uses `content_posting_method: DIRECT_POST`.
4. Make an upload copy of each file if it's over about 50 MB (the `postiz-post` ffmpeg
   command), then upload each one through the Postiz public API when `POSTIZ_API_KEY` is set,
   or the upload widget otherwise. Don't rely on `mediaListTool` to find files uploaded in the
   Postiz web app; it has returned an empty list for them.
5. Spread the posts over the week: Instagram variants across the Instagram times in
   `brand.md`, the TikTok cut on TikTok and X at their times, each converted from the
   product's timezone to UTC. Get the current UTC time with `date -u` and use only slots
   still ahead of it; a week that has already started loses its past slots. If there are more
   variants than slots, use the best ones and list the rest as spares.
6. Create every post with `integrationSchedulePostTool` and `type: draft`, with its date set
   to its slot. Before each call, skip any file and channel pair already in
   `footage/out/schedule-log.md`, so a retry after a failed call never drafts a post twice.
   One call per day is fine; `content` is HTML, one `<p>` per paragraph. Drafts
   don't publish, so this step needs no approval, but **never** use `now` or `schedule` here,
   even if asked mid-run: tell the user to approve the drafts in Postiz instead.
7. Append to `footage/out/schedule-log.md` right after each call that succeeds, not at the
   end: date, time, channel, file, caption, post id.
8. Once every file is drafted, move this week's files into `archive/<week-start>/` (moves,
   not deletes) so next week starts empty: everything in `footage/out/` and `ready/`, and only
   the `footage/in/<idea>/` folders that have a matching `footage/out/<idea>/`. Any other
   folder in `footage/in/` is next week's clips still arriving from Drive; leave it. If some files
   failed, leave everything in place and say which.
9. Finish with how many drafts went to each channel and "Open Postiz, Calendar, week view to
   approve."

## Over time

- When a hook does well, add it to `hooks.txt`. Ask the user at the start of each run whether
  last week had a winner.
- To change how the skill behaves for one product, change `brand.md`. Change this file only
  for things that apply to every product.

## If it goes wrong

| Problem | Fix |
|---|---|
| `drawtext` error, or no text on screen | The font path is wrong or unescaped. On Windows escape the drive colon (`C\:/...`). Check `ffmpeg -filters` lists `drawtext` |
| Concat fails or audio drifts | A segment has a different audio layout or no audio. Re-make it with the silent-clip command, so every segment is AAC 48 kHz stereo |
| Clip is sideways | The cut commands already apply a phone's rotation tag, so a sideways result means the tag is missing or wrong. Rotate it once (`ffmpeg -i raw.mov -vf transpose=1 -c:v libx264 -crf 18 -c:a aac fixed.mp4`; `transpose=2` turns the other way) and cut from `fixed.mp4` |
| Postiz rejects the batch (`output.errors`) | Nothing was created. Fix the setting it names and resend the whole call |
| No upload box and no API key | Ask the user to set `POSTIZ_API_KEY`, or to upload the `ready/` files in Postiz and paste their `https://uploads.postiz.com/` links |
