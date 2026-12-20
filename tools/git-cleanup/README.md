# git-cleanup

Scans a folder of git repos for stale worktrees and merged local branches. It reports by
default and removes nothing. With `--ps1 FILE` it also writes a PowerShell script that
removes only the safe set, as a dry run unless you pass `-Apply`.

- `git_cleanup.py`: the scanner. Run `python git_cleanup.py --help` for flags. `--root`
  defaults to `~/source/repos/jfreal`.
- `SKILL.md`: the prompt of the daily `git-cleanup` Claude scheduled task that drives it.

## Categories

| | Meaning | In the generated script? |
|---|---|---|
| A | Worktree merged into main/master, no uncommitted files | yes: `worktree remove`, then its branch |
| B | Worktree merged, but has uncommitted files | no, look by hand |
| C | Worktree outside the scan root, or its folder is gone | `worktree prune` for gone folders |
| D | Worktree unmerged, clean, idle N+ days | no, look by hand |
| E | Local branch merged into main/master, not checked out | yes: branch delete |

## How branch deletes stay safe

`git branch -d` compares a branch with the checked-out branch (or its upstream), not with
main. When a repo has a feature branch checked out, it refuses branches that are already in
main. So the generated script checks main itself right before each delete: local
`main`/`master` for locally merged branches, `origin/main` for branches merged only upstream.
It then deletes with `-D`. A branch that is no longer fully inside is skipped, not deleted.

## Where it runs

The scheduled task runs a copy in `%USERPROFILE%\.claude\scheduled-tasks\git-cleanup\`. That
copy's `SKILL.md` has the real paths in place of `%USERPROFILE%`. After you edit the script
here, copy `git_cleanup.py` there, or the change does not take effect.
