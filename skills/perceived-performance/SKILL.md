---
name: perceived-performance
description: Make a UI feel fast, whether or not the backend gets faster. Audits or builds interaction feedback, loading states and async actions using time budgets, optimistic UI, skeletons, prefetching and stale-while-revalidate. Use when building or reviewing UI interactions, loading states or mutations, when an app "feels slow" or "janky", or when the user invokes /perceived-performance.
---

# Perceived Performance

Users judge speed by feedback, not by the stopwatch. This skill makes every interaction *feel* fast, whether or not the backend gets faster. It doesn't assume a stack: translate the patterns to the project's framework and data layer (React Query/TanStack, SWR, Svelte stores, HTMX, native, and so on).

## Time budgets

Use these thresholds to decide what each interaction needs:

| Duration | User perception | Required response |
|---|---|---|
| < 16 ms | Smooth frame | Animations and drag stay on the compositor (transform/opacity) |
| < 100 ms | Instant | Visual acknowledgment of every input (pressed state, focus, toggle flip) |
| 100 ms to 1 s | Slight delay, still in flow | Acknowledge right away. No loader for the first ~300 ms; past that the anti-flicker rules below apply |
| 1 s to ~4 s | Waiting | Skeleton or inline spinner, shown only after ~300 ms |
| > ~4 s | Losing attention | Determinate progress, steps, or move the work to the background and notify |
| > ~10 s | Gone | Background job + notification/toast; never block the UI |

Two anti-flicker rules:
- **Delay before showing**: don't show a loader until ~300 ms have passed, so fast responses never flash one.
- **Minimum display**: once a loader is visible, keep it up for ~500 ms so it doesn't blink.

## Workflow

1. **Inventory interactions.** List every user-triggered action and every data load on the screen or feature: clicks, submits, navigations, filters, initial loads, refetches.
2. **Measure or estimate the duration** of each on a realistic network (throttle to Fast 4G / Slow 4G), not localhost.
3. **Classify each** by duration (table above) and by risk:
   - Is success very likely (> ~99%)?
   - Is it reversible?
   - Is it idempotent or safe to retry?
   - Do other users need the result to be strictly consistent?
4. **Pick patterns** with the selection guide below.
5. **Implement**, following the pattern rules.
6. **Verify** with the checklist at the end.

When reviewing an existing app, report findings as a table: `Interaction | Current behavior | Est. duration | Recommended pattern | Priority`.

## Pattern selection guide

| Situation | Pattern |
|---|---|
| Any input | Immediate acknowledgment |
| Mutation that's likely to succeed, reversible and low-stakes (like, toggle, reorder, rename, add item, mark done) | Optimistic UI |
| Mutation that's high-stakes or irreversible (payment, delete without undo, publish, send) | Pessimistic: disable + inline progress, then confirm |
| Destructive action users do often | Optimistic removal + Undo toast (perform after the undo window, and right away if the user navigates away or closes the page first) |
| Initial page or section load with a known layout | Skeleton |
| Refetch / filter / pagination when data is already on screen | Keep stale content visible + subtle busy indicator |
| Data the user will likely need next | Prefetch on intent |
| Data that changes but where a slightly stale view is fine | Stale-while-revalidate |
| Large or slow-to-generate responses | Streaming / incremental render |
| Long-running work | Background job + progress + notification |

## Pattern rules

### Immediate acknowledgment
- Every clickable element has `:active`/pressed styling and responds within one frame.
- Toggles, checkboxes and tabs change state visually before any network call resolves.
- Submit buttons switch to a busy state right away (label change or inline spinner). Prevent double submits by ignoring repeat clicks (`aria-disabled="true"`), not by hiding the button. The native `disabled` attribute drops keyboard focus from the button the user just pressed.
- Input must never feel dropped. If the main thread is busy, the work is too heavy for it: chunk it, defer it, or move it to a worker.

### Optimistic UI
- Snapshot the previous state, apply the expected result locally, send the request, then **reconcile** with the server's response. Server-assigned IDs, timestamps and computed fields replace the optimistic placeholders.
- On failure, roll back to the snapshot, show a clear error tied to the affected item (not just a generic toast), and offer retry.
- A rollback must never undo a newer edit. Restore the snapshot only if the item still holds the value this mutation wrote; if a later mutation has changed it, keep the current value and reconcile with the server. Where that check is awkward, queue mutations per item so each starts after the previous one settles.
- Use client-generated IDs or idempotency keys so retries can't create duplicates.
- While a mutation is pending, cancel or ignore in-flight refetches of the same data, so a stale response doesn't overwrite the optimistic state.
- Mark pending items subtly (reduced opacity, a small "saving" indicator) when the user might act on them before confirmation.
- **Don't** use it for payments or irreversible actions: those always stay pessimistic. Operations needing strict cross-user consistency (last seat, unique names, inventory) stay pessimistic too, with one exception: a reversible one may be optimistic when a server-side linearizable check backs it and a conflict rolls back with a graceful message.

### Skeletons
- Match the real layout's dimensions so nothing shifts when content arrives (CLS ≈ 0).
- Prefer skeletons over spinners for content areas. Keep spinners for small, inline, action-level waits.
- Render the shell (header, nav, static text) right away; skeleton only the parts that depend on data.
- Subtle shimmer at most. Under `prefers-reduced-motion`, use a static placeholder.

### Keep stale content during refetch
- When filters, sorts or pages change, keep showing the previous results (optionally dimmed) with a small busy indicator. Don't drop the list back to a skeleton.
- Keep scroll position and focus stable.

### Prefetch on intent
- Prefetch route data and code on hover (after a ~50–100 ms delay), on focus, on `pointerdown`, or when a link enters the viewport.
- Prefetch the obvious next step: next page, the first list item's detail view, the next wizard step.
- Cap it. Skip prefetching on slow or data-saver connections (`navigator.connection.saveData` / `effectiveType`) and for expensive endpoints.

### Stale-while-revalidate
- Serve cached data right away, revalidate in the background, update in place.
- Show a "last updated" hint or a gentle refresh when staleness matters to the user.
- Revalidate on window focus and on reconnect for data that changes often.

### Streaming / incremental render
- Send above-the-fold content first and stream the rest (SSR streaming, suspense boundaries, chunked lists, token streaming for AI output).
- Render long lists incrementally, or virtualize them.

### Long-running work
- Show determinate progress when you can measure it, and named steps when you can't ("Uploading → Processing → Done").
- Let users leave the screen: move the work to a background job, persist its status, and notify on completion.
- Give an honest time estimate if you have one. No fake progress bars that stall at 99%.

### Motion
- UI transitions run 150–300 ms: ease-out entering, ease-in exiting. Animate only `transform` and `opacity`.
- Animation must never block input or hold back content that's already available.
- A brief success cue (checkmark, pulse) confirms an action landed.
- Honor `prefers-reduced-motion`.

## Accessibility
- Set `aria-busy="true"` on regions while they load, and announce completion or errors for async actions through an `aria-live="polite"` region.
- Hide skeletons from assistive tech (`aria-hidden`) and announce "Loading…" once instead.
- Busy buttons keep an accessible name ("Saving…"), and focus isn't lost when content swaps in.

## Anti-patterns to flag
- Full-page spinners for partial updates.
- Spinners that flash for under 300 ms.
- Blanking existing content on refetch.
- Layout shift when data arrives.
- Optimistic updates with no rollback or error path.
- Disabling a whole form while one field validates remotely.
- Waterfalls: sequential fetches that could run in parallel or be prefetched.
- Blocking navigation on data that could load after the route renders.
- Fake progress bars, or animations that make users wait.

## Verification checklist
- [ ] Tested on a throttled network (Slow 4G) and a mid-range or CPU-throttled device, not just localhost.
- [ ] Every input shows visible feedback within 100 ms.
- [ ] No loader flashes on fast responses, and none blinks on and off.
- [ ] No layout shift when data loads (check CLS in DevTools or Lighthouse).
- [ ] Optimistic actions roll back correctly when the request fails (force a failure to test it).
- [ ] Retrying a failed mutation creates no duplicates.
- [ ] Refetches keep stale content and scroll position.
- [ ] Long operations survive navigating away and report completion.
- [ ] Reduced-motion and screen-reader behavior checked.
- [ ] Report what changed per interaction, with before/after time-to-first-feedback where measurable.
