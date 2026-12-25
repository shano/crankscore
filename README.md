# Crankscore

An unofficial score aggregator for Playdate games. It blends critic reviews, player ratings and Reddit opinion into one number. Static page, Python standard library only, hosted free on GitHub Pages.

## Deploy

Every push to `main` builds and deploys. In Settings > Pages, Source must be "GitHub Actions". To refresh itch.io now rather than on Monday:

```sh
gh workflow run pages.yml
```

## Where the data comes from

| Source | File | Updated |
|---|---|---|
| itch.io | `data/itch.json` | Every Monday, automatically |
| Critics | `data/critics.json` | By hand |
| Reddit | `data/reddit.json` | By hand, with `scripts/add_thread.py` |
| Genre, season, notes | `data/games.json` | By hand |

Backloggd isn't used, because its robots.txt disallows automated access to its library pages. Reddit is manual because it requires approval for API access and is reported to have closed new requests on 31 October 2026.

Pushing a data change redeploys the site. When you edit a file by hand, change its `updated` date too, because the page shows it.

### Sources we don't use

- **PDGames** (pdgamez.com) has star ratings for Season games, which would fill the biggest gap, but its robots.txt refuses automated access. Ask the owner before using it.
- **Metacritic and OpenCritic** scores for ports such as Ratcheteer DX. They rate the port, not the Playdate version.
- **itch.io comments.** Mostly fans thanking the developer, so they would inflate games sold there.

### Add a Reddit thread

Read the thread, count each person once per game, and skip developers recommending their own games. Counts are positive/mixed/negative. Only counts are stored, never usernames.

```sh
python3 scripts/add_thread.py https://www.reddit.com/r/PlaydateConsole/comments/abc123/title/ \
  "Thread title" "Tiny Turnip=4/1/0" "Root Bear=2/0/0"
```

### Add a game

itch.io games appear by themselves with the genre "Other". Add an entry to `games` in `data/games.json` to set a genre, season or note. If its itch.io title differs from the name used elsewhere, map the URL in `itch_names`. Use `exclude` for things that aren't games.

## Scoring

- **Critics (30%)**: plain average, out of 100.
- **Players (40%)**: itch.io stars, centred on 75 because raw stars bunch together. Games with few votes are pulled toward 4.7.
- **Reddit (30%)**: share of positive voices, with mixed counting half. Every game starts from three imaginary voices at 60%, so two fans don't outrank twenty.

A missing source shares its weight among the rest. The main ranking needs two sources, or one with at least five Reddit voices. The constants are at the top of `scripts/build.py`.

## When the refresh fails

The job refuses a result that loses more than 30% of the known games. The site then deploys with the previous data and the workflow goes red. The usual cause is a change to itch.io's page, which means fixing `parse()` in `scripts/fetch_itch.py`.

## Work on it locally

```sh
python3 -m unittest discover -s tests
python3 scripts/build.py && python3 -m http.server -d dist
```
