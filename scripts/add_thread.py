#!/usr/bin/env python3
"""Record your tally of a Reddit thread. Stores counts only, never usernames.

  python3 scripts/add_thread.py URL "Thread title" "Tiny Turnip=4/1/0" "Root Bear=2/0/0"

Counts are positive/mixed/negative. Count each person once per game, and skip
developers recommending their own games. Running it again replaces the thread.
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def main(argv):
    if len(argv) < 3:
        sys.exit(__doc__)
    url, title, *tallies = argv
    tid = re.search(r"/comments/(\w+)", url)
    if not tid:
        sys.exit("The URL needs to contain /comments/<id>")
    known = set(json.loads((DATA / "games.json").read_text())["games"])
    games = {}
    for t in tallies:
        m = re.fullmatch(r"(.+)=(\d+)/(\d+)/(\d+)", t)
        if not m:
            sys.exit(f"Can't read {t!r}. Use 'Name=positive/mixed/negative'")
        if m[1] not in known:
            print(f"note: {m[1]!r} is new. Check the spelling, or add its genre to data/games.json")
        games[m[1]] = [int(m[i]) for i in (2, 3, 4)]
    path = DATA / "reddit.json"
    d = json.loads(path.read_text())
    d["threads"][tid[1]] = {"title": title, "games": games}
    d["updated"] = dt.date.today().isoformat()
    path.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    print(f"saved {tid[1]}: {len(games)} games")


if __name__ == "__main__":
    main(sys.argv[1:])
