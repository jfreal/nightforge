---
name: git-cleanup
description: Cleanup my local git
---

Scan all repositories in %USERPROFILE%\source\repos\jfreal for stale worktrees and branches that can be cleaned up.

1. For each repo, list worktrees that are no longer in use (e.g., checked out but abandoned, or pointing to deleted branches).
2. List local branches that are fully merged into main or master and safe to delete.
3. For each item, show the name, last activity date, and reason it's a candidate for cleanup.
4. Present a summary table or list, then prompt the user with specific commands to remove any items they choose — do not execute removals automatically.

How to run it:
- Create today's folder first. The scan's output is redirected into it, and the shell opens that file before the script runs, so the folder must already exist. With today's date as YYYY-MM-DD:
    New-Item -ItemType Directory -Force -Path %USERPROFILE%\source\repos\jfreal\nightforge\.cleanup-YYYY-MM-DD | Out-Null
- Then run the script next to this file, in report mode, and have it write the safe cleanup script into that folder too:
    python %USERPROFILE%\.claude\scheduled-tasks\git-cleanup\git_cleanup.py --ps1 %USERPROFILE%\source\repos\jfreal\nightforge\.cleanup-YYYY-MM-DD\cleanup.ps1 > %USERPROFILE%\source\repos\jfreal\nightforge\.cleanup-YYYY-MM-DD\scan.txt
- Never pass --apply. Never run cleanup.ps1 with -Apply yourself.
- Check the generated script by running it once with no arguments (a dry run that changes nothing):
    powershell -NoProfile -ExecutionPolicy Bypass -File %USERPROFILE%\source\repos\jfreal\nightforge\.cleanup-YYYY-MM-DD\cleanup.ps1
  Report its last line (would be removed / skipped / failed counts).
- Write report.md in the same folder: counts per category, what changed since the previous day's .cleanup-* folder, and the items in categories A and C.
- In the final message, give the user these two commands, with the real date filled in, as the only way to remove things:
    & "%USERPROFILE%\source\repos\jfreal\nightforge\.cleanup-YYYY-MM-DD\cleanup.ps1"
    & "%USERPROFILE%\source\repos\jfreal\nightforge\.cleanup-YYYY-MM-DD\cleanup.ps1" -Apply
  The first is a dry run. The second removes. Say that a line can be deleted or commented out with # to keep that item. Categories B and D are not in the script and need a look by hand.

If there are no stale worktrees or branches, confirm briefly.
