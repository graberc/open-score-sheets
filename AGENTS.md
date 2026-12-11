# Instructions for AI agents: add a score sheet

You are an AI agent asked to make a score sheet for a board game (or an expansion) and send it to this
library. Follow these steps in order. A maintainer reads every pull request before anything is added.

## Hard rules

- **One game per pull request**, on its own branch. **Never push to `main` and never merge.**
- **Never set `meta.reviewed` to `true`.** Only a maintainer marks a sheet verified; the checker rejects it.
- **Stop if you can't reach the official rulebook.** Don't build a sheet from memory, forum posts or
  reviews. Say which game you stopped on and why.
- Write row names in your own words. Never copy rulebook text, art, icons, logos or box images.
- No links anywhere except `meta.source_url` (the official rulebook). No personal information: no
  player names, emails or accounts.

## 1. Read first

1. [README.md](README.md): what a sheet looks like, the row types and how games end.
2. [CONTRIBUTING.md](CONTRIBUTING.md): what may and may not go in a sheet.
3. The newest rule file in [schema/](schema/) (the highest number, now
   [open-score-sheet-0.4.json](schema/open-score-sheet-0.4.json)). Use its `format` value in your sheet.

## 2. Check the game isn't already here

Search [index.json](index.json) for the game's name and BoardGameGeek (BGG) number.

- **Already here?** Don't make a second sheet. If it's wrong or missing something, fix that file in your
  pull request and say what you changed and why. If you change a verified sheet, set `reviewed` back to `false`.
- **An expansion?** Make an add-on sheet over the base game's sheet (see the README section "Expansions:
  add-on sheets"). If the base game has no sheet yet, make the base sheet first, in its own pull request.

## 3. Find the game and its rulebook

- The **BGG number** is in the game's BoardGameGeek address: boardgamegeek.com/boardgame/**9209**/ticket-to-ride.
- The **official rulebook**: from the publisher's site, or the publisher's file on the game's BGG page.
  Note the link and the page with the scoring rules.

## 4. Make the file

Copy a template:

- A base game: [templates/sheet-template.json](templates/sheet-template.json)
- An expansion: [templates/addon-template.json](templates/addon-template.json)

Save it as `sheets/<bgg_id>/bgg-<bgg_id>-<edition>.json`, where `<edition>` is `base` for a base game
and `addon` for an expansion. The `id` inside the file must match the file name, and `game.bgg_id` must
match the folder. Replace every CAPITALS placeholder, and delete template rows you don't need.

### The row types, in short

| Type | The player types | It scores |
|---|---|---|
| `points` | a number | that number (`subtracts: true` for a penalty) |
| `count` | how many | how many × `value` (`per: 3` means 1 per 3) |
| `table` | how many | the points in `table` for 0, 1, 2 ... |
| `sets` | how many of each of the `kinds` | full sets, looked up in `table` |
| `majority` | how many | a prize from `places` for 1st, 2nd ... against the other players |
| `check` | yes or no | `value` for yes (`missed` for no, `only_one` if only one player can have it) |
| `per_round` | a number each round | the sum |
| `formula` | nothing (uses other rows) | a small formula in `expr`, like `floor(coins / 3)` |
| `reference` | a number | nothing: only used for ties (`counts_toward_total: false`) |

Main game options: `win` (`highest`, `lowest`, `cooperative`, or a list like a target score),
`tiebreakers` (every tiebreak the rulebook lists, in its order, then `shared`), `players` (`min`, `max`,
`scoring`: `per_player`, `per_team` or `shared`), `sections` (headings, with `subtotal: true` for a running
total, and `end_of_game: true` for scoring done once the game is over, like bonus cards or final goals),
`knockout` and `outcome`. Every field is described in the rule file.

### The meta block

- `made_with`: your model's name, e.g. "Claude Opus 5.5, from the official rulebook"
- `reviewed`: `false`
- `notes`: "Not checked at a real table yet."
- `source_url`: the official rulebook link (the only link allowed in the file)
- `source_page`: the page number only, never rulebook text
- `license`: `CC0-1.0`; `updated`: today's date

## 5. Work out at least 2 examples by hand

Each entry in `tests` is a made-up player's row values and the total they should get. Work each total
out yourself from the rulebook, step by step, before running the checker. Never copy the checker's
answer back into the test. Use one ordinary game and one with the tricky rules (a penalty, a tie, a
bonus that only one player gets, the end-of-game bonuses). For an add-on, the totals are for the base
sheet and the expansion together.

## 6. Run the checker

```
python3 tools/check.py --write
```

Every sheet must say `ok`. If yours fails, fix the sheet (or your example, if your arithmetic was
wrong) and run it again. Commit `index.json` with your sheet.

## 7. Send it

1. Make a branch named `sheet/<bgg_id>-<short-name>`, e.g. `sheet/9209-ticket-to-ride`.
2. Commit only your sheet file and `index.json`.
3. Open one pull request for that game. In its description, write:
   - **Game:** the name and BGG number (and the base game, for an expansion)
   - **Rulebook:** the link and the page you used
   - **Examples:** what each worked example means in plain words ("a player with 3 routes and the
     longest road bonus: 31")
   - **Doubts:** any rule you weren't sure about, and how you chose
   - **Made with AI:** which model

Then stop. Don't merge it, and don't start another game in the same pull request.
