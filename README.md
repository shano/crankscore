# Crankscore

An unofficial score aggregator for Playdate games. It blends reviews, player ratings and Reddit opinion into one number. Static page, Python standard library only, hosted free on GitHub Pages.

## Deploy

Every push to `main` builds and deploys. In Settings > Pages, Source must be "GitHub Actions". To refresh itch.io now rather than on Monday:

```sh
gh workflow run pages.yml
```

## Where the data comes from

| Source | File | Updated |
|---|---|---|
| itch.io | `data/itch.json` | Every Monday, automatically |
| Playdate catalog ratings, via PDGames | `data/pdgames.json` | By hand, with the owner's permission |
| Reviews with a published score | `data/critics.json` | By hand |
| Reviews without one | `data/reviews.json` | By hand |
| Reddit | `data/reddit.json` | By hand, with `scripts/add_thread.py` |
| Genre, season, notes | `data/games.json` | By hand |

Backloggd isn't used, because its robots.txt disallows automated access to its library pages. Reddit is read through Kagi's extraction API; only counts are stored, never usernames.

Pushing a data change redeploys the site. When you edit a file by hand, change its `updated` date too, because the page shows it.

### Reviews without a score

`data/reviews.json` holds verdicts judged by reading the review: loved it (92), liked it (78), mixed (55), disliked it (35). These carry `"read": true` and show an asterisk on the page. Forum reviews with star ratings are here too, without that flag. Claude judged the first set. Always link the review, and only use sites whose robots.txt allows it.

### Sources we don't use

- **GameFAQs** blocks Claude and other AI bots by name.
- **Metacritic and OpenCritic** scores for ports such as Ratcheteer DX. They rate the port, not the Playdate version. The same applies to CritPicks' aggregated scores for PC or Switch releases, such as its seven Blippo+ reviews: they review the port. CritPicks is still useful for finding the outlets that scored the Playdate version.
- **itch.io comments.** Mostly fans thanking the developer, so they would inflate games sold there.
- **PDGames' ratings for ports.** PDGames itself is used with permission, but a rating shown on another platform's page rates that version.

### Add a Reddit thread

Read the thread, count each person once per game, and skip developers recommending their own games. Counts are positive/mixed/negative. Only counts are stored, never usernames.

```sh
python3 scripts/add_thread.py https://www.reddit.com/r/PlaydateConsole/comments/abc123/title/ \
  "Thread title" "Tiny Turnip=4/1/0" "Root Bear=2/0/0"
```

### Add a game

itch.io games appear by themselves with the genre "Other". Add an entry to `games` in `data/games.json` to set a genre, season or note. If its itch.io title differs from the name used elsewhere, map the URL in `itch_names`. Use `exclude` for things that aren't games. Catalog-only games need an entry in `games` before ratings from `data/pdgames.json` can be attached.

## Scoring

- **Reviews (40%)**: average out of 100, with every game starting from two imaginary average reviews so a lone review can't swing it.
- **Players (30%)**: itch.io stars pooled with Playdate catalog ratings from PDGames (votes weighted together). Games with few votes are pulled toward 4.7.
- **Reddit (30%)**: share of positive voices, with mixed counting half. Every game starts from three imaginary voices at 60%, so two fans don't outrank twenty.

Each source is then spread around 75, so an 80 means the same everywhere. A missing source shares its weight among the rest. The main ranking needs two sources, five Reddit voices or three reviews. The constants are at the top of `scripts/build.py`.

## When the refresh fails

The job refuses a result that loses more than 30% of the known games. The site then deploys with the previous data and the workflow goes red. The usual cause is a change to itch.io's page, which means fixing `parse()` in `scripts/fetch_itch.py`.

## Work on it locally

```sh
python3 -m unittest discover -s tests
python3 scripts/build.py && python3 -m http.server -d dist
```