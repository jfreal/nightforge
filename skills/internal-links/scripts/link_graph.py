"""Measure a site's internal links and find phrases that could carry a new one.

Reads the rendered HTML (a build folder, or the live pages in a sitemap), so it sees what a
crawler sees whatever the site is built with. Changes nothing. Python 3.9+, no packages.

  python link_graph.py --config .claude/internal-links/config.json [--targets targets.json]
                       [--log .claude/internal-links/log.csv] [--today YYYY-MM-DD]
                       [--out report.json]

targets.json: [{"url": "/articles/x/", "phrases": ["run walk method"], "query": "...",
                "position": 8.2, "impressions": 900}]

"In text" means inside the config's `content` element, outside its `ignore` elements and
outside headings. Menus, footers and card grids are counted apart, because they say little about
what a page is about.
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urljoin, urlsplit

VOID = set("area base br col embed hr img input link meta source track wbr".split())
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
BLOCKS = HEADINGS | set("p li td th dt dd blockquote div section article aside ul ol table tr "
                        "main figure figcaption header footer nav pre form".split())
SKIP_TEXT = {"script", "style", "template", "noscript", "svg", "code", "pre", "button"}
IMPLIED_END = {"p": {"p"}, "li": {"li", "p"}, "td": {"td", "th", "p"}, "th": {"td", "th", "p"},
               "tr": {"tr", "td", "th", "p"}, "dt": {"dt", "dd", "p"}, "dd": {"dt", "dd", "p"}}
CONTAINERS = {"ul", "ol", "table", "dl", "div", "section", "article", "blockquote", "aside", "main"}
FIELDS = {"site", "build", "html", "sitemap", "content", "ignore", "include", "exclude", "limits",
          "openseo", "rules", "dropHtmlExtension"}
LIMITS = {"newLinksPerPage": 3, "newLinksPerRun": 15, "relatedListSize": 6, "coolOffDays": 28}
VAGUE = {"here", "click here", "read more", "learn more", "more", "this", "this article", "link",
         "this page", "this post"}
LOOK = 60
GAP = " \u2026 "  # stands in for ignored text, so the words either side don't read as one phrase


def matches(selector, tag, attrs):
    """`tag`, `.class`, `#id` or `tag.class`. Anything richer is refused by load_config."""
    name, mark, rest = re.match(r"([\w-]*)([.#]?)([\w-]*)$", selector).groups()
    if name and name != tag:
        return False
    if mark == ".":
        return rest in (attrs.get("class") or "").split()
    return not mark or attrs.get("id") == rest


class Page(HTMLParser):
    """Links and text blocks of one page. A block is (is_heading, text, link spans)."""

    def __init__(self, content, ignore):
        super().__init__(convert_charrefs=True)
        self.content, self.ignore = content, ignore
        self.stack = []  # (tag, opens content, opens ignored)
        self.links, self.blocks = [], []
        self.noindex = self.has_content = False
        self.text, self.spans, self.link = "", [], None

    def inside(self):
        return any(s[1] for s in self.stack) and not any(s[2] for s in self.stack)

    def flush(self):
        if self.link:  # a link can wrap whole blocks
            self.spans.append((self.link["at"], len(self.text)))
            self.link["at"] = 0
        if self.text.strip(GAP) and self.inside():
            self.blocks.append((any(s[0] in HEADINGS for s in self.stack), self.text, self.spans))
        self.text, self.spans = "", []

    def pop_to(self, index):
        self.flush()
        del self.stack[index:]

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "meta" and (attrs.get("name") or "").lower() == "robots":
            self.noindex |= "noindex" in (attrs.get("content") or "").lower()
        if tag in BLOCKS:
            self.flush()
        if tag in IMPLIED_END:  # minifiers leave out </p>, </li> and friends
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] in CONTAINERS:
                    break
                if self.stack[i][0] in IMPLIED_END[tag]:
                    self.pop_to(i)
                    break
        elif tag in BLOCKS and self.stack and self.stack[-1][0] == "p":
            self.pop_to(len(self.stack) - 1)
        if tag in VOID:
            if tag == "br":
                self.text += " "
            return
        opens = any(matches(s, tag, attrs) for s in self.content)
        self.has_content |= opens
        self.stack.append((tag, opens, any(matches(s, tag, attrs) for s in self.ignore)))
        if tag == "a" and attrs.get("href"):
            in_text = self.inside() and not any(s[0] in HEADINGS for s in self.stack)
            self.link = {"href": attrs["href"], "in_text": in_text, "text": "", "at": len(self.text),
                         "in_content": any(s[1] for s in self.stack)}

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == "a" and self.link:
            self.spans.append((self.link["at"], len(self.text)))
            self.links.append(self.link)
            self.link = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                if tag in BLOCKS:
                    self.pop_to(i)
                else:
                    del self.stack[i:]
                break

    def handle_data(self, data):
        if any(s[0] in SKIP_TEXT for s in self.stack):
            return
        if any(s[2] for s in self.stack):
            self.text += "" if self.text.endswith(GAP) else GAP
        else:
            self.text += re.sub(r"\s+", " ", data)
        if self.link:
            self.link["text"] += data

    def close(self):
        super().close()
        self.flush()


def load_config(path):
    with open(path, encoding="utf-8-sig") as f:
        cfg = json.load(f)
    unknown = sorted(set(cfg) - FIELDS) + sorted(set(cfg.get("limits", {})) - set(LIMITS))
    if unknown:
        sys.exit(f"{path}: unknown field(s): {', '.join(unknown)}")
    if not cfg.get("site") or not cfg.get("content") or bool(cfg.get("html")) == bool(cfg.get("sitemap")):
        sys.exit(f"{path}: needs `site`, `content`, and exactly one of `html` or `sitemap`")
    for key in ("content", "ignore", "include", "exclude"):
        cfg[key] = [cfg[key]] if isinstance(cfg.get(key), str) else cfg.get(key, [])
    for s in cfg["content"] + cfg["ignore"]:
        if not s or not re.match(r"[\w-]*([.#][\w-]+)?$", s):
            sys.exit(f"{path}: selector {s!r} must be a tag, .class, #id or tag.class")
    if not isinstance(cfg.setdefault("dropHtmlExtension", False), bool):
        sys.exit(f"{path}: dropHtmlExtension must be true or false")
    cfg["limits"] = {**LIMITS, **cfg.get("limits", {})}
    return cfg


def read_folder(root, drop_extension=False):
    if not os.path.isdir(root):
        sys.exit(f"{root}: no such folder. Run the config's build command first.")
    for folder, _, files in os.walk(root):
        for name in files:
            if name.endswith(".html") and name != "404.html":
                full = os.path.join(folder, name)
                url = "/" + os.path.relpath(full, root).replace(os.sep, "/")
                with open(full, encoding="utf-8", errors="replace") as f:
                    url = re.sub(r"(^|/)index\.html$", r"\1", url)
                    yield re.sub(r"\.html$", "", url) if drop_extension else url, f.read()


def fetch(url):
    url = quote(url, safe="%/:?&=#+~!$,;@()*'[]")  # leaves an already encoded URL alone
    req = urllib.request.Request(url, headers={"User-Agent": "internal-links-audit"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def read_sitemap(sitemap, site, failed):
    host = urlsplit(site).netloc
    found, queue, seen = [], [sitemap], set()
    while queue:
        at = queue.pop()
        if at in seen:
            continue
        seen.add(at)
        xml = fetch(at)
        locs = [u.replace("&amp;", "&") for u in re.findall(r"<loc>\s*(.*?)\s*</loc>", xml)]
        locs = [u for u in locs if urlsplit(u).netloc == host]
        (queue if "<sitemapindex" in xml else found).extend(locs)

    def one(url):
        try:
            return unquote(urlsplit(url).path) or "/", fetch(url)
        except OSError as e:
            failed.append({"url": url, "error": str(e)})

    with ThreadPoolExecutor(4) as pool:
        yield from filter(None, pool.map(one, dict.fromkeys(found)))


def anchor_key(text):
    """Fold case, articles and plurals, so 'the VDOT calculators' equals 'VDOT calculator'."""
    t = re.sub(r"[^\w%/:.+ -]", "", text.lower().replace("\u2019", "").replace("'", ""))
    t = re.sub(r"\s+", " ", t).strip(" .:-")
    t = re.sub(r"^(a|an|the|our|this) ", "", t)
    return re.sub(r"(?<=[a-z]{2}[a-rt-z])s$", "", t)


def phrase_re(phrase):
    """The phrase with loose hyphens, spaces and slashes, whole words, optional plural."""
    words = [re.escape(w) for w in re.split(r"[\s/-]+", phrase.strip()) if w]
    return re.compile(r"(?<!\w)" + r"[\s/-]+".join(words) + r"(?:s|'s|\u2019s)?(?!\w)", re.I)


def in_scope(url, cfg):
    return ((not cfg["include"] or any(url.startswith(p) for p in cfg["include"]))
            and not any(url.startswith(p) for p in cfg["exclude"]))


def cooling(log, today, days):
    """Pages that gained, lost or changed a link too recently to measure or touch again."""
    pages = set()
    if log and os.path.exists(log):
        with open(log, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if (today - dt.date.fromisoformat(row["date"])).days < days:
                    pages |= {unquote(row.get(k) or "") for k in ("source", "target", "old_target")}
    return pages


def audit(cfg, targets=(), log=None, today=None):
    today = today or dt.datetime.now(dt.timezone.utc).date()
    targets = [{**t, "url": unquote(t["url"])} for t in targets]
    failed, pages = [], {}
    source = read_folder(cfg["html"], cfg["dropHtmlExtension"]) if cfg.get("html") else read_sitemap(cfg["sitemap"], cfg["site"], failed)
    for url, html in source:
        p = Page(cfg["content"], cfg["ignore"])
        p.feed(html)
        p.close()
        pages[url] = p

    host = urlsplit(cfg["site"]).netloc.lower()
    text_in = {u: {} for u in pages}   # target -> {source: anchor}
    any_in = {u: set() for u in pages}
    out = {u: set() for u in pages}    # targets linked from the content; menus and footers don't count
    bad, anchors, vague = {}, {}, []
    for url, page in pages.items():
        fixable = in_scope(url, cfg)  # links from other pages count, but aren't reported
        for link in page.links:
            parts = urlsplit(urljoin(cfg["site"].rstrip("/") + url, link["href"].strip()))
            if parts.scheme not in ("http", "https") or parts.netloc.lower() != host:
                continue
            to = unquote(parts.path) or "/"
            if to.startswith("/cdn-cgi/"):  # Cloudflare swaps mailto: links for these on live pages
                continue
            if to not in pages:
                twin = next((t for t in (to.rstrip("/"), to + "/", to + ".html", re.sub(r"\.html$", "", to))
                             if t in pages), None)
                on_disk = cfg.get("html") and os.path.exists(os.path.join(cfg["html"], to.strip("/")))
                if twin:
                    kind, to_page = "wrong-form", twin
                elif on_disk:
                    continue
                else:
                    kind, to_page = "no-page", None
                if fixable:
                    bad.setdefault((kind, url, to), to_page)
                if not to_page:
                    continue
                to = to_page
            if to == url:
                continue
            if link["in_content"]:
                out[url].add(to)
            any_in[to].add(url)
            if link["in_text"]:
                text = re.sub(r"\s+", " ", link["text"]).strip()
                text_in[to].setdefault(url, text)
                if not fixable:
                    continue
                key = anchor_key(text)
                if text.lower().strip(" .") in VAGUE:
                    vague.append({"source": url, "target": to, "text": text})
                elif key:
                    anchors.setdefault(key, {}).setdefault(to, set()).add(url)

    scope = [u for u in pages if in_scope(u, cfg)]
    listed = [u for u in scope if not pages[u].noindex]
    cold = cooling(log, today, cfg["limits"]["coolOffDays"])
    candidates, skipped = [], []
    for t in targets:
        to = t["url"]
        if to not in pages:
            skipped.append({"target": to, "why": "not a page on the site"})
            continue
        if to in cold:
            skipped.append({"target": to, "why": "links changed inside the cool-off"})
            continue
        patterns = [phrase_re(p) for p in t["phrases"]]
        for url in scope:
            if url == to or url in cold or to in out[url]:
                continue
            hit = first_phrase(pages[url].blocks, patterns)
            if hit:
                candidates.append({"source": url, "target": to, "anchor": hit[0], "context": hit[1],
                                   "query": t.get("query"), "position": t.get("position"),
                                   "impressions": t.get("impressions")})

    counts = sorted(len(text_in[u]) for u in listed)
    return {
        "pages": len(pages), "inScope": len(scope),
        "medianInTextLinksIn": counts[len(counts) // 2] if counts else 0,
        "limits": cfg["limits"],
        "fetchFailed": failed,
        "noContentElement": [u for u in scope if not pages[u].has_content],
        "badLinks": [{"kind": k, "source": s, "href": h, "page": p} for (k, s, h), p in sorted(
            bad.items(), key=lambda x: x[0])],
        "sameTextDifferentPages": sorted(
            ({"text": k, "targets": {t: sorted(s) for t, s in v.items()}}
             for k, v in anchors.items() if len(v) > 1),
            key=lambda x: -sum(len(s) for s in x["targets"].values())),
        "vagueText": vague,
        "orphans": [u for u in listed if not any_in[u] and u != "/"],
        "noInTextLinks": [u for u in listed if any_in[u] and not text_in[u]],
        "targets": [{**t, "inTextLinksIn": len(text_in[t["url"]]),
                     "anchors": sorted(set(text_in[t["url"]].values()))}
                    for t in targets if t["url"] in pages],
        "skippedTargets": skipped,
        "candidates": candidates,
    }


def first_phrase(blocks, patterns):
    """First unlinked match outside headings and outside the page's opening paragraph."""
    body = [b for b in blocks if not b[0]][1:]
    for pattern in patterns:
        for _, text, spans in body:
            for m in pattern.finditer(text):
                if any(m.start() < end and start < m.end() for start, end in spans):
                    continue
                return m.group(0), text[max(0, m.start() - LOOK):m.end() + LOOK].strip()
    return None


def summary(r):
    print(f"{r['pages']} pages, {r['inScope']} in scope, median {r['medianInTextLinksIn']} pages linking in from text")
    for key in ("fetchFailed", "noContentElement", "badLinks", "sameTextDifferentPages", "vagueText",
                "orphans", "noInTextLinks", "skippedTargets", "candidates"):
        print(f"\n{key}: {len(r[key])}")
        for item in r[key][:20]:
            if key == "sameTextDifferentPages":
                print(f"  {item['text']!r}: " + ", ".join(f"{t} x{len(s)}" for t, s in item["targets"].items()))
            elif key == "candidates":
                print(f"  {item['source']} -> {item['target']} | {item['anchor']} | {item['context']}")
            else:
                print("  " + (item if isinstance(item, str) else json.dumps(item, ensure_ascii=False)))
        if len(r[key]) > 20:
            print(f"  ... {len(r[key]) - 20} more in --out")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", required=True)
    ap.add_argument("--targets")
    ap.add_argument("--log")
    ap.add_argument("--today", type=dt.date.fromisoformat)
    ap.add_argument("--out")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):  # a Windows console may not be UTF-8
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    targets = []
    if a.targets:
        with open(a.targets, encoding="utf-8-sig") as f:
            targets = json.load(f)
    report = audit(load_config(a.config), targets, a.log, a.today)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=1)
    summary(report)


if __name__ == "__main__":
    main()
