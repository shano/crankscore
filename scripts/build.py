#!/usr/bin/env python3
"""Merge data/*.json into scores and write dist/index.html."""
import datetime as dt
import json
import re
from pathlib import Path
from statistics import mean, pstdev

ROOT = Path(__file__).resolve().parent.parent
WEIGHTS = {"C": 30, "P": 40, "R": 30}  # critics, players, Reddit: page defaults
ITCH_PRIOR = (4.7, 10)  # pull low-vote itch.io games toward 4.7, worth 10 votes
CENTRE, SPREAD, LOW, HIGH = 75, 9, 45, 97  # spreads out bunched itch.io stars
REDDIT_PRIOR = (0.6, 3)  # start every game at 60% positive, worth 3 voices
MIN_VOICES = 2
SOLO_VOICES = 5  # Reddit voices that qualify a game for the main ranking alone


def load(name):
    return json.loads((ROOT / "data" / f"{name}.json").read_text())


def clean(title):
    return re.sub(r"\s*\((for )?Playdate\)| for (the Panic )?Playdate| - Playdate| Playdate$", "", title).strip()


def shrink(stars, votes):
    c, m = ITCH_PRIOR
    return (stars * votes + c * m) / (votes + m)


def scaler(values):
    mu, sd = mean(values), pstdev(values) or 1
    return lambda v: round(max(LOW, min(HIGH, CENTRE + SPREAD * (v - mu) / sd)), 1)


def reddit_score(pos, mixed, neg):
    n = pos + mixed + neg
    if n < MIN_VOICES:
        return None
    share, weight = REDDIT_PRIOR
    return round(100 * (pos + mixed / 2 + share * weight) / (n + weight), 1)


def overall(g, w=WEIGHTS):
    have = [(g[k], q) for k, q in w.items() if g[k] is not None]
    return sum(v * q for v, q in have) / sum(q for _, q in have)


def merge(meta, itch, critics, reddit):
    games = {}

    def get(name):
        return games.setdefault(name, {"n": name})

    for url, x in itch["games"].items():
        if url in meta["exclude"]:
            continue
        g = get(meta["itch_names"].get(url) or clean(x["title"]))
        g["i"], g["iu"] = [x["stars"], x["votes"]], url
    for name, reviews in critics["games"].items():
        get(name)["c"] = [[r["outlet"], r["shown"], r["score"], r["url"]] for r in reviews]
    for tid, t in reddit["threads"].items():
        for name, votes in t["games"].items():
            g = get(name)
            g["r"] = [a + b for a, b in zip(g.get("r", [0, 0, 0]), votes)]
            g.setdefault("t", []).append(tid)

    i_scale = scaler([shrink(*g["i"]) for g in games.values() if "i" in g])
    out = []
    for name, g in games.items():
        info = meta["games"].get(name, {})
        g["ge"] = info.get("genre", "Other")
        if info.get("season"):
            g["s"] = info["season"]
        if info.get("note"):
            g["note"] = info["note"]
        g["P"] = i_scale(shrink(*g["i"])) if "i" in g else None
        g["C"] = round(mean(c[2] for c in g["c"]), 1) if "c" in g else None
        g["R"] = reddit_score(*g["r"]) if "r" in g else None
        sources = sum(g[k] is not None for k in WEIGHTS)
        g["ok"] = sources > 1 or sum(g.get("r", [])) >= SOLO_VOICES
        if sources:
            out.append(g)
    return sorted(out, key=lambda g: (-overall(g), g["n"]))


def main():
    src = {k: load(k) for k in ("itch", "critics", "reddit")}
    games = merge(load("games"), **src)
    threads = src["reddit"]["threads"]
    day = lambda s: f"{dt.date.fromisoformat(s):%d %B %Y}".lstrip("0")
    js = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    fill = {
        "__DATA__": js(games),
        "__THREADS__": js({k: t["title"] for k, t in threads.items()}),
        "__OPINIONS__": str(sum(sum(v) for t in threads.values() for v in t["games"].values())),
        "__THREAD_COUNT__": str(len(threads)),
        "__CRITIC_GAMES__": str(len(src["critics"]["games"])),
        "__WEIGHTS__": js(list(WEIGHTS.values())),
        **{f"__{k.upper()}_DATE__": day(v["updated"]) for k, v in src.items()},
    }
    page = (ROOT / "templates" / "index.html").read_text()
    for k, v in fill.items():
        assert k in page, f"{k} missing from template"
    # one pass, so text inside the data can never be treated as a placeholder
    page = re.sub("|".join(fill), lambda m: fill[m[0]], page)
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    (dist / "index.html").write_text(page)
    print(f"{len(games)} games, {sum(g['ok'] for g in games)} in the main ranking")


if __name__ == "__main__":
    main()
