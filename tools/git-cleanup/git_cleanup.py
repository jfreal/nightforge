#!/usr/bin/env python3
"""git-cleanup - scan a folder of git repos for stale worktrees and merged
branches, then remove the ones you pick.

Report only by default. Nothing is removed unless you pass --apply.

  python git_cleanup.py                  report only
  python git_cleanup.py --apply          report, then pick items interactively
  python git_cleanup.py --apply --yes    no prompts: remove only the safe set
                                         (category A worktrees + locally-merged branches)
  python git_cleanup.py --ps1 FILE       report, and write FILE: a PowerShell script that
                                         removes the safe set (dry run unless -Apply)

Categories
  A  worktree, merged into base, clean             -> safe to remove
  B  worktree, merged into base, uncommitted work  -> needs --force
  C  worktree outside the scan root, or path gone  -> usually abandoned
  D  worktree, unmerged, clean, idle N+ days       -> your call
  everything else is left alone
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_ROOT = Path.home() / "source" / "repos" / "jfreal"
NOW = datetime.now(timezone.utc)


# ---------------------------------------------------------------- git plumbing


class Res:
    __slots__ = ("code", "out", "err")

    def __init__(self, code: int, out: str, err: str):
        self.code, self.out, self.err = code, out, err

    @property
    def ok(self) -> bool:
        return self.code == 0


def git(args, cwd=None) -> Res:
    """Run git with an argument list. No shell, so no quoting problems."""
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return Res(proc.returncode, proc.stdout.strip(), proc.stderr.strip())


def norm(p) -> Path:
    """Normalise a path for comparison. Windows is case-insensitive."""
    q = Path(str(p)).expanduser()
    try:
        q = q.resolve()
    except OSError:
        q = q.absolute()
    return Path(os.path.normcase(str(q)))


def is_inside(child, parent) -> bool:
    c, p = norm(child), norm(parent)
    return c == p or p in c.parents


# ---------------------------------------------------------------- data model


@dataclass
class Worktree:
    repo: Path
    repo_name: str
    path: Path
    exists: bool
    branch: str | None
    head: str
    detached: bool
    locked: bool
    prunable: bool
    dirty: int
    last: datetime | None
    merged_base: bool
    merged_origin: bool
    external: bool
    category: str
    reason: str

    @property
    def label(self) -> str:
        return self.branch or "(detached)"


@dataclass
class Branch:
    repo: Path
    repo_name: str
    name: str
    last: datetime | None
    merged_base: bool
    merged_origin_only: bool


# ---------------------------------------------------------------- scanning


def find_repos(root: Path):
    """One entry per distinct .git store, so extra checkouts of one repo collapse."""
    seen: dict[str, Path] = {}
    for entry in sorted(root.iterdir()):
        if not entry.is_dir() or not (entry / ".git").exists():
            continue
        res = git(["rev-parse", "--git-common-dir"], cwd=entry)
        if not res.ok:
            continue
        common = Path(res.out)
        if not common.is_absolute():
            common = entry / common
        key = str(norm(common))
        if key not in seen or (entry / ".git").is_dir():
            seen[key] = entry
    return sorted(seen.values())


def base_branch(repo: Path):
    for name in ("main", "master"):
        if git(["show-ref", "--verify", "--quiet", "refs/heads/" + name], repo).ok:
            return name
    res = git(["symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"], repo)
    if res.ok and "/" in res.out:
        return res.out.split("/", 1)[1]
    return None


def commit_time(repo: Path, rev: str):
    res = git(["log", "-1", "--format=%cI", rev], repo)
    if not res.ok or not res.out:
        return None
    try:
        return datetime.fromisoformat(res.out)
    except ValueError:
        return None


def is_ancestor(repo: Path, rev: str, base: str) -> bool:
    return git(["merge-base", "--is-ancestor", rev, base], repo).ok


def parse_worktrees(repo: Path):
    out = git(["worktree", "list", "--porcelain"], repo).out
    entries = []
    cur: dict = {}
    for line in out.splitlines():
        if not line.strip():
            if cur:
                entries.append(cur)
                cur = {}
            continue
        key, _, val = line.partition(" ")
        if key == "worktree":
            if cur:
                entries.append(cur)
            cur = {"path": val}
        elif key == "HEAD":
            cur["head"] = val
        elif key == "branch":
            cur["branch"] = val
        elif key == "detached":
            cur["detached"] = True
        elif key == "bare":
            cur["bare"] = True
        elif key == "locked":
            cur["locked"] = True
        elif key == "prunable":
            cur["prunable"] = True
    if cur:
        entries.append(cur)
    return entries


def scan(root: Path, idle_days: int):
    worktrees = []
    branches = []
    notes = []
    here = norm(Path.cwd())

    for repo in find_repos(root):
        name = repo.name
        base = base_branch(repo)
        if base is None:
            notes.append(name + ": no main/master branch found, skipped")
            continue
        base_ref = "refs/heads/" + base
        origin_ref = "refs/remotes/origin/" + base
        has_origin = git(["show-ref", "--verify", "--quiet", origin_ref], repo).ok

        if has_origin:
            counts = git(
                ["rev-list", "--left-right", "--count", base_ref + "..." + origin_ref], repo
            )
            if counts.ok:
                _, _, behind = counts.out.partition("\t")
                behind = behind.strip()
                if behind not in ("", "0"):
                    notes.append(
                        "{0}: local {1} is {2} commit(s) behind origin/{1} - pull to catch "
                        "more merged branches".format(name, base, behind)
                    )

        entries = parse_worktrees(repo)
        checked_out = set()

        for i, e in enumerate(entries):
            br = e.get("branch")
            if br:
                checked_out.add(br)
            if i == 0:
                continue  # never touch the main worktree

            path = Path(e["path"])
            head = e.get("head", "")
            exists = path.is_dir()
            dirty = 0
            if exists:
                st = git(["status", "--porcelain"], path)
                dirty = len([ln for ln in st.out.splitlines() if ln.strip()]) if st.ok else 0

            merged_base = is_ancestor(repo, head, base_ref) if head else False
            merged_origin = is_ancestor(repo, head, origin_ref) if (head and has_origin) else False
            external = not is_inside(path, root)
            last = commit_time(repo, head) if head else None
            prunable = bool(e.get("prunable")) or not exists

            if prunable:
                cat, why = "C", "registered path is gone (prunable)"
            elif external:
                cat, why = "C", "lives outside the scan root"
            elif merged_base and dirty == 0:
                cat, why = "A", "merged into base, clean"
            elif merged_base:
                cat, why = "B", "merged into base, {0} uncommitted".format(dirty)
            elif dirty == 0 and last and (NOW - last).days >= idle_days:
                cat, why = "D", "unmerged, clean, idle {0}d".format((NOW - last).days)
            else:
                cat, why = "-", "active"

            wt = Worktree(
                repo=repo,
                repo_name=name,
                path=path,
                exists=exists,
                branch=br.replace("refs/heads/", "") if br else None,
                head=head,
                detached=bool(e.get("detached")),
                locked=bool(e.get("locked")),
                prunable=prunable,
                dirty=dirty,
                last=last,
                merged_base=merged_base,
                merged_origin=merged_origin,
                external=external,
                category=cat,
                reason=why,
            )
            if exists and is_inside(here, path):
                wt.category, wt.reason = "-", "you are standing in it"
            if wt.locked and wt.category != "-":
                wt.reason = wt.reason + " (locked)"
            worktrees.append(wt)

        def collect(ref):
            res = git(
                ["for-each-ref", "--format=%(refname:short)", "refs/heads", "--merged", ref], repo
            )
            return [b for b in res.out.splitlines() if b and b != base] if res.ok else []

        local_merged = set(collect(base_ref))
        origin_merged = set(collect(origin_ref)) if has_origin else set()

        for b in sorted(local_merged | origin_merged):
            if "refs/heads/" + b in checked_out:
                continue
            branches.append(
                Branch(
                    repo=repo,
                    repo_name=name,
                    name=b,
                    last=commit_time(repo, "refs/heads/" + b),
                    merged_base=b in local_merged,
                    merged_origin_only=b not in local_merged,
                )
            )

    return worktrees, branches, notes


# ---------------------------------------------------------------- output


def when(dt):
    return dt.astimezone().strftime("%Y-%m-%d") if dt else "unknown"


def table(rows, headers):
    widths = [len(h) for h in headers]
    for r in rows:
        for i, cell in enumerate(r):
            widths[i] = max(widths[i], len(cell))
    head = "  ".join(h.ljust(widths[i]) for i, h in enumerate(headers)).rstrip()
    rule = "  ".join("-" * widths[i] for i in range(len(headers)))
    body = ["  ".join(c.ljust(widths[i]) for i, c in enumerate(r)).rstrip() for r in rows]
    return "\n".join([head, rule] + body)


CATEGORY_TITLES = {
    "A": "A. Worktrees - merged and clean (safe)",
    "B": "B. Worktrees - merged but DIRTY (needs --force)",
    "C": "C. Worktrees - outside the scan root, or path already gone",
    "D": "D. Worktrees - unmerged, clean, idle",
}


def show_worktrees(items, numbered):
    ordered = []
    n = 0
    for cat in ("A", "B", "C", "D"):
        group = [w for w in items if w.category == cat]
        if not group:
            continue
        print("\n" + CATEGORY_TITLES[cat])
        rows = []
        for w in group:
            n += 1
            ordered.append(w)
            rows.append(
                [
                    (str(n) + ".") if numbered else "",
                    w.repo_name,
                    str(w.path),
                    w.label,
                    when(w.last),
                    w.reason,
                ]
            )
        print(table(rows, ["#", "repo", "worktree", "branch", "last", "why"]))
    return ordered


def show_branches(items, numbered):
    if not items:
        return []
    print("\nE. Local branches fully merged into base (not checked out anywhere)")
    rows = []
    ordered = []
    for i, b in enumerate(items, 1):
        ordered.append(b)
        rows.append(
            [
                (str(i) + ".") if numbered else "",
                b.repo_name,
                b.name,
                when(b.last),
                "origin only (needs -D)" if b.merged_origin_only else "merged locally",
            ]
        )
    print(table(rows, ["#", "repo", "branch", "last", "state"]))
    return ordered


# ---------------------------------------------------------------- selection


def parse_selection(text, count):
    text = text.lstrip("﻿").strip().lower()
    if text in ("", "n", "no", "none", "skip"):
        return []
    if text in ("q", "quit"):
        return None
    if text in ("a", "all"):
        return list(range(count))
    picked = set()
    for chunk in text.replace(" ", ",").split(","):
        if not chunk:
            continue
        if "-" in chunk[1:]:
            lo, _, hi = chunk.partition("-")
            try:
                for v in range(int(lo), int(hi) + 1):
                    if 1 <= v <= count:
                        picked.add(v - 1)
            except ValueError:
                print("  ignored: " + repr(chunk))
        else:
            try:
                v = int(chunk)
            except ValueError:
                print("  ignored: " + repr(chunk))
                continue
            if 1 <= v <= count:
                picked.add(v - 1)
    return sorted(picked)


def ask(prompt, count):
    while True:
        print("\n" + prompt)
        raw = input("  numbers/ranges (e.g. 1-3,7), 'all', blank for none, 'q' to quit: ")
        sel = parse_selection(raw, count)
        if sel is None:
            return None
        return sel


def confirm(prompt):
    return input(prompt + " [y/N]: ").lstrip("﻿").strip().lower() in ("y", "yes")


# ---------------------------------------------------------------- actions


def current_head(path: Path):
    res = git(["rev-parse", "--verify", "--quiet", "HEAD"], path)
    return res.out if res.ok and res.out else None


def checked_out_branches(repo: Path):
    out = git(["worktree", "list", "--porcelain"], repo).out
    return {ln[len("branch refs/heads/"):] for ln in out.splitlines()
            if ln.startswith("branch refs/heads/")}


def remove_worktree(w, force):
    # A merged worktree (A, or B with --force) is removed because it is inside base.
    # Re-check its HEAD now: commits made since the scan would go with the folder.
    # An unmerged worktree (D) was picked by hand knowing that, so it is not re-checked.
    if w.merged_base and w.exists:
        base = base_branch(w.repo)
        head = current_head(w.path)
        if not base or not head or not is_ancestor(w.repo, head, "refs/heads/" + base):
            return False, "HEAD is no longer fully inside main/master; left alone"
    args = ["worktree", "remove"]
    if force:
        args.append("--force")
    args.append(str(w.path))
    res = git(args, w.repo)
    if res.ok:
        return True, "removed"
    if w.prunable or not w.exists:
        if git(["worktree", "prune"], w.repo).ok:
            return True, "pruned (path was gone)"
    return False, res.err.splitlines()[0] if res.err else "git exit " + str(res.code)


def delete_branch(b, allow_force):
    # 'git branch -d' checks against HEAD (or the branch's upstream), not main.
    # When the repo has a feature branch checked out it refuses branches that
    # are in main. So check main ourselves on the branch's current tip, then
    # delete that exact tip: 'update-ref -d <ref> <sha>' refuses if the branch
    # moved after the check, which 'branch -D' would not.
    if b.merged_origin_only and not allow_force:
        return False, "merged into origin only; needs force"
    ref = "refs/heads/" + b.name
    tip = git(["rev-parse", "--verify", "--quiet", ref], b.repo)
    if not tip.ok or not tip.out:
        return False, "branch already gone"
    if b.name in checked_out_branches(b.repo):
        return False, "checked out in a worktree"
    base = base_branch(b.repo)
    if not base:
        return False, "no main/master"
    if b.merged_origin_only:
        target, where = "refs/remotes/origin/" + base, "origin/" + base
    else:
        target, where = "refs/heads/" + base, base
    if not is_ancestor(b.repo, tip.out, target):
        return False, "no longer fully inside " + where
    res = git(["update-ref", "-d", ref, tip.out], b.repo)
    if not res.ok:
        return False, res.err.splitlines()[0] if res.err else "git exit " + str(res.code)
    # 'branch -D' also drops the branch's config section; update-ref does not.
    git(["config", "--remove-section", "branch." + b.name], b.repo)
    return True, "deleted (was " + tip.out[:9] + ")"


# ---------------------------------------------------------------- PowerShell script


PS1_HEAD = r'''<#
  Git cleanup, __DATE__. One script for everything in report.md.

  Default is a DRY RUN: it checks every item and prints what it would do. Nothing changes.
  Add -Apply to really do it:
      .\cleanup.ps1            # dry run
      .\cleanup.ps1 -Apply     # remove

  Safety checks. An item is skipped, not failed, when:
    - the repo folder is missing
    - the worktree folder is missing, or git no longer lists it
    - the worktree has uncommitted or untracked files (never uses --force)
    - the worktree's HEAD is no longer fully inside main
    - the branch no longer exists
    - the branch is checked out in some other worktree
    - a branch is no longer fully inside main (or origin/main for origin-only items),
      re-checked right before deleting. It is deleted by its checked tip
      (update-ref -d), not with -d, because -d compares with whatever branch is
      checked out, not main; if the branch moved after the check, nothing is deleted
  One failure never stops the run. A summary prints at the end.
  To keep an item, delete its line or put # in front of it.
#>
param([switch]$Apply)

$ErrorActionPreference = 'Continue'
$script:counts = @{ done = 0; would = 0; skipped = 0; failed = 0 }

function Invoke-Git {
    param([string]$Repo, [string[]]$GitArgs)
    $out = & git -C $Repo @GitArgs 2>&1 | ForEach-Object { "$_" }
    [pscustomobject]@{ Ok = ($LASTEXITCODE -eq 0); Text = ($out -join ' ').Trim() }
}

function Write-Result {
    param([string]$Kind, [string]$Msg)
    switch ($Kind) {
        'done'    { Write-Host "  DONE    $Msg" -ForegroundColor Green }
        'would'   { Write-Host "  WOULD   $Msg" -ForegroundColor Cyan }
        'skipped' { Write-Host "  SKIP    $Msg" -ForegroundColor Yellow }
        'failed'  { Write-Host "  FAIL    $Msg" -ForegroundColor Red }
    }
    $script:counts[$Kind]++
}

function Get-BaseBranch {
    param([string]$Repo)
    foreach ($b in 'main', 'master') {
        if ((Invoke-Git $Repo @('show-ref', '--verify', '--quiet', "refs/heads/$b")).Ok) { return $b }
    }
    return $null
}

function Get-WorktreeEntries {
    # One object per registered worktree: its path (forward slashes) and checked-out branch.
    param([string]$Repo)
    $entries = @()
    $cur = $null
    foreach ($ln in @(& git -C $Repo worktree list --porcelain 2>$null)) {
        if ($ln -like 'worktree *') {
            if ($cur) { $entries += $cur }
            $cur = [pscustomobject]@{ Path = ($ln.Substring(9) -replace '\\', '/'); Branch = '' }
        } elseif ($cur -and $ln -like 'branch refs/heads/*') {
            $cur.Branch = $ln.Substring(18)
        }
    }
    if ($cur) { $entries += $cur }
    return $entries
}

function Test-BranchCheckedOut {
    # $FreedPath: a worktree this run removes (or, in a dry run, would remove) just
    # before deleting its branch, so it does not count as holding the branch.
    param([string]$Repo, [string]$Branch, [string]$FreedPath = '')
    $freed = $FreedPath -replace '\\', '/'
    foreach ($e in @(Get-WorktreeEntries $Repo)) {
        if ($e.Branch -cne $Branch) { continue }
        if ($freed -and $e.Path -eq $freed) { continue }
        return $true
    }
    return $false
}

function Remove-SafeBranch {
    param([string]$Repo, [string]$Flag, [string]$Branch, [string]$FreedPath = '')
    $label = "$(Split-Path $Repo -Leaf): branch $Branch"
    if (-not (Test-Path -LiteralPath $Repo)) { Write-Result skipped "$label (repo folder missing)"; return }
    $tip = Invoke-Git $Repo @('rev-parse', '--verify', '--quiet', "refs/heads/$Branch")
    if (-not $tip.Ok -or -not $tip.Text) { Write-Result skipped "$label (branch already gone)"; return }
    $sha = $tip.Text
    if (Test-BranchCheckedOut $Repo $Branch $FreedPath) { Write-Result skipped "$label (checked out in a worktree)"; return }

    # 'git branch -d' compares with HEAD (or the branch's upstream), not main, so it
    # refuses merged branches whenever a feature branch is checked out. Check main
    # ourselves (local main for -d, origin/main for -D) on the tip read above, then
    # delete exactly that tip: 'update-ref -d <ref> <sha>' refuses if the branch moved.
    $base = Get-BaseBranch $Repo
    if (-not $base) { Write-Result skipped "$label (no main/master)"; return }
    if ($Flag -ceq '-D') {   # -ceq: PowerShell's -eq ignores case, so '-d' -eq '-D'
        $target = "refs/remotes/origin/$base"; $where = "origin/$base"
    } else {
        $target = "refs/heads/$base"; $where = $base
    }
    $inBase = (Invoke-Git $Repo @('merge-base', '--is-ancestor', $sha, $target)).Ok
    if (-not $inBase) { Write-Result skipped "$label (not fully in $where any more)"; return }

    if (-not $Apply) { Write-Result would "$label (fully in $where)"; return }
    $r = Invoke-Git $Repo @('update-ref', '-d', "refs/heads/$Branch", $sha)
    if (-not $r.Ok) { Write-Result failed "$label : $($r.Text)"; return }
    # 'branch -D' also drops the branch's config section; update-ref does not.
    $null = Invoke-Git $Repo @('config', '--remove-section', "branch.$Branch")
    Write-Result done $label
}

function Remove-SafeWorktree {
    param([string]$Repo, [string]$Path, [string]$Branch)
    $label = "$(Split-Path $Repo -Leaf): worktree $Path"
    if (-not (Test-Path -LiteralPath $Repo)) { Write-Result skipped "$label (repo folder missing)"; return }
    if (-not (Test-Path -LiteralPath $Path)) { Write-Result skipped "$label (folder not here)"; return }
    $want = $Path -replace '\\', '/'
    if (-not (@(Get-WorktreeEntries $Repo) | Where-Object { $_.Path -eq $want })) {
        Write-Result skipped "$label (git does not list it as a worktree)"; return
    }
    $status = Invoke-Git $Path @('status', '--porcelain')
    if (-not $status.Ok) { Write-Result skipped "$label (could not read status: $($status.Text))"; return }
    if ($status.Text) { Write-Result skipped "$label (has uncommitted or untracked files)"; return }
    # Commits made since the scan would go with the folder, so re-check HEAD is in main.
    $base = Get-BaseBranch $Repo
    if (-not $base) { Write-Result skipped "$label (no main/master)"; return }
    $head = Invoke-Git $Path @('rev-parse', '--verify', '--quiet', 'HEAD')
    if (-not $head.Ok -or -not $head.Text) { Write-Result skipped "$label (could not read HEAD)"; return }
    if (-not (Invoke-Git $Repo @('merge-base', '--is-ancestor', $head.Text, "refs/heads/$base")).Ok) {
        Write-Result skipped "$label (HEAD not fully in $base any more)"; return
    }

    if (-not $Apply) {
        Write-Result would "$label (worktree remove)"
    } else {
        $r = Invoke-Git $Repo @('worktree', 'remove', $Path)
        if ($r.Ok) { Write-Result done $label } else { Write-Result failed "$label : $($r.Text)"; return }
    }
    if ($Branch) { Remove-SafeBranch $Repo '-d' $Branch $Path }
}

function Invoke-SafePrune {
    param([string]$Repo)
    $label = "$(Split-Path $Repo -Leaf): prune records of missing worktree folders"
    if (-not (Test-Path -LiteralPath $Repo)) { Write-Result skipped "$label (repo folder missing)"; return }
    if (-not $Apply) {
        $r = Invoke-Git $Repo @('worktree', 'prune', '--dry-run', '--verbose')
        if (-not $r.Ok) { Write-Result failed "$label : $($r.Text)"; return }
        if ($r.Text) { Write-Result would "$label ($($r.Text))" } else { Write-Result skipped "$label (nothing to prune)" }
        return
    }
    $r = Invoke-Git $Repo @('worktree', 'prune', '--verbose')
    if ($r.Ok) { Write-Result done "$label $($r.Text)" } else { Write-Result failed "$label : $($r.Text)" }
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Write-Host 'git not found on PATH.' -ForegroundColor Red; exit 1 }
if ($Apply) { Write-Host 'APPLY mode: removing for real.' -ForegroundColor Magenta }
else        { Write-Host 'DRY RUN: nothing will change. Re-run with -Apply to remove.' -ForegroundColor Magenta }

'''

PS1_FOOT = r'''
$c = $script:counts
Write-Host ''
if ($Apply) { Write-Host ("Done: {0} removed, {1} skipped, {2} failed." -f $c.done, $c.skipped, $c.failed) }
else        { Write-Host ("Dry run: {0} would be removed, {1} skipped, {2} failed. Nothing changed." -f $c.would, $c.skipped, $c.failed) }
'''


def ps_quote(s) -> str:
    """Single-quoted PowerShell literal. Only ' needs escaping (as '')."""
    return "'" + str(s).replace("'", "''") + "'"


def fwd(p) -> str:
    return str(p).replace("\\", "/")


def write_ps1(dest: Path, worktrees, branches):
    """Write a PowerShell 5.1 script that removes the safe set: category A worktrees
    (and their branches), git records of worktree folders that are gone, and every
    merged branch. Dry run by default; -Apply removes. Every item is re-checked at
    run time and skipped, not failed, if it changed since the scan."""
    lines = [PS1_HEAD.replace("__DATE__", NOW.astimezone().strftime("%Y-%m-%d")),
             'Write-Host "`nA. Worktrees merged and clean (folder, then its branch)"']
    for w in worktrees:
        if w.category == "A":
            lines.append("Remove-SafeWorktree {0} {1} {2}".format(
                ps_quote(fwd(w.repo)), ps_quote(fwd(w.path)), ps_quote(w.branch or "")))
    lines.append("")
    lines.append('Write-Host "`nC. Prune git records of worktree folders that are gone"')
    seen = []
    for w in worktrees:
        if w.prunable and w.repo not in seen:
            seen.append(w.repo)
            lines.append("Invoke-SafePrune " + ps_quote(fwd(w.repo)))
    lines.append("")
    lines.append('Write-Host "`nE. Local branches merged into main/master '
                 '(-d = merged locally, -D = merged into origin only)"')
    for b in branches:
        lines.append("Remove-SafeBranch {0} {1} {2}".format(
            ps_quote(fwd(b.repo)), ps_quote("-D" if b.merged_origin_only else "-d"),
            ps_quote(b.name)))
    lines.append("")
    lines.append(PS1_FOOT)
    text = "\n".join(lines) + "\n"
    dest.parent.mkdir(parents=True, exist_ok=True)
    # UTF-8 with a BOM + CRLF. Windows PowerShell 5.1 reads a BOM-less file in the ANSI
    # codepage, and ASCII would turn a path like C:/repos/cafe-with-accent into '?'.
    with open(dest, "w", encoding="utf-8-sig", newline="\r\n") as fh:
        fh.write(text)
    return sum(1 for ln in lines if ln.startswith(("Remove-Safe", "Invoke-SafePrune")))


# ---------------------------------------------------------------- main


def main():
    ap = argparse.ArgumentParser(
        description="Scan git repos for stale worktrees and merged branches, then clean them up.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT,
                    help="folder of repos (default: %(default)s)")
    ap.add_argument("--idle-days", type=int, default=7,
                    help="days without a commit before a clean unmerged worktree counts as idle "
                         "(default: %(default)s)")
    ap.add_argument("--apply", action="store_true",
                    help="actually remove things (otherwise report only)")
    ap.add_argument("--yes", action="store_true",
                    help="with --apply: no prompts, remove only category A worktrees and "
                         "locally-merged branches")
    ap.add_argument("--force", action="store_true",
                    help="allow removing worktrees with uncommitted changes, and -D for "
                         "upstream-only merged branches")
    ap.add_argument("--no-branches", action="store_true", help="skip the branch section")
    ap.add_argument("--ps1", type=Path, metavar="FILE",
                    help="also write a safe PowerShell cleanup script (dry run unless run "
                         "with -Apply) for category A, prunable records and merged branches")
    args = ap.parse_args()

    root = args.root.expanduser().resolve()
    if not root.is_dir():
        print("error: root not found: " + str(root), file=sys.stderr)
        return 2
    if not git(["--version"]).ok:
        print("error: git is not on PATH", file=sys.stderr)
        return 2

    print("Scanning " + str(root) + " ...")
    worktrees, branches, notes = scan(root, args.idle_days)

    candidates = [w for w in worktrees if w.category in ("A", "B", "C", "D")]
    if not candidates and not branches:
        print("\nNothing to clean up. No stale worktrees, no merged branches.")
        for n in notes:
            print("note: " + n)
        return 0

    wt_list = show_worktrees(candidates, numbered=args.apply)
    br_list = [] if args.no_branches else show_branches(branches, numbered=args.apply)

    if notes:
        print("\nNotes")
        for n in notes:
            print("  - " + n)

    print(
        "\nTotals: {0} worktree candidate(s), {1} merged branch(es), {2} active worktree(s) "
        "left alone.".format(len(wt_list), len(br_list), len(worktrees) - len(candidates))
    )

    if args.ps1:
        n = write_ps1(args.ps1, worktrees, [] if args.no_branches else branches)
        print("\nWrote {0} ({1} item(s)). Dry run: run it as is. Remove: add -Apply.".format(
            args.ps1, n))

    if not args.apply:
        print("\nReport only. Re-run with --apply to remove things.")
        return 0

    # ---- worktrees
    if args.yes:
        chosen_wt = [w for w in wt_list if w.category == "A"]
        if chosen_wt:
            print("\n--yes: removing {0} category A worktree(s).".format(len(chosen_wt)))
    else:
        sel = ask("Which worktrees should go?", len(wt_list)) if wt_list else []
        if sel is None:
            print("Quit. Nothing changed.")
            return 0
        chosen_wt = [wt_list[i] for i in sel]

    use_force = args.force
    needs_force = [w for w in chosen_wt if w.dirty > 0 or not w.exists]
    if needs_force and not use_force:
        print("\n{0} selected worktree(s) need --force:".format(len(needs_force)))
        for w in needs_force:
            detail = "{0} uncommitted file(s)".format(w.dirty) if w.dirty else "path missing"
            print("  {0}: {1}  ({2})".format(w.repo_name, w.path, detail))
        if args.yes:
            print("Skipping them. Pass --force to discard their changes.")
            chosen_wt = [w for w in chosen_wt if w.dirty == 0 and w.exists]
        else:
            use_force = confirm("Force-remove them (uncommitted changes are lost)?")
            if not use_force:
                chosen_wt = [w for w in chosen_wt if w.dirty == 0 and w.exists]

    if chosen_wt and not args.yes:
        print("\nAbout to remove {0} worktree(s).".format(len(chosen_wt)))
        if not confirm("Proceed?"):
            chosen_wt = []

    removed = 0
    for w in chosen_wt:
        ok, msg = remove_worktree(w, use_force)
        print("  [{0}] {1}: {2} -> {3}".format("ok  " if ok else "FAIL", w.repo_name, w.path, msg))
        removed += 1 if ok else 0
    if chosen_wt:
        print("Removed {0} of {1} worktree(s).".format(removed, len(chosen_wt)))

    if args.no_branches:
        return 0

    # ---- branches (rescan first: freeing a worktree frees its branch)
    if removed:
        print("\nRescanning branches after worktree removal ...")
        _, branches, _ = scan(root, args.idle_days)
        br_list = show_branches(branches, numbered=True)

    if not br_list:
        return 0

    if args.yes:
        chosen_br = [b for b in br_list if not b.merged_origin_only]
        if chosen_br:
            print("\n--yes: deleting {0} locally-merged branch(es).".format(len(chosen_br)))
    else:
        sel = ask("Which branches should go?", len(br_list))
        if sel is None:
            print("Quit. Worktree changes above already applied.")
            return 0
        chosen_br = [br_list[i] for i in sel]

    allow_force = args.force
    upstream_only = [b for b in chosen_br if b.merged_origin_only]
    if upstream_only and not allow_force:
        print(
            "\n{0} selected branch(es) are merged upstream but not into your local base, so "
            "'git branch -d' will refuse them.".format(len(upstream_only))
        )
        if args.yes:
            chosen_br = [b for b in chosen_br if not b.merged_origin_only]
        else:
            allow_force = confirm("Force-delete them with -D?")
            if not allow_force:
                chosen_br = [b for b in chosen_br if not b.merged_origin_only]

    if chosen_br and not args.yes:
        print("\nAbout to delete {0} branch(es).".format(len(chosen_br)))
        if not confirm("Proceed?"):
            return 0

    deleted = 0
    for b in chosen_br:
        ok, msg = delete_branch(b, allow_force)
        print("  [{0}] {1}: {2} -> {3}".format("ok  " if ok else "FAIL", b.repo_name, b.name, msg))
        deleted += 1 if ok else 0
    if chosen_br:
        print("Deleted {0} of {1} branch(es).".format(deleted, len(chosen_br)))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nInterrupted. Nothing further changed.")
        sys.exit(130)
