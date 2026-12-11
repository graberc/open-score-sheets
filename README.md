# Open Score Sheets

Free, open score sheets for board games, in one simple JSON format that any app can read.

- Each sheet is one small `.json` file that describes the rows of a paper score pad and how they add up.
- Anyone can write one by hand, with their own AI, or with a builder app.
- Every sheet carries worked examples, so a mistake is caught before game night.
- [Game Night Sync](https://gamenightsync.com) reads this library. Any other app is welcome to as well.

## Where things are

| Path | What it is |
|---|---|
| [schema/open-score-sheet-0.1.json](schema/open-score-sheet-0.1.json) | The rules for a sheet (a standard JSON Schema file) |
| `sheets/<bgg_id>/<sheet id>.json` | One sheet. `bgg_id` is the game's number on BoardGameGeek |
| [index.json](index.json) | The list of every sheet, for apps to download |
| [tools/check.py](tools/check.py) | Checks every sheet and rebuilds the index |

## A sheet, line by line

```json
{
  "$schema": "https://raw.githubusercontent.com/graberc/open-score-sheets/main/schema/open-score-sheet-0.1.json",
  "format": "open-score-sheet/0.1",
  "id": "bgg-230802-base",
  "game": { "name": "Azul", "bgg_id": 230802, "edition": "base game" },
  "players": { "min": 2, "max": 4, "scoring": "per_player" },
  "win": "highest",
  "blocks": [
    { "id": "wall", "label": "Points on the wall", "type": "points" },
    { "id": "rows", "label": "Full rows", "type": "count", "value": 2 },
    { "id": "columns", "label": "Full columns", "type": "count", "value": 7 },
    { "id": "colours", "label": "Colours with all 5 tiles", "type": "count", "value": 10 },
    { "id": "floor", "label": "Floor penalty (end of game)", "type": "points", "min": -14, "max": 0 }
  ],
  "tiebreakers": [{ "block": "rows", "order": "most" }, { "outcome": "shared" }],
  "tests": [{ "values": { "wall": 40, "rows": 2, "columns": 1, "colours": 1, "floor": -2 }, "total": 59 }],
  "meta": { "author": "Chris Graber", "made_with": "hand", "license": "CC0-1.0", "updated": "2026-12-11" }
}
```

## The 8 kinds of row (blocks)

Most board games score with a mix of these. Each block is one row on the sheet.

| Block | What the player enters | How it scores | Example |
|---|---|---|---|
| `points` | A number | That number | "Bonus cards" |
| `count` | How many | How many × `value` | 3 milestones × 5 |
| `table` | How many | Looked up in `table` (points for 0, 1, 2, ...) | 1 set = 1, 2 = 3, 3 = 6 |
| `sets` | How many of each of the `kinds` | Full sets (the smallest count), looked up in `table` | One of each of 4 colours = 7 |
| `majority` | How many | Your place against the other players, from `places` | Most forests: 1st 5, 2nd 2 |
| `check` | Yes or no | `value` if yes | Longest road: 2 |
| `per_round` | A number each round | The sum | Rounds 1 to 4 |
| `formula` | (uses other rows) | A small formula in `expr` | `floor(coins / 3)`, `when(knocked_out == 1, 0, gold)` |

A block with `"counts_toward_total": false` is only used to break ties (for example "unused food").
Past the end of a `table`, the last value repeats.

Game-level settings:
- `win`: `highest`, `lowest`, `cooperative` or `none`.
- `tiebreakers`: blocks to compare in order (`most` or `least`), then an `outcome` (`shared`, `replay`, `first_player_loses`).
- `players.scoring`: `per_player`, `per_team` or `shared`.
- `sections` (optional): headings that group rows.

## The sheets so far

- **3 hand-made starter sheets:** Azul, Ticket to Ride, Wingspan (`bgg-<id>-base.json`).
- **68 sheets from the BoardGameGeek Top 100 scoring pilot** (`bgg-<id>-top100.json`): made with AI from each
  game's official rulebook (the rulebook link and page are in `meta`). Their 87 worked examples all add up,
  but they are **not checked at a real table yet** (`"reviewed": false`). If you play one and find a mistake,
  please open an issue or a pull request. [tools/import_top100_pilot.py](tools/import_top100_pilot.py) is the
  converter that made them.

## Add a sheet

1. Make a file `sheets/<bgg_id>/bgg-<bgg_id>-<edition>.json`. The id inside must match the file name.
2. Add at least one worked example in `tests`: values for every row and the total they must give.
3. Run `python3 tools/check.py --write`. It checks your sheet, adds up your examples and updates `index.json`.
4. Send a pull request. The same check runs on GitHub.

See [CONTRIBUTING.md](CONTRIBUTING.md) for what may and may not go in a sheet.

## License

- The format, schema and tools: [MIT](LICENSE).
- The sheets: [CC0](LICENSE-SHEETS) (public domain), so any app or person can use them freely.

A sheet holds row names and math only. Scoring methods and blank forms are not protected by copyright;
rulebook text, art and logos are, so they never go in a sheet.
