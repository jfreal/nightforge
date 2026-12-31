"""Run from this folder: python -m unittest test_sweep.py"""
import json
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

import sweep

NOW = datetime(2026, 12, 29, 12, tzinfo=timezone.utc)
HEAD, OLD = "a" * 40, "b" * 40
CFG = {"oversizeFiles": 300, "barrenBackoffMax": 3}
# The layout CodeRabbit used in December 2026: no "Actionable comments posted" line at all.
LAYOUT = ("<!-- coderabbit-ai-generated:v1 -->\n\n<!-- actionable-findings-layout:v1 -->\n\n## Review comments\n"
          "<li>One<!-- actionable-inline:77030d --></li><li>Two<!-- actionable-inline:88030d --></li>")


def ago(minutes):
    return NOW - timedelta(minutes=minutes)


def review(body, sha=HEAD, at=None):
    return {"user": {"login": sweep.BOT}, "body": body, "commit_id": sha, "submitted_at": sweep.iso(at or ago(300))}


def classify(reviews=(), comments=(), labels=()):
    def one(args):
        return {"head": {"sha": HEAD}, "created_at": sweep.iso(ago(900)), "state": "open",
                "labels": [{"name": n} for n in labels]}

    def many(args):
        return list(reviews) if args[0].endswith("/reviews") else list(comments)

    with mock.patch.object(sweep, "gh_json", one), mock.patch.object(sweep, "gh_paginated", many):
        return sweep.classify("o/r", 1, "@coderabbitai full review")


def summary(sha, edited):
    """The summary comment of a clean review of `sha`, last edited at `edited`."""
    return {"user": {"login": sweep.BOT}, "created_at": sweep.iso(ago(900)), "updated_at": sweep.iso(edited),
            "body": f"{sweep.RECENT_START} {sha} {sweep.RECENT_END}"}


def finished(at):
    return [{"app": {"slug": "coderabbitai"}, "conclusion": "success", "completed_at": sweep.iso(at)}]


def rank(pr, ledger=None, checks=()):
    """`checks`: the check runs GitHub answers with, one to a page. None: it can't be read."""
    ledger = {"fired": []} if ledger is None else ledger

    def check_runs(args):
        if checks is None:
            raise sweep.GhError("nope")
        pages = [json.dumps({"total_count": len(checks), "check_runs": [c]}) for c in checks]
        pages = pages or ['{"total_count": 0, "check_runs": []}']
        return "".join(pages if "--paginate" in args else pages[:1])
    with mock.patch.object(sweep, "gh_raw", check_runs):
        sweep.note_reviewed(ledger, [pr])
    with mock.patch.object(sweep, "commit_date", lambda *a: ago(600)):
        return sweep.rank_candidates([pr], ledger, CFG, timedelta(minutes=90), timedelta(minutes=120), NOW)


class Passes(unittest.TestCase):
    def test_every_layout_coderabbit_has_used_is_a_review(self):
        for body in (LAYOUT, "**Actionable comments posted: 3**\n",
                     "<!-- coderabbit-ai-generated:v1 -->\n\n**Actionable comments posted: 3**",
                     "> [!CAUTION]\n> Outside diff range comments (1)"):
            pr = classify([review(body)])
            self.assertEqual(pr.tier, "current", body[:60])

    def test_a_thread_reply_is_not_a_review(self):
        self.assertEqual(classify([review(""), review(" \n")]).tier, "never")

    def test_findings_are_counted_in_both_layouts(self):
        self.assertEqual(sweep.findings_of(LAYOUT), 2)
        self.assertEqual(sweep.findings_of("**Actionable comments posted: 7**"), 7)
        self.assertIsNone(sweep.findings_of("Outside diff range comments"))

    def test_a_fire_answered_in_the_new_layout_is_scored_reviewed(self):
        pr = classify([review(LAYOUT)])
        self.assertEqual(sweep.evaluate_outcome(pr, {}, HEAD)[0::3], ("reviewed", 2))


class Once(unittest.TestCase):
    def setUp(self):
        patch = mock.patch.object(sweep, "PRIORITY_LABELS", {"coderabbit-priority"})
        patch.start()
        self.addCleanup(patch.stop)

    def labelled(self, pr, at):
        pr.label_at = at
        return pr

    def test_never_reviewed_is_a_candidate(self):
        self.assertEqual(len(rank(classify())[0]), 1)

    def test_a_push_after_the_review_earns_no_other(self):
        pr = classify([review(LAYOUT, OLD)])
        self.assertEqual(pr.tier, "stale")
        self.assertEqual(rank(pr), ([], [(pr, sweep.REVIEWED_ONCE)]))

    def test_a_clean_review_is_remembered_after_its_comment_is_overwritten(self):
        summary = {"user": {"login": sweep.BOT}, "created_at": sweep.iso(ago(500)), "updated_at": sweep.iso(ago(400)),
                   "body": f"{sweep.RECENT_START} {HEAD} {sweep.RECENT_END}"}
        ledger = {"fired": []}
        self.assertEqual(classify(comments=[summary]).tier, "current")
        rank(classify(comments=[summary]), ledger)
        after_push = classify(comments=[{**summary, "body": "skip review by coderabbit.ai"}])
        self.assertEqual(after_push.tier, "never")
        self.assertEqual(rank(after_push, ledger)[0], [])

    def test_a_label_added_after_the_review_asks_for_one_more(self):
        pr = self.labelled(classify([review(LAYOUT, OLD)], labels=["CodeRabbit-Priority"]), ago(100))
        self.assertEqual(rank(pr)[0], [pr])

    def test_a_label_left_on_does_not_ask_again(self):
        pr = self.labelled(classify([review(LAYOUT, OLD, ago(200))], labels=["coderabbit-priority"]), ago(250))
        self.assertEqual(rank(pr)[0], [])

    def test_a_clean_review_bought_by_a_label_settles_it(self):
        # The re-review found nothing, so there is no newer review object: only the fire says so.
        ledger = {"fired": [{"repo": "o/r", "pr": 1, "at": sweep.iso(ago(95)), "outcome": "reviewed"}]}
        pr = self.labelled(classify([review(LAYOUT, OLD)], labels=["coderabbit-priority"]), ago(100))
        self.assertEqual(rank(pr, ledger)[0], [])

    def test_a_clean_review_newer_than_a_visible_one_settles_the_label(self):
        # Requested by hand, so no fire records it: the ledger must take the clean review's time.
        old = review(LAYOUT, OLD, ago(400))
        clean = {"user": {"login": sweep.BOT}, "created_at": sweep.iso(ago(500)), "updated_at": sweep.iso(ago(200)),
                 "body": f"{sweep.RECENT_START} {HEAD} {sweep.RECENT_END}"}
        ledger = {"fired": []}
        # The ledger already knew the first review.
        rank(classify([old]), ledger)
        rank(classify([old], [clean], ["coderabbit-priority"]), ledger)
        after_push = self.labelled(classify([old], labels=["coderabbit-priority"]), ago(300))
        self.assertEqual(after_push.tier, "stale")
        self.assertEqual(rank(after_push, ledger)[0], [])

    def test_a_label_waits_for_a_commit_the_review_did_not_cover(self):
        pr = self.labelled(classify([review(LAYOUT, HEAD)], labels=["coderabbit-priority"]), ago(100))
        self.assertEqual(rank(pr), ([], []))

    def test_a_label_never_repeats_a_commit_whose_clean_review_was_overwritten(self):
        clean = {"user": {"login": sweep.BOT}, "created_at": sweep.iso(ago(500)), "updated_at": sweep.iso(ago(400)),
                 "body": f"{sweep.RECENT_START} {HEAD} {sweep.RECENT_END}"}
        # With and without an older review object that is still visible.
        for old in ([], [review(LAYOUT, OLD, ago(450))]):
            ledger = {"fired": []}
            rank(classify(old, [clean]), ledger)
            gone = classify(old, [{**clean, "body": "skip review by coderabbit.ai"}], ["coderabbit-priority"])
            self.assertNotEqual(gone.tier, "current")
            self.assertEqual(rank(self.labelled(gone, ago(100)), ledger)[0], [])
            self.assertIn(HEAD, ledger["reviewed"]["o/r#1"])

    def test_an_edited_summary_does_not_date_the_clean_review_after_the_label(self):
        # Reviewed clean 400 min ago, labelled 300 ago, summary comment edited 200 ago by a push.
        edited = {"user": {"login": sweep.BOT}, "created_at": sweep.iso(ago(500)), "updated_at": sweep.iso(ago(200)),
                  "body": f"{sweep.RECENT_START} {OLD} {sweep.RECENT_END}"}
        checks = [{"app": {"slug": "coderabbitai"}, "conclusion": c, "completed_at": sweep.iso(at)}
                  for c, at in (("skipped", ago(200)), ("success", ago(400)))]
        checks.append({"app": {"slug": "github-actions"}, "conclusion": "success", "completed_at": sweep.iso(ago(100))})
        for label_at, asks in ((ago(300), True), (ago(450), False)):
            pr = self.labelled(classify(comments=[edited], labels=["coderabbit-priority"]), label_at)
            self.assertEqual(bool(rank(pr, checks=checks)[0]), asks)

    def test_a_remembered_review_ranks_behind_a_never_reviewed_pr(self):
        seen, new = (self.labelled(classify(labels=["coderabbit-priority"]), ago(100)) for _ in range(2))
        new.key, new.number, new.created_at = "o/r#2", 2, ago(600)      # younger than `seen`
        ledger = {"fired": [], "reviewed": {seen.key: {OLD: sweep.iso(ago(400))}}}
        with mock.patch.object(sweep, "commit_date", lambda *a: ago(600)):
            got = sweep.rank_candidates([seen, new], ledger, CFG, timedelta(minutes=90), timedelta(minutes=120), NOW)
        self.assertEqual(got[0], [new, seen])

    def test_a_review_the_sweep_bought_counts_with_no_trace_left_on_github(self):
        ledger = {"fired": [{"repo": "o/r", "pr": 1, "at": sweep.iso(ago(200)), "outcome": "reviewed"}]}
        self.assertEqual(rank(classify(), ledger)[0], [])

    def test_a_lost_fire_does_not_use_up_the_label(self):
        ledger = {"fired": [{"repo": "o/r", "pr": 1, "at": sweep.iso(ago(95)), "outcome": "throttled"}]}
        pr = self.labelled(classify([review(LAYOUT, OLD)], labels=["coderabbit-priority"]), ago(100))
        self.assertEqual(rank(pr, ledger)[0], [pr])

    def test_the_label_time_is_the_last_time_it_was_added(self):
        pr = classify(labels=["coderabbit-priority"])
        events = [{"event": "labeled", "label": {"name": n}, "created_at": sweep.iso(at)}
                  for n, at in (("coderabbit-priority", ago(50)), ("coderabbit-priority", ago(20)), ("bug", ago(5)))]
        with mock.patch.object(sweep, "gh_paginated", lambda args: events):
            self.assertEqual(sweep.label_added_at(pr), ago(20))

    def test_a_label_taken_off_again_asks_for_nothing(self):
        pr = classify([review(LAYOUT, OLD, ago(200))], labels=["coderabbit-priority"])
        events = [{"event": "labeled", "label": {"name": n}, "created_at": sweep.iso(at)}
                  for n, at in (("coderabbit-priority", ago(250)), ("urgent", ago(100)))]
        with mock.patch.object(sweep, "PRIORITY_LABELS", {"coderabbit-priority", "urgent"}), \
                mock.patch.object(sweep, "gh_paginated", lambda args: events):
            self.assertEqual(rank(pr)[0], [])

    def test_unreadable_label_history_asks_for_nothing(self):
        pr = classify([review(LAYOUT, OLD)], labels=["coderabbit-priority"])

        def fail(args):
            raise sweep.GhError("nope")
        with mock.patch.object(sweep, "gh_paginated", fail):
            # Held, and said so: not "already reviewed", which reads as if the label was answered.
            self.assertEqual(rank(pr), ([], [(pr, sweep.LABEL_UNREAD)]))

    def test_a_label_never_repeats_an_earlier_commit_the_branch_went_back_to(self):
        ledger, label = {"fired": []}, ["coderabbit-priority"]
        rank(classify(comments=[summary(HEAD, ago(500))]), ledger, finished(ago(500)))
        rank(classify(comments=[summary(OLD, ago(300))]), ledger, finished(ago(300)))
        back = self.labelled(classify(labels=label), ago(100))
        self.assertEqual(back.tier, "never")
        self.assertEqual(rank(back, ledger), ([], [(back, sweep.REVIEWED_ONCE)]))

    def test_an_unread_review_time_holds_the_label_until_it_can_be_read(self):
        # Reviewed clean 400 min ago, labelled 300 ago, summary edited 200 ago.
        ledger = {"fired": []}

        def pr(comments):
            return self.labelled(classify(comments=comments, labels=["coderabbit-priority"]), ago(300))
        first = pr([summary(OLD, ago(200))])
        self.assertEqual(rank(first, ledger, None), ([], [(first, sweep.REVIEW_UNDATED)]))
        # GitHub answers again, by when a push has overwritten the summary.
        later = pr([])
        self.assertEqual(rank(later, ledger, finished(ago(400)))[0], [later])

    def test_a_clean_review_hidden_by_an_older_review_object_still_answers_the_label(self):
        ledger, old, middle = {"fired": []}, review(LAYOUT, OLD, ago(500)), "c" * 40
        rank(classify([old]), ledger)
        pr = self.labelled(classify([old], [summary(middle, ago(200))], ["coderabbit-priority"]), ago(400))
        self.assertEqual(rank(pr, ledger, finished(ago(300))), ([], [(pr, sweep.REVIEWED_ONCE)]))
        # A label added after that clean review does ask.
        pr = self.labelled(classify([old], [summary(middle, ago(200))], ["coderabbit-priority"]), ago(250))
        self.assertEqual(rank(pr, ledger)[0], [pr])


if __name__ == "__main__":
    unittest.main()
