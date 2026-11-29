from collections import Counter
from html.parser import HTMLParser
from urllib.parse import urlsplit

from PIL import Image

from stage_site import ROOT, stage

BASE = "https://gnomeman4201.github.io/Off-Brand/"
IMAGE = BASE + "social-preview.png"
TAGLINE = "the internet’s knock-off aisle. Real phishing sites reviewed by me GnomeMan4201."
TITLE = "OFF-BRAND // The Internet's Knockoff Aisle"
ALT = "OFF-BRAND on a late-night CRT broadcast screen, with the tagline and an on-air indicator."
EXPECTED = {
    "og:title": TITLE,
    "og:description": TAGLINE,
    "og:image": IMAGE,
    "og:image:width": "1200",
    "og:image:height": "630",
    "og:image:alt": ALT,
    "og:url": BASE,
    "og:type": "website",
    "og:site_name": "Off-Brand",
    "twitter:card": "summary_large_image",
    "twitter:title": TITLE,
    "twitter:description": TAGLINE,
    "twitter:image": IMAGE,
    "twitter:image:alt": ALT,
}


class HeadParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_head = False
        self.meta = []
        self.canonical = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "head":
            self.in_head = True
        elif self.in_head and tag == "meta":
            for key in ("name", "property"):
                if key in attrs:
                    self.meta.append((attrs[key].lower(), key, attrs.get("content", "")))
        elif self.in_head and tag == "link" and "canonical" in attrs.get("rel", "").lower().split():
            self.canonical.append(attrs.get("href", ""))

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False


def test_social_metadata_is_complete_unique_and_static_in_deployment(tmp_path):
    output = stage(tmp_path / "site", "test")
    parser = HeadParser()
    parser.feed((output / "index.html").read_text(encoding="utf-8"))
    counts = Counter(name for name, _, _ in parser.meta)
    for name, expected in EXPECTED.items():
        assert counts[name] == 1, name
        assert (name, "property" if name.startswith("og:") else "name", expected) in parser.meta
    assert parser.canonical == [BASE]
    for url in (BASE, IMAGE, *parser.canonical):
        parsed = urlsplit(url)
        assert parsed.scheme == "https"
        assert parsed.netloc == "gnomeman4201.github.io"
        assert parsed.path.startswith("/Off-Brand/")
        assert not parsed.query and not parsed.fragment

    image_path = output / urlsplit(IMAGE).path.removeprefix("/Off-Brand/")
    assert image_path.is_file()
    assert image_path.read_bytes() == (ROOT / "site/social-preview.png").read_bytes()
    with Image.open(image_path) as image:
        assert image.format == "PNG"
        assert image.size == (1200, 630)
        image.verify()
