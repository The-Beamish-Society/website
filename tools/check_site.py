"""The website's checks. Standard library only; it reads the files and changes nothing.

    python3 -I tools/check_site.py lint    the HTML is well formed: every element closed, in
                                           order, and no id used twice
    python3 -I tools/check_site.py test    the permanent anchors are there, every #link names an
                                           id, every local file the page names exists inside the
                                           site, and vercel.json keeps its security headers
"""

import argparse
import json
import pathlib
import sys
from html.parser import HTMLParser
from urllib.parse import unquote

#: The anchors other pages link to (README, "Maintain"). They never move.
PERMANENT = ("latent-a2a", "jabberwock", "magic-glass-box", "imitation-krab")
#: The headers vercel.json must send on every path, with their values.
HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "SAMEORIGIN",
    "Referrer-Policy": "strict-origin-when-cross-origin",
}
VOID = frozenset(("area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
                  "source", "track", "wbr"))
EXTERNAL = ("http://", "https://", "mailto:", "tel:", "data:", "#")
SCRIPTED = "javascript:"
#: Foreign content, where `<x/>` closes the element.
FOREIGN = frozenset(("svg", "math"))


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.open, self.problems, self.ids, self.anchors, self.local = [], [], [], [], []
        self.scripted = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get("id"):
            self.ids.append(values["id"])
        for name in ("href", "src"):
            link = (values.get(name) or "").strip()
            if link.startswith("#") and len(link) > 1:
                self.anchors.append(link[1:])
            elif link.lower().startswith(SCRIPTED):
                self.scripted.append(link)
            elif link and not link.lower().startswith(EXTERNAL) and not link.startswith("//"):
                self.local.append(link.split("#", 1)[0].split("?", 1)[0])
        if tag not in VOID:
            self.open.append((tag, self.getpos()[0]))

    def handle_startendtag(self, tag, attrs):
        # HTML ignores the slash: `<br/>` is a void element, `<div/>` opens a div that never closes.
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.open.pop()
            if any(name in FOREIGN for name, _ in self.open):
                return                       # inside <svg> or <math>, `/>` does close
            self.problems.append("line %d: <%s/> does not close in HTML; write <%s></%s>"
                                 % (self.getpos()[0], tag, tag, tag))

    def handle_endtag(self, tag):
        if tag in VOID:
            self.problems.append("line %d: </%s> is not an end tag in HTML" % (self.getpos()[0], tag))
            return
        if not self.open or self.open[-1][0] != tag:
            want = self.open[-1] if self.open else None
            self.problems.append("line %d: </%s> closes %s" % (
                self.getpos()[0], tag, "<%s> from line %d" % want if want else "nothing"))
            if any(name == tag for name, _ in self.open):
                while self.open and self.open[-1][0] != tag:
                    self.open.pop()
                self.open.pop()
            return
        self.open.pop()


def _read(text):
    page = _Page()
    page.feed(text)
    page.close()
    return page


def html_problems(text):
    page = _read(text)
    found = list(page.problems)
    found += ["line %d: <%s> is never closed" % (line, tag) for tag, line in page.open]
    seen = set()
    for value in page.ids:
        if value in seen:
            found.append("id %r is used more than once" % value)
        seen.add(value)
    return found


def anchor_problems(text):
    page = _read(text)
    ids = set(page.ids)
    found = ["the permanent anchor #%s is missing" % name for name in PERMANENT if name not in ids]
    found += ["a link names #%s, which no element has" % name
              for name in sorted(set(page.anchors)) if name not in ids]
    return found


def link_problems(text, root):
    """Each local file the page names must exist, inside the site."""
    page, site = _read(text), pathlib.Path(root).resolve()
    found = ["%s: a javascript: link; use a real link or a button" % link for link in page.scripted]
    for link in page.local:
        if not link:
            continue
        target = (site / unquote(link).lstrip("/")).resolve()
        if site not in target.parents and target != site:
            found.append("%s: leaves the site" % link)
            continue
        # As Vercel serves it: a folder by its index.html, and with cleanUrls a page without .html.
        served = (target.is_file() or (target.is_dir() and (target / "index.html").is_file())
                  or target.with_name(target.name + ".html").is_file())
        if not served:
            found.append("%s: no such file in the site" % link)
    return found


def vercel_problems(text):
    try:
        config = json.loads(text)
    except ValueError as problem:
        return ["vercel.json does not parse: %s" % problem]
    sent = {}
    for rule in config.get("headers") or []:
        if isinstance(rule, dict) and rule.get("source") == "/(.*)":
            for header in rule.get("headers") or []:
                if isinstance(header, dict):
                    sent[header.get("key")] = header.get("value")
    return ["vercel.json must send %s: %s on every path (it sends %r)" % (key, value, sent.get(key))
            for key, value in HEADERS.items() if sent.get(key) != value]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("word", choices=("lint", "test"))
    parser.add_argument("--root", default=".", help="the site's folder (default: here)")
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root)
    page = (root / "index.html").read_text(encoding="utf-8")
    if args.word == "lint":
        found = html_problems(page)
    else:
        found = (anchor_problems(page) + link_problems(page, root)
                 + vercel_problems((root / "vercel.json").read_text(encoding="utf-8")))
    for problem in found:
        print("::error::" + problem)
    print("%s: %s" % (args.word, "%d problem(s)" % len(found) if found else "ok"))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
