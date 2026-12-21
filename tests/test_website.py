from __future__ import annotations

import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parent.parent
WEBSITE_DIR = REPO_ROOT / "website"


class _AssetExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.refs: list[str] = []
        self.has_title = False
        self.has_h1 = False
        self.has_viewport = False
        self.html_lang: str | None = None
        self.inline_urls: list[str] = []
        self.external_urls: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html":
            self.html_lang = attr_map.get("lang")
        elif tag == "title":
            self.has_title = True
        elif tag == "h1":
            self.has_h1 = True
        elif tag == "meta" and attr_map.get("name", "").lower() == "viewport":
            self.has_viewport = True

        for key in ("href", "src"):
            val = attr_map.get(key, "").strip()
            if not val:
                continue
            if val.startswith(("http://", "https://")):
                self.external_urls.append(val)
            elif not val.startswith(("#", "mailto:", "tel:", "data:", "javascript:")):
                self.refs.append(val)

        style = attr_map.get("style", "")
        for match in re.findall(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)", style):
            self.inline_urls.append(match.strip())


class WebsiteTests(unittest.TestCase):
    def test_no_macos_junk_files(self) -> None:
        bad = [
            p.relative_to(WEBSITE_DIR).as_posix()
            for p in WEBSITE_DIR.rglob("*")
            if p.name == ".DS_Store" or "__MACOSX" in p.parts or p.name.startswith("._")
        ]
        self.assertEqual(bad, [], f"Unexpected metadata files in website/: {bad}")

    def test_html_pages_valid_and_all_local_refs_exist(self) -> None:
        html_files = sorted(WEBSITE_DIR.glob("*.html"))
        self.assertIn(WEBSITE_DIR / "index.html", html_files)
        self.assertIn(WEBSITE_DIR / "post.html", html_files)

        for html_file in html_files:
            content = html_file.read_text(encoding="utf-8")
            parser = _AssetExtractor()
            parser.feed(content)

            self.assertEqual(parser.html_lang, "en", f"Missing lang='en' in {html_file.name}")
            self.assertTrue(parser.has_title, f"Missing <title> in {html_file.name}")
            self.assertTrue(parser.has_h1, f"Missing <h1> in {html_file.name}")
            self.assertTrue(parser.has_viewport, f"Missing viewport meta tag in {html_file.name}")

            for ext_url in parser.external_urls:
                self.assertTrue(
                    ext_url.startswith("https://"),
                    f"Non-HTTPS external reference in {html_file.name}: {ext_url}",
                )

            for raw_ref in parser.refs + parser.inline_urls:
                rel_path = urlparse(raw_ref).path.lstrip("/")
                if not rel_path:
                    continue
                target = WEBSITE_DIR / rel_path
                self.assertTrue(target.is_file(), f"Broken local reference in {html_file.name}: {raw_ref}")
                self.assertGreater(target.stat().st_size, 0, f"Empty asset referenced in {html_file.name}: {raw_ref}")

    def test_fontawesome_css_webfont_references_exist(self) -> None:
        css_path = WEBSITE_DIR / "vendor/fontawesome-free/css/all.min.css"
        css_text = css_path.read_text(encoding="utf-8")
        urls = re.findall(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)", css_text)
        self.assertGreater(len(urls), 0)
        for raw in urls:
            clean = raw.split("?", 1)[0].split("#", 1)[0]
            resolved = (css_path.parent / clean).resolve()
            self.assertTrue(resolved.is_file(), f"Missing webfont referenced by all.min.css: {raw}")

    def test_custom_css_has_zero_blur(self) -> None:
        for css_file in (WEBSITE_DIR / "css").glob("*.css"):
            css_text = css_file.read_text(encoding="utf-8").lower()
            self.assertNotIn("backdrop-filter", css_text, f"Found backdrop-filter in {css_file.name}")
            self.assertIsNone(re.search(r"filter\s*:\s*blur", css_text), f"Found blur filter in {css_file.name}")

    def test_hero_image_is_valid_jpeg(self) -> None:
        img_path = WEBSITE_DIR / "img/van-336606_1280.jpg"
        data = img_path.read_bytes()
        self.assertTrue(data.startswith(b"\xff\xd8\xff"), "Hero image is not a valid JPEG header")
        self.assertGreater(len(data), 100_000)


if __name__ == "__main__":
    unittest.main()
