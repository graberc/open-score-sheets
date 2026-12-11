# Open Score Sheets

**Every board game's score pad, free, in one file any app can read.**

You know the end of a big game: someone finds a pencil, someone finds the scoring pad (or the back of a
receipt), and everyone argues about whether the 4-train routes were worth 7. Open Score Sheets puts the score
pad for each game into one small, open file. Then any app can show the right rows, add them up and break
ties correctly, and nobody has to remember the rules.

- **Free forever.** The sheets are public domain (CC0). Use them in your app, your website or your spreadsheet.
- **Checked by machine.** Every sheet carries worked examples. The checker adds them up and refuses a sheet
  that gets them wrong, so a mistake is caught before game night.
- **Easy to write.** By hand, with your own AI, or with a builder app. A sheet is about 30 lines.
- **76 games so far,** from Azul and Brass to Wingspan, including co-op games like Pandemic and Hanabi. See [index.json](index.json) for the full list.

## What a sheet looks like

This is a real sheet ([Ticket to Ride](sheets/9209/bgg-9209-base.json)), shortened:

```json
{
  "format": "open-score-sheet/0.1",
  "id": "bgg-9209-base",
  "game": { "name": "Ticket to Ride", "bgg_id": 9209, "edition": "base game (USA map)" },
  "win": "highest",
  "blocks": [
    { "id": "r4", "label": "4-train routes", "type": "count", "value": 7 },
    { "id": "r6", "label": "6-train routes", "type": "count", "value": 15 },
    { "id": "tickets", "label": "Tickets (completed minus failed)", "type": "points" },
    { "id": "longest", "label": "Longest continuous path", "type": "check", "value": 10 }
  ],
  "tests": [{ "values": { "r4": 2, "r6": 1, "tickets": 21, "longest": true }, "total": 60 }]
}
```

Each **block** is one row on the paper pad. An app shows one column per player (like BG Stats does): each
player fills in their column, and the app adds it up. The `tests` are worked examples: these numbers must
give this total.

## The 9 kinds of row

Most board games score with a mix of these:

| Block | The player enters | It scores | Example |
|---|---|---|---|
| `points` | A number | That number | "Bonus cards" |
| `count` | How many | How many × `value` | 3 milestones × 5 |
| `table` | How many | Looked up in `table` (points for 0, 1, 2, ...) | 1 set = 1, 2 = 3, 3 = 6 |
| `sets` | How many of each of the `kinds` | Full sets (the smallest count), looked up in `table` | One of each of 4 colours = 7 |
| `majority` | How many | Your place against the other players, from `places` | Most forests: 1st 5, 2nd 2 |
| `check` | Yes or no | `value` if yes | Longest road: 2 |
| `per_round` | A number each round | The sum | Rounds 1 to 4 |
| `formula` | (uses other rows) | A small formula in `expr` | `floor(coins / 3)`, `when(knocked_out == 1, 0, gold)` |
| `reference` | A number | Nothing: shown, never added | Coins left for tiebreaks, life left |

## Options any row can have

| Option | What it does | Example |
|---|---|---|
| `default` | The cell starts filled; change it only if needed | Life starts at 10 |
| `chips` | Tap values instead of typing (each tap adds) | Clank! artifacts: 5, 7, 10 ... 30 |
| `icon` | A small picture beside the row (see Icons below) | `lorc/cut-diamond` |
| `min`, `max` | The allowed range | A firework is 0 to 5 |
| `subtracts` (points) | A penalty, entered as a positive number | "Leftover cards -1 each" |
| `per` (count) | Divide and round down first | 1 point per 3 coins |
| `missed` (check) | Points for a "no" | Tichu: +100 made, -100 missed |
| `only_one` (check) | Only one player can have it | Longest road |
| `order`, `ties`, `places_by_players` (majority) | Most or fewest; how ties share; different points per player count | Most forests: 1st 5, 2nd 2 |

`sections` group rows under a heading, and `"subtotal": true` shows a running total for the group
(Brass: canal era, rail era).

A row with `"counts_toward_total": false` is only used to break ties (for example "unused food"). Past the
end of a `table`, the last value repeats.

## How the game ends

The whole game says how it is won, and the sheet covers every ending we've found:

| Ending | Example | In the sheet |
|---|---|---|
| Highest or lowest total | 7 Wonders, golf | `"win": "highest"` or `"lowest"` |
| First to a target | Tichu, first team to 1,000 | `"win": [{"type": "target", "target": 1000}]` |
| Rounds won or best round | Round-by-round games | `{"type": "rounds_won"}`, `{"type": "best_round"}` |
| More than one way to win | King of Tokyo: 20 points, or last monster standing | A list of conditions; the app asks which one ended the game |
| Players knocked out | King of Tokyo, Clank! | `"knockout"`: an Out switch on each column. Out players can't win, and with `scores_zero` they score 0 |
| Co-op win or lose | Pandemic | `"win": "cooperative"` and an `outcome` with `won`/`lost` and the ways to lose |
| Everyone loses | King of Tokyo when every monster falls at once | `outcome` result `no_winner` |
| Co-op score bands | Hanabi: 21 to 24 is "Amazing" | `outcome.bands` |
| Teams or one shared column | Tichu teams, Hanabi | `players.scoring`: `per_team` (with `teams`) or `shared` |

Also:
- `tiebreakers`: rows to compare in order (`most` or `least`), as many as the rulebook lists, then an `outcome`
  (`shared`, `replay`, `first_player_loses`). Dune: Imperium compares spice, then Solari, then water, then
  garrisoned troops (rulebook, Endgame).
- `sections` (optional): headings that group rows.
- `end_of_game` (0.4, on a section or a row): scored once the game is over, not during play, like Dune: Imperium's
  Endgame Intrigue cards or final goal tiles. Apps show these under "At the end of the game" and remind players
  to score them.

Every field is described in the rule file, [schema/open-score-sheet-0.4.json](schema/open-score-sheet-0.4.json).
Sheets written for versions 0.1, 0.2 and 0.3 are still valid; each version only adds. See the examples:
[King of Tokyo](sheets/70323/bgg-70323-base.json), [Clank!](sheets/201808/bgg-201808-base.json),
[Pandemic](sheets/30549/bgg-30549-base.json), [Hanabi](sheets/98778/bgg-98778-base.json) and
[Tichu](sheets/215/bgg-215-base.json).

## Expansions: add-on sheets

An expansion doesn't need a whole new sheet. An **add-on sheet** names the base game's sheet and lists only
what the expansion changes:

- `adds`: new rows (Age of Giants adds a "Challenge tiles" row)
- `changes`: base rows with a different label or rule (in Age of Giants, crowns under a giant don't count)
- `hides`: base rows the expansion removes
- `players`: a new player count (Age of Giants goes up to 5), and its own `win` or `tiebreakers` if they change

At the table, the app shows the base sheet and lays the add-on over it when you switch the expansion on:
the expansion's rows appear (Game Night Sync colours them gold), and the scores already typed in stay.
The add-on's worked examples are checked against the combined sheet.

```json
{
  "format": "open-score-sheet/0.3",
  "id": "bgg-240909-addon",
  "game": { "name": "Kingdomino: Age of Giants", "bgg_id": 240909, "edition": "expansion" },
  "addon": {
    "base": "bgg-204583-base",
    "changes": [{ "id": "wheat", "label": "Wheat fields: squares × crowns (crowns under a giant don't count)" }],
    "adds": [{ "id": "challenges", "label": "Challenge tiles", "type": "points", "min": 0 }]
  },
  "players": { "max": 5 },
  "tests": [{ "values": { "wheat": 12, "challenges": 20 }, "total": 32 }]
}
```

The full example is [Kingdomino: Age of Giants](sheets/240909/bgg-240909-addon.json), over the
[Kingdomino](sheets/204583/bgg-204583-base.json) sheet. In `index.json`, add-ons have `"kind": "addon"`
and a `base`. An add-on always points at a base game's sheet, never at another add-on.

## Icons

A row can name an icon from [game-icons.net](https://game-icons.net), as `artist/icon`
(for example `lorc/crossed-swords` is game-icons.net/1x1/lorc/crossed-swords). Those 4,000 icons are free
under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/): an app that shows them must credit the artist,
which is the first part of the name. Apps that don't show icons just skip them. Photos of cards or box art
never go in a sheet, since that art belongs to the publisher.
Editors and AIs can use it to check a sheet as you type.

## Use the sheets in your own app

1. Download [index.json](https://raw.githubusercontent.com/graberc/open-score-sheets/main/index.json).
   It lists every sheet with its game, BoardGameGeek id, file path and whether it's verified.
2. Download the sheets you need from `https://raw.githubusercontent.com/graberc/open-score-sheets/main/<path>`.
3. For each player, add up the blocks: the scoring rules are in the table above, and
   [tools/check.py](tools/check.py) is a short, readable example in Python.
4. Run the sheet's `tests` before trusting it. If they don't add up, your app (or the sheet) has a bug.

No account, key or sign-up is needed. Please keep a copy on the device so it works offline at the table.

## Unverified, checked and verified

| Badge | What it means | How a sheet gets it |
|---|---|---|
| Unverified | Made by a player or an AI; the math hasn't been checked | A sheet on someone's phone that isn't in this library yet |
| Checked | Its worked examples add up | Automatic: every sheet in this library is at least checked |
| Verified | Matches the rulebook and has scored a real game | A maintainer confirms it |

`index.json` gives each sheet's `badge`. Apps should show the badge, so players double-check the total
on anything that isn't verified yet.

A sheet becomes **verified** (`"reviewed": true`) when a maintainer has confirmed it scores real games
correctly, usually after someone plays with it and reports back with the
[I played with a sheet](https://github.com/graberc/open-score-sheets/issues/new?template=played-a-sheet.md) form.
Only maintainers can mark a sheet verified: the checker rejects a pull request from anyone else that does.

The 68 sheets named `...-top100.json` were made with AI from each game's official rulebook (the rulebook
link and page are in each sheet's `meta`). They are **checked** (all their worked examples add up) but
**not checked at a real table yet**. Play one and tell us how it went!

## Add a sheet

1. Make a file `sheets/<bgg_id>/bgg-<bgg_id>-<edition>.json`. The `bgg_id` is the number in the game's
   BoardGameGeek address (boardgamegeek.com/boardgame/**9209**/ticket-to-ride). The `id` inside the file
   must match the file name.
2. Write the rows in your own words, and add at least one worked example in `tests`.
3. Run `python3 tools/check.py --write` if you can. It checks the sheet, adds up your examples and updates
   `index.json`. Working in a browser? Skip it: the same check runs on your pull request, and GitHub rebuilds
   `index.json` after the merge.
4. Send a pull request. A maintainer looks it over, except for new sheets from AI agents the maintainer has
   given permission to merge their own once the check passes (see [AGENTS.md](AGENTS.md)).

Made with AI? Welcome. Say so in `meta.made_with`. The rules for what may go in a sheet are in
[CONTRIBUTING.md](CONTRIBUTING.md).

**AI agents:** follow [AGENTS.md](AGENTS.md), step by step. Start from a blank template in
[templates/](templates/) ([a base game](templates/sheet-template.json) or
[an expansion](templates/addon-template.json)); the checker skips that folder.

## What the checker guards

[tools/check.py](tools/check.py) runs on every change and refuses a sheet that:
- is missing something the format needs, or names a row that doesn't exist
- has a worked example that doesn't add up, or a subtotal, result or score band that doesn't match
- is an add-on whose base sheet is missing, or that adds a row the base already has, or changes or hides
  a row the base doesn't have
- has text that is too long to read on a phone, has links or phone numbers in it (only `meta.source_url` may hold a link), or uses a word
  on the blocked list (stored as fingerprints in [tools/blocked-words.sha256](tools/blocked-words.sha256), so
  the words themselves never appear here)
- marks itself verified when the person sending it isn't a maintainer
- comes from someone who isn't a maintainer and deletes a sheet, or changes anything outside `sheets/` and
  `work-lists/` (the checker, the format, the templates or these pages). Pull requests are checked with the
  checker as it is on `main`, so a pull request can't loosen the checks on itself.

A word list can't catch everything, so a maintainer still reads what is added, before or after it's merged.

## How Game Night Sync uses it

[Game Night Sync](https://gamenightsync.com) is a free app for board game groups, and the first app built on
these sheets:

- **Log a play:** pick the game, and if a sheet exists, the app shows its rows with one column per player.
  Fill in each player's column, and the app adds up the totals and picks the winner, using the tiebreakers.
- **Badges:** sheets that aren't verified yet show a small tag, so the table double-checks the total, and a
  "Score looks wrong" button reports a problem.
- **Endings:** an Out switch for knocked-out players, "who won and how" for games with two ways to win, and
  won, lost or no winner for co-op games.
- **BoardGameGeek** gets the play with each player's total. Game Night Sync keeps the row-by-row details.
- **Your own sheets:** house rules and the sheet builder save in this same format, and you can share them
  here with a pull request.
- **Updates:** the app ships with a copy of these sheets and will download new and fixed sheets from this
  repository, so a fix here reaches everyone without an app update.

## License

- The format, schema and tools: [MIT](LICENSE).
- The sheets: [CC0](LICENSE-SHEETS), public domain.

A sheet holds row names and math only. Scoring methods and blank forms are not protected by copyright;
rulebook text, art and logos are, so they never go in a sheet. Game names are used only to say which game a
sheet is for, and no publisher endorses this project.
