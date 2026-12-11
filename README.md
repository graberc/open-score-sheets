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
- **71 games so far,** from Azul and Brass to Wingspan. See [index.json](index.json) for the full list.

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

## The 8 kinds of row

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

A row with `"counts_toward_total": false` is only used to break ties (for example "unused food"). Past the
end of a `table`, the last value repeats.

The whole game also says:
- `win`: `highest`, `lowest`, `cooperative` or `none`.
- `tiebreakers`: rows to compare in order (`most` or `least`), then an `outcome` (`shared`, `replay`, `first_player_loses`).
- `players`: how many can play, and whether scores are `per_player`, `per_team` or `shared`.
- `sections` (optional): headings that group rows.

Every field is described in the rule file, [schema/open-score-sheet-0.1.json](schema/open-score-sheet-0.1.json).
Editors and AIs can use it to check a sheet as you type.

## Use the sheets in your own app

1. Download [index.json](https://raw.githubusercontent.com/graberc/open-score-sheets/main/index.json).
   It lists every sheet with its game, BoardGameGeek id, file path and whether it's verified.
2. Download the sheets you need from `https://raw.githubusercontent.com/graberc/open-score-sheets/main/<path>`.
3. For each player, add up the blocks: the scoring rules are in the table above, and
   [tools/check.py](tools/check.py) is a short, readable example in Python.
4. Run the sheet's `tests` before trusting it. If they don't add up, your app (or the sheet) has a bug.

No account, key or sign-up is needed. Please keep a copy on the device so it works offline at the table.

## Verified and unverified sheets

Every sheet starts **unverified**. Its worked examples add up, but nobody has confirmed it against a real
game yet. Apps should show a small "unverified" tag so players double-check the total.

A sheet becomes **verified** (`"reviewed": true`) when a maintainer has confirmed it scores real games
correctly, usually after someone plays with it and reports back with the
[I played with a sheet](https://github.com/graberc/open-score-sheets/issues/new?template=played-a-sheet.md) form.
Only maintainers can mark a sheet verified: the checker rejects a pull request from anyone else that does.

The 68 sheets named `...-top100.json` were made with AI from each game's official rulebook (the rulebook
link and page are in each sheet's `meta`). All their worked examples add up, but they are
**not checked at a real table yet**. Play one and tell us how it went!

## Add a sheet

1. Make a file `sheets/<bgg_id>/bgg-<bgg_id>-<edition>.json`. The `bgg_id` is the number in the game's
   BoardGameGeek address (boardgamegeek.com/boardgame/**9209**/ticket-to-ride). The `id` inside the file
   must match the file name.
2. Write the rows in your own words, and add at least one worked example in `tests`.
3. Run `python3 tools/check.py --write`. It checks the sheet, adds up your examples and updates `index.json`.
4. Send a pull request. The same check runs on GitHub, and a maintainer looks over every change.

Made with AI? Welcome. Say so in `meta.made_with`. The rules for what may go in a sheet are in
[CONTRIBUTING.md](CONTRIBUTING.md).

## What the checker guards

[tools/check.py](tools/check.py) runs on every change and refuses a sheet that:
- is missing something the format needs, or names a row that doesn't exist
- has a worked example that doesn't add up
- has text that is too long to read on a phone, has links in it (only `meta.source_url` may), or uses a word
  on the blocked list (stored as fingerprints in [tools/blocked-words.sha256](tools/blocked-words.sha256), so
  the words themselves never appear here)
- marks itself verified when the person sending it isn't a maintainer

A word list can't catch everything, so a maintainer still reads every change before it's added.

## How Game Night Sync uses it

[Game Night Sync](https://gamenightsync.com) is a free app for board game groups, and the first app built on
these sheets:

- **Log a play:** pick the game, and if a sheet exists, the app shows its rows with one column per player.
  Fill in each player's column, and the app adds up the totals and picks the winner, using the tiebreakers.
- **Unverified sheets** show a small tag, so the table double-checks the total.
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
