import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import add_thread  # noqa: E402
import build  # noqa: E402
import fetch_itch  # noqa: E402

CELL = """
<div class="game_cell"><a href="https://{d}.itch.io/{s}"><img alt=""></a>
<a href="https://itch.io/g/{d}/{s}/add-to-collection">Add to collection</a>
<a href="https://{d}.itch.io/{s}">{t}</a><a href="https://itch.io/s/1/winter-sale">$1.40 <span>-30%</span></a>
<div>About the game</div><a href="https://{d}.itch.io">{d}</a>{r}</div>"""
RATED = "<span>Rated {} out of 5 stars</span><span>(<b>{}</b><i> total ratings</i>)</span>"


def cell(d, s, t, stars=None, votes=None):
    return CELL.format(d=d, s=s, t=t, r=RATED.format(stars, votes) if stars else "")


class Itch(unittest.TestCase):
    def test_parses_and_never_borrows_a_neighbours_rating(self):
        got = fetch_itch.parse(cell("a", "one", "One &amp; Only", 4.9, "1,078") + cell("b", "none", "Unrated") + cell("c", "two", "Two", 3.5, 8))
        self.assertEqual(got, {
            "https://a.itch.io/one": {"title": "One & Only", "stars": 4.9, "votes": 1078},
            "https://c.itch.io/two": {"title": "Two", "stars": 3.5, "votes": 8}})

    def run_main(self, html):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "itch.json"
            p.write_text((ROOT / "data/itch.json").read_text())
            before = p.read_text()
            with mock.patch.object(fetch_itch, "DATA", Path(d)), mock.patch.object(fetch_itch, "fetch", return_value=html), mock.patch.object(fetch_itch.time, "sleep"):
                with contextlib.redirect_stdout(io.StringIO()):  # else Actions shows the test's warning
                    code = fetch_itch.main()
            return code, before, p.read_text()

    def test_bad_page_keeps_old_data(self):
        code, before, after = self.run_main("<html>Checking your browser</html>")
        self.assertEqual((code, after), (1, before))

    def test_good_page_replaces_data(self):
        n = len(json.loads((ROOT / "data/itch.json").read_text())["games"])
        code, _, after = self.run_main("".join(cell(f"d{i}", "g", f"G{i}", 4.5, 10) for i in range(n)))
        self.assertEqual((code, len(json.loads(after)["games"])), (0, n))


class Scores(unittest.TestCase):
    def test_reddit_needs_two_voices_and_rewards_volume(self):
        self.assertIsNone(build.reddit_score(1, 0, 0))
        self.assertGreater(build.reddit_score(20, 0, 0), build.reddit_score(2, 0, 0))

    def test_missing_source_shares_its_weight(self):
        self.assertEqual(build.overall({"C": None, "P": 80, "R": 80}), 80)

    def test_reddit_only_games_need_ten_voices_for_main_ranking(self):
        meta = {"games": {}, "exclude": [], "itch_names": {}}
        itch = {"games": {"https://itch.example/x": {"title": "Filler", "stars": 4.0, "votes": 5}}}
        critics = {"games": {"Filler": [{"outlet": "o", "shown": "8/10", "score": 80, "url": "https://x.example"}]}}
        reviews = {"games": {}}
        pdgames = {"games": {}}
        reddit = {"threads": {"t": {"title": "T", "games": {}}}}
        for name, n in (("Nine Voices", 9), ("Ten Voices", 10)):
            reddit["threads"]["t"]["games"][name] = [n, 0, 0]
        out = {g["n"]: g for g in build.merge(meta, itch, critics, reviews, reddit, pdgames)}
        self.assertFalse(out["Nine Voices"]["ok"])
        self.assertTrue(out["Ten Voices"]["ok"])

    def test_ratings_pool_itch_and_catalog_votes(self):
        g = {"i": [4.0, 10], "pd": [5.0, 30]}
        stars, votes = build.pooled(g)
        self.assertEqual((round(stars, 4), votes), (4.75, 40))

    def test_every_name_in_data_is_a_known_game(self):
        known = set(build.load("games")["games"])
        used = set(build.load("critics")["games"]) | set(build.load("reviews")["games"]) | set(build.load("pdgames")["games"])
        for t in build.load("reddit")["threads"].values():
            used |= set(t["games"])
        self.assertEqual(used - known, set())


class Threads(unittest.TestCase):
    def test_saves_counts(self):
        with tempfile.TemporaryDirectory() as d:
            for f in ("games", "reddit"):
                (Path(d) / f"{f}.json").write_text((ROOT / f"data/{f}.json").read_text())
            with mock.patch.object(add_thread, "DATA", Path(d)):
                add_thread.main(["https://www.reddit.com/r/PlaydateConsole/comments/abc123/x/", "T", "Root Bear=4/1/0"])
            self.assertEqual(json.loads((Path(d) / "reddit.json").read_text())["threads"]["abc123"], {"title": "T", "games": {"Root Bear": [4, 1, 0]}})


if __name__ == "__main__":
    unittest.main()