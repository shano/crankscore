#!/usr/bin/env python3
"""Refresh data/itch.json from itch.io's public top-rated Playdate listing.

Keeps the old file and exits 1 if the result looks wrong, so a markup change
can never publish an empty ranking.
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
URL = "https://itch.io/games/top-rated/tag-playdate?page={}"
PAGES = 2
MIN_KEEP = 0.7  # refuse a refresh that loses over 30% of the known games
GAME = re.compile(r"^https://[\w-]+\.itch\.io/[\w-]+/?$")
STARS = re.compile(r"Rated ([\d.]+) out of 5 stars\s*\(\s*([\d,]+)\s*total ratings?\s*\)")


class Listing(HTMLParser):
    """Collect (url, title, following text) per game, relying on links and
    screen-reader text rather than CSS class names."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.games, self.href, self.title = [], None, ""

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href") or ""
            self.href, self.title = (href if GAME.match(href) else None), ""

    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            title = " ".join(self.title.split())
            if title and title != "GIF":
                self.games.append([self.href.rstrip("/"), title, ""])
            self.href = None

    def handle_data(self, data):
        if self.href:
            self.title += data
        elif self.games:
            self.games[-1][2] += " " + data


def parse(html):
    p = Listing()
    p.feed(html)
    out = {}
    for url, title, text in p.games:
        m = STARS.search(" ".join(text.split()))
        if m:
            out[url] = {"title": title, "stars": float(m[1]), "votes": int(m[2].replace(",", ""))}
    return out


def fetch(page):
    repo = os.environ.get("GITHUB_REPOSITORY", "local run")
    req = urllib.request.Request(URL.format(page), headers={"User-Agent": f"crankscore ({repo})"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def check(new, old):
    if len(new) < MIN_KEEP * len(old):
        raise ValueError(f"only {len(new)} games parsed, had {len(old)}")
    if any(not 0 < g["stars"] <= 5 for g in new.values()):
        raise ValueError("star rating out of range")


def main():
    path = DATA / "itch.json"
    old = json.loads(path.read_text())
    new = {}
    try:
        for page in range(1, PAGES + 1):
            new.update(parse(fetch(page)))
            time.sleep(3)
        check(new, old["games"])
    except Exception as e:
        print(f"::warning::itch.io refresh failed, keeping data from {old['updated']}: {e}")
        return 1
    body = {"updated": dt.date.today().isoformat(), "games": dict(sorted(new.items()))}
    path.write_text(json.dumps(body, indent=1, ensure_ascii=False) + "\n")
    print(f"itch.io: {len(new)} games, {len(new.keys() - old['games'].keys())} new to the list")
    return 0


if __name__ == "__main__":
    sys.exit(main())
