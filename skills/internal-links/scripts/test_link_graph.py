"""Run from this folder: python -m unittest test_link_graph.py"""
import datetime as dt
import json
import os
import tempfile
import unittest
from unittest import mock

import link_graph as lg

TARGET = [{"url": "/calc/", "phrases": ["pace calculator"]}]


class LinkGraph(unittest.TestCase):
    def site(self, pages, **extra):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for url, body in pages.items():
            folder = os.path.join(tmp.name, "out", url.strip("/"))
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
                f.write(f"<body><nav><a href=/calc/>Menu</a></nav><main>{body}</main></body>")
        path = os.path.join(tmp.name, "config.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"site": "https://x.test", "html": os.path.join(tmp.name, "out"),
                       "content": "main", "ignore": ["aside"], **extra}, f)
        self.tmp = tmp.name
        return lg.load_config(path)

    def found(self, body, **kw):
        cfg = self.site({"/calc/": "<p>Calc", "/a/": body})
        return [c["anchor"] for c in lg.audit(cfg, TARGET, **kw)["candidates"]]

    def test_finds_an_unlinked_phrase_after_the_opening(self):
        self.assertEqual(self.found("<p>Intro.<p>Use a pace-calculator now."), ["pace-calculator"])

    def test_skips_opening_headings_ignored_parts_and_other_links(self):
        self.assertEqual(self.found("<p>A pace calculator.<p>Other."), [])
        self.assertEqual(self.found("<p>Intro.<h2>Pace calculator</h2><p>Other."), [])
        self.assertEqual(self.found("<p>Intro.<aside><p>pace calculator</p></aside><p>Other."), [])
        self.assertEqual(self.found("<p>Intro.<p>A <a href=/a/x>pace calculator</a>."), [])

    def test_skips_a_page_that_already_links_there(self):
        page = "<p>Intro.<p>Our <a href=/calc/>tool</a>.<p>pace calculator"
        cfg = self.site({"/calc/": "<p>Calc", "/a/": page})
        r = lg.audit(cfg, TARGET)
        self.assertEqual((r["targets"][0]["inTextLinksIn"], r["candidates"]), (1, []))

    def test_a_menu_link_does_not_count_as_linked(self):
        cfg = self.site({"/calc/": "", "/a/": "<p>Intro.<p>Other."})
        r = lg.audit(cfg, TARGET)
        self.assertEqual((r["targets"][0]["inTextLinksIn"], r["noInTextLinks"]), (0, ["/calc/"]))

    def test_whole_words_only(self):
        self.assertEqual(self.found("<p>Intro.<p>A space calculator."), [])

    def test_same_text_to_two_pages_folds_articles_and_plurals(self):
        cfg = self.site({"/calc/": "", "/b/": "", "/a/": "<p><a href=/calc/>A VDOT calculator</a>",
                         "/c/": "<p><a href=/b/>VDOT calculators</a>"})
        [clash] = lg.audit(cfg)["sameTextDifferentPages"]
        self.assertEqual(clash["targets"], {"/calc/": ["/a/"], "/b/": ["/c/"]})

    def test_bad_links_and_orphans(self):
        cfg = self.site({"/calc/": "", "/a/": "<p><a href=/calc>c</a> <a href=/gone/>g</a>"
                                 "<a href=/cdn-cgi/l/email-protection>mail</a>"})
        r = lg.audit(cfg)
        self.assertEqual({(b["kind"], b["href"]) for b in r["badLinks"]},
                         {("wrong-form", "/calc"), ("no-page", "/gone/")})
        self.assertEqual(r["orphans"], ["/a/"])

    def test_cool_off_covers_sources_and_targets(self):
        cfg = self.site({"/calc/": "", "/a/": "<p>Intro.<p>pace calculator", "/b/": ""})
        log = os.path.join(self.tmp, "log.csv")
        for source, target, days, expected in (("/a/", "/b/", 5, 0), ("/b/", "/calc/", 5, 0),
                                                ("/a/", "/calc/", 28, 1)):
            with open(log, "w", encoding="utf-8") as f:
                f.write(f"date,change,source,anchor,target,old_target,query,position,impressions\n"
                        f"2026-01-01,add,{source},x,{target},,,,\n")
            today = dt.date(2026, 1, 1) + dt.timedelta(days)
            self.assertEqual(len(lg.audit(cfg, TARGET, log, today)["candidates"]), expected)

    def test_cool_off_covers_the_page_that_lost_a_link(self):
        log = os.path.join(tempfile.mkdtemp(), "log.csv")
        self.addCleanup(lambda: (os.remove(log), os.rmdir(os.path.dirname(log))))
        with open(log, "w", encoding="utf-8") as f:
            f.write("date,change,source,anchor,target,old_target\n2026-01-01,fix,/x/,x,/y/,/calc/\n")
        self.assertEqual(self.found("<p>Intro.<p>pace calculator", log=log, today=dt.date(2026, 1, 5)), [])

    def test_skips_a_paragraph_wrapped_in_a_link(self):
        self.assertEqual(self.found("<p>Intro.</p><a href=/a/x><p>pace calculator</p></a>"), [])
        self.assertEqual(self.found("<p>Intro.</p><a href=/a/x><p>x</p></a><p>pace calculator</p>"),
                         ["pace calculator"])

    def test_skips_ignored_inline_text_without_joining_its_neighbours(self):
        for body in ("<cite>pace calculator</cite>", "pace <cite>x</cite> calculator"):
            cfg = self.site({"/calc/": "", "/a/": f"<p>Intro.<p>{body}</p>"}, ignore=["cite"])
            self.assertEqual(lg.audit(cfg, TARGET)["candidates"], [])

    def test_findings_stay_in_scope_but_links_from_outside_count(self):
        links = "<p><a href=/gone/>g</a> <a href=/calc/>here</a> <a href=/{}/>pace tool</a>"
        cfg = self.site({"/calc/": "", "/in/": links.format("calc"), "/legal/": links.format("in")},
                        include=["/calc/", "/in/"])
        r = lg.audit(cfg)
        self.assertEqual([b["source"] for b in r["badLinks"]], ["/in/"])
        self.assertEqual([v["source"] for v in r["vagueText"]], ["/in/"])
        self.assertEqual((r["sameTextDifferentPages"], r["orphans"]), ([], []))

    def test_encoded_and_plain_paths_are_the_same_page(self):
        pages = {"https://x.test/s.xml": "<loc>https://x.test/caf%C3%A9/</loc><loc>https://x.test/a/</loc>",
                 "https://x.test/caf%C3%A9/": "<main></main>",
                 "https://x.test/a/": "<main><p><a href=/caf%C3%A9/>c</a></main>"}
        cfg = {**self.site({"/a/": ""}), "html": None, "sitemap": "https://x.test/s.xml"}
        with mock.patch.object(lg, "fetch", pages.__getitem__):
            r = lg.audit(cfg, [{"url": "/caf%C3%A9/", "phrases": ["x"]}])
        self.assertEqual((r["badLinks"], r["targets"][0]["inTextLinksIn"]), ([], 1))

    def test_a_host_that_drops_the_html_extension(self):
        cfg = self.site({"/a/": "<p><a href=/help/x>X</a> <a href=/help/x.html>X</a>"}, dropHtmlExtension=True)
        os.makedirs(os.path.join(self.tmp, "out", "help"))
        with open(os.path.join(self.tmp, "out", "help", "x.html"), "w", encoding="utf-8") as f:
            f.write("<main><p>X</main>")
        bad = {(b["kind"], b["href"], b["page"]) for b in lg.audit(cfg)["badLinks"] if b["href"] != "/calc/"}
        self.assertEqual(bad, {("wrong-form", "/help/x.html", "/help/x")})
        cfg["dropHtmlExtension"] = False
        bad = {(b["kind"], b["href"], b["page"]) for b in lg.audit(cfg)["badLinks"] if b["href"] != "/calc/"}
        self.assertEqual(bad, {("wrong-form", "/help/x", "/help/x.html")})

    def test_a_typo_in_the_config_stops_the_run(self):
        with self.assertRaises(SystemExit):
            self.site({"/a/": ""}, limits={"newLinksPerPgae": 1})


if __name__ == "__main__":
    unittest.main()
