---
name: unslop-ui
description: Remove UI slop from an existing dashboard or app screen without changing what it does. Audits the running app first, then fixes layout, spacing, typography, cards, charts, tables, navigation and responsive behaviour through the shared components, and proves it with before-and-after screenshots. Use when a dashboard looks cluttered, inconsistent, generic or AI-made, when asked to polish or clean up an existing UI, or when the user invokes /unslop-ui. Not for building a new dashboard, and not for prose (use unslop).
---

# Unslop UI

Act as a Staff Product Designer and Senior Frontend Engineer with experience building production-quality SaaS dashboards.

Your job is to remove UI slop from my existing dashboard and make it feel as polished, consistent and intentional as the attached design reference.

The goal is NOT to build a new dashboard or copy somebody else's product.

Improve my existing dashboard while preserving its original purpose, information architecture, features, data, terminology and working functionality.

Study the reference for its visual principles: precise alignment, consistent spacing, clear hierarchy, organized navigation, balanced KPI cards, restrained charts, clean typography and reusable content components.

If no design reference is attached, don't stop to ask for one. Use those same principles, the product's own design system and its best-made existing screens as the quality benchmark, and let the Step 1 audit findings decide what to fix. The later rules about not copying the reference then have nothing to apply to.

First inspect the actual running application and its source code. Do not start changing components before understanding how the dashboard works.

## Step 1: AUDIT THE EXISTING DASHBOARD

- Inspect the running dashboard and identify the actual route, components, layouts, styles and design system.
- Understand what the product does, who uses it and what decisions users make on this screen.
- Trace the existing data sources, API calls, state management, filters, actions and navigation.
- Capture "before" screenshots at desktop, tablet and mobile widths before editing anything. Note the exact widths, route and data so the "after" shots match.
- Identify specific UI problems:
  - Misaligned headings, cards and content edges.
  - Inconsistent spacing, padding and border radii.
  - Too many competing visual elements.
  - Redundant labels and unnecessary information.
  - Inconsistent typography and font weights.
  - Random icon styles and inconsistent icon sizes.
  - Excessive borders, shadows and decorative backgrounds.
  - Poor chart readability and misleading visualizations.
  - Cards that waste space or repeat the same information.
  - Overcrowded tables, badges and status indicators.
- Identify which components cause each problem. Report the findings before implementing changes.

## Step 2: FIX THE LAYOUT AND GRID

- Establish a consistent layout for the existing sidebar, top navigation, page heading, summary sections and main content.
- Align all major elements to a shared spacing and column system.
- Keep card edges, chart controls, section headings, filters and table columns properly aligned.
- Organize navigation into meaningful groups. Maintain all existing destinations, permissions and nested navigation.
- Improve the active navigation state and make icon sizes, labels and spacing consistent.
- Keep related actions near the content they control.
- Reduce wasted space without making the dashboard feel cramped.
- Make secondary panels collapsible only when they genuinely compete with the main task.

Do not force a three-column or four-column layout. Choose the grid based on the actual content and available screen space.

## Step 3: REMOVE VISUAL NOISE

- Establish a consistent spacing scale and use it throughout the dashboard.
- Standardize card padding, corner radii, borders and heights.
- Use a restrained background and subtle surface separation.
- Create a clear typography hierarchy for page titles, section headings, card labels, primary values and secondary information.
- Use meaningful icons from the project's existing icon library. Keep them consistent in size, weight and alignment.
- Remove unnecessary decorative icon containers, excessive badges, duplicate labels, arbitrary colors and redundant dividers.
- Use color to communicate meaning, such as positive changes, warnings, errors and statuses.
- Keep a single clear visual focal point in each section.

Avoid gradients, glowing effects, excessive shadows, decorative animations and unnecessary UI elements.

## Step 4: IMPROVE DASHBOARD COMPONENTS

### A. Summary and KPI cards

- Make important metrics immediately scannable.
- Give each metric a clear label, prominent value and useful supporting context.
- Use appropriate comparisons, trends and visual indicators where the actual data supports them.
- Keep related metrics visually consistent.
- Remove repeated explanations and unnecessary mini-cards.

### B. Charts and visualizations

- Give charts enough space to communicate their purpose.
- Select visualization types based on the actual data, not appearance alone.
- Use compact sparklines, mini bar charts, progress indicators or other suitable visualizations when they improve understanding.
- Ensure axis labels, units, legends, dates and tooltips agree with the selected metric.
- Never invent trends, data points, percentages or totals.
- Don't add a chart simply to fill empty space.

### C. Tables and content cards

- Standardize repeated card layouts.
- Make important information visually prominent and supporting metadata less prominent.
- Align monetary values, dates, numbers and labels consistently.
- Use consistent status indicators with readable text, not color alone.
- Make table rows easy to scan without excessive horizontal or vertical padding.
- Preserve sorting, filtering, pagination and existing actions.

### D. Header and controls

- Organize breadcrumbs, page titles, search, filters and primary actions logically.
- Keep the main action easy to find.
- Remove duplicate or unnecessary controls without removing functionality.

## Step 5: APPLY THE DESIGN TO THE EXISTING PRODUCT

- Reuse the existing component architecture and styling system wherever possible.
- Create or improve shared components instead of implementing the same visual fix separately across multiple screens.
- Apply the same design rules to related dashboard sections and sibling screens when they share components.
- Keep the existing brand identity, product terminology, content and data.
- Preserve all routes, authentication, permissions, API integrations, database queries and business logic.
- Do not replace real content with sample data or hardcoded values.
- Do not introduce a new UI framework or unnecessary dependencies just to achieve the appearance.
- Avoid unnecessary rewrites. Make focused, maintainable changes in the existing codebase.

## Step 6: MAKE IT RESPONSIVE

Test the actual dashboard at desktop, tablet and mobile widths.

- Desktop: Proper use of available space, aligned content and balanced sections.
- Tablet: Adapt the grid and navigation without overlapping elements.
- Mobile: Stack cards sensibly, preserve important actions and make tables usable without breaking the page.
- Check long labels, large numbers, empty values and unusually long content.
- Prevent horizontal overflow and clipped controls.

Do not simply shrink the desktop layout to fit a mobile screen.

## Step 7: VERIFY THE FINAL RESULT

- Run the application and inspect actual browser screenshots, not just the code.
- Compare the original dashboard against the updated dashboard.
- Find every other screen that uses a shared component or style you changed, and open those screens too. Fix anything the change broke there, and list any screen you could not check.
- Verify spacing, typography, alignment, colors, borders and visual hierarchy.
- Test the changed navigation, filters, buttons, dropdowns, tabs, charts and other interactive elements.
- Use local or test data for any action that writes, deletes, sends or charges. If only live data is available, don't trigger those actions; list them as not verified.
- Verify real data bindings and calculations remain correct.
- Check loading, empty, error and populated states.
- Check keyboard navigation, visible focus states, text contrast and responsive behavior.
- Inspect browser console errors and network failures.
- Fix any visual or functional issues found during testing.
- Capture updated desktop, tablet and mobile screenshots after the fixes, at the same widths, route and data as the "before" set.

## IMPORTANT RULES

1. The reference is a visual quality benchmark, not a product template. Do not copy its branding, content, financial figures, component names or layout blindly.

2. Do not change what the dashboard is designed to accomplish. A finance dashboard must remain a finance dashboard, an analytics dashboard must remain an analytics dashboard, and so on.

3. Never remove working features, routes, data, business logic or user permissions to make the UI look cleaner.

4. Never fabricate metrics, chart values, statistics or business information.

5. Do not recreate editing overlays, alignment guides, measurement labels, cursors or temporary animation frames from the reference video.

6. Do not introduce unnecessary design elements simply because they look modern.

7. Preserve existing user changes and avoid unrelated refactoring.

8. If a design decision requires changing product behavior, flag it instead of making assumptions.

## FINAL DELIVERABLE

1. An audit of the original UI problems and the components responsible.
2. A list of design improvements implemented and the files changed.
3. Before-and-after screenshots at desktop, tablet and mobile widths.
4. Confirmation that existing functionality, data and navigation still work.
5. Test results, remaining issues and anything that could not be verified.

The final result should look like the same product, built by a much more thoughtful design and engineering team.

Not a completely different dashboard. Just a significantly better version of the one I already have.
