"""The page's own checks: well-formed HTML, its permanent anchors, its links and its headers."""

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_site  # noqa: E402

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>t</title>
<link rel="stylesheet" href="https://fonts.example/x"></head>
<body><nav><a href="#latent-a2a">a</a><a href="#top">top</a></nav>
<main id="top">
<section id="latent-a2a"><p>one<br>two</p></section>
<section id="jabberwock"></section>
<section id="magic-glass-box"><img src="https://example.com/i.png" alt=""></section>
<section id="imitation-krab"><a href="mailto:x@example.com">mail</a></section>
</main></body></html>
"""
VERCEL = {"headers": [{"source": "/(.*)", "headers": [
    {"key": "X-Content-Type-Options", "value": "nosniff"},
    {"key": "X-Frame-Options", "value": "SAMEORIGIN"},
    {"key": "Referrer-Policy", "value": "strict-origin-when-cross-origin"}]}]}


class TestTheChecks(unittest.TestCase):
    def test_a_good_page_passes(self):
        self.assertEqual([], check_site.html_problems(PAGE))
        self.assertEqual([], check_site.anchor_problems(PAGE))
        self.assertEqual([], check_site.vercel_problems(json.dumps(VERCEL)))

    def test_an_unclosed_or_misnested_element_fails(self):
        for broken in (PAGE.replace("</section>\n<section id=\"jabberwock\">", "\n<section id=\"jabberwock\">", 1),
                       PAGE.replace("<p>one<br>two</p>", "<p>one<b>two</p></b>"),
                       PAGE.replace("</html>", "")):
            with self.subTest(broken=broken[-60:]):
                self.assertTrue(check_site.html_problems(broken))

    def test_a_self_closed_element_that_cannot_close_fails(self):
        for broken in (PAGE.replace("<section id=\"jabberwock\"></section>",
                                    "<section id=\"jabberwock\"/>"),
                       PAGE.replace("<p>one<br>two</p>", "<p>one</br>two</p>")):
            with self.subTest(broken=broken[200:260]):
                self.assertTrue(check_site.html_problems(broken))
        self.assertEqual([], check_site.html_problems(PAGE.replace("<br>", "<br/>")))
        svg = '<svg viewBox="0 0 1 1"><path d="M0 0"/><circle r="1"/></svg>'
        self.assertEqual([], check_site.html_problems(PAGE.replace("<p>one", svg + "<p>one")))

    def test_a_duplicate_id_fails(self):
        self.assertTrue(check_site.html_problems(PAGE.replace('id="jabberwock"', 'id="latent-a2a"')))

    def test_a_missing_permanent_anchor_fails(self):
        for anchor in check_site.PERMANENT:
            with self.subTest(anchor=anchor):
                found = check_site.anchor_problems(PAGE.replace('id="%s"' % anchor, 'id="gone"'))
                self.assertTrue([p for p in found if anchor in p], found)

    def test_a_link_to_a_missing_anchor_fails(self):
        found = check_site.anchor_problems(PAGE.replace('href="#top"', 'href="#nowhere"'))
        self.assertTrue([p for p in found if "nowhere" in p], found)

    def test_a_lost_or_changed_header_fails(self):
        for key in ("X-Content-Type-Options", "X-Frame-Options", "Referrer-Policy"):
            with self.subTest(key=key):
                cut = json.loads(json.dumps(VERCEL))
                cut["headers"][0]["headers"] = [h for h in cut["headers"][0]["headers"]
                                                if h["key"] != key]
                self.assertTrue(check_site.vercel_problems(json.dumps(cut)))
        weak = json.loads(json.dumps(VERCEL))
        weak["headers"][0]["headers"][1]["value"] = "ALLOWALL"
        self.assertTrue(check_site.vercel_problems(json.dumps(weak)))

    def test_vercel_json_that_does_not_parse_fails(self):
        self.assertTrue(check_site.vercel_problems("{not json"))

    def test_a_local_file_the_page_names_must_exist(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            page = PAGE.replace("</main>", '<img src="plate.png" alt=""><a href="notes/a.html">n</a></main>')
            self.assertEqual(["plate.png", "notes/a.html"],
                             [p.split(":")[0] for p in check_site.link_problems(page, root)])
            (root / "plate.png").write_bytes(b"x")
            (root / "notes").mkdir()
            (root / "notes/a.html").write_text("x")
            self.assertEqual([], check_site.link_problems(page, root))

    def test_links_the_site_serves_are_accepted(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            (root / "index.html").write_text("x")
            (root / "about.html").write_text("x")
            (root / "notes").mkdir()
            (root / "notes/index.html").write_text("x")
            (root / "a b.png").write_bytes(b"x")
            links = ['href="/"', 'href="./"', 'href="notes/"', 'href="/about"',
                     'src="a%20b.png"', 'href="HTTPS://example.com/x"']
            page = PAGE.replace("</main>", "".join("<a %s>x</a>" % l for l in links) + "</main>")
            self.assertEqual([], check_site.link_problems(page, root))

    def test_a_javascript_link_is_named(self):
        page = PAGE.replace("</main>", '<a href="javascript:alert(1)">x</a></main>')
        with tempfile.TemporaryDirectory() as folder:
            found = check_site.link_problems(page, pathlib.Path(folder))
        self.assertEqual(1, len(found))
        self.assertIn("javascript", found[0])

    def test_a_local_link_may_not_leave_the_site(self):
        with tempfile.TemporaryDirectory() as folder:
            outside = pathlib.Path(folder)
            (outside / "secret.txt").write_text("private\n")      # it exists, just not in the site
            site = outside / "site"
            site.mkdir()
            page = PAGE.replace("</main>", '<a href="../secret.txt">s</a></main>')
            found = check_site.link_problems(page, site)
            self.assertEqual(["../secret.txt: leaves the site"], found)


class TestThePage(unittest.TestCase):
    """The real page and its real settings, as they are in this repository."""

    def test_the_page_passes_every_check(self):
        for word in ("lint", "test"):
            with self.subTest(word=word):
                done = subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "check_site.py"),
                                       word], cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(0, done.returncode, done.stdout + done.stderr)

    def test_a_broken_page_fails_the_command(self):
        with tempfile.TemporaryDirectory() as folder:
            root = pathlib.Path(folder)
            (root / "index.html").write_text(PAGE.replace('id="jabberwock"', 'id="x"'))
            (root / "vercel.json").write_text(json.dumps(VERCEL))
            done = subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "check_site.py"),
                                   "test", "--root", folder], capture_output=True, text=True)
            self.assertEqual(1, done.returncode)
            self.assertIn("jabberwock", done.stdout)


if __name__ == "__main__":
    unittest.main()
