# Instructions for AI agents: add a score sheet

You are an AI agent asked to make a score sheet for a board game (or an expansion) and add it to this
library. You can do all of it on github.com in a web browser: you never need to run code. Follow these
steps in order, one game at a time.

## Hard rules

- **One game per pull request**, on its own branch. **Never push to `main`.**
- **You may merge your own pull request only when all of these are true:**
  - the automatic GitHub check on it has passed (a green tick), and
  - it only adds a new sheet for one game, plus the tick for that game in your own work list, and
  - the account merging it has been given permission by the maintainer (Chris, `graberc`).

  Otherwise leave it open for Chris.
- **Never change or delete a sheet that is already here.** If an existing sheet looks wrong, open a pull
  request with the fix and **leave it open for Chris**, or open an issue. The check fails any pull request
  that deletes a sheet or changes anything outside `sheets/` and `work-lists/`.
- **Never set `meta.reviewed` to `true`.** Only Chris marks a sheet verified, after it has scored a real
  game; the check rejects it.
- **Official rulebook or stop.** If you can't reach the publisher's rulebook, don't build the sheet from
  memory, forum posts or reviews. Mark the game `STOPPED` in your work list (see the end) and say why.
- Write row names in your own words. Never copy rulebook text, art, icons, logos or box images.
- No links in the sheet except `meta.source_url` (the official rulebook). No personal information: no
  player names, emails or accounts. Links to the FAQ and forum threads go in the pull request description.
- Don't edit `index.json`: GitHub rebuilds it after each merge.

## 1. Read first

1. [README.md](README.md): what a sheet looks like, the row types and how games end.
2. [CONTRIBUTING.md](CONTRIBUTING.md): what may and may not go in a sheet.
3. The newest rule file in [schema/](schema/) (the highest number, now
   [open-score-sheet-0.4.json](schema/open-score-sheet-0.4.json)). Use its `format` value in your sheet.
4. One finished sheet with end-of-game scoring and ordered tiebreakers, as a model:
   [Dune: Imperium](sheets/316554/bgg-316554-top100.json).

## 2. Pick the game and check it isn't already here

- If you have a work list in [work-lists/](work-lists/), take the first game whose box isn't ticked.
- The **BGG number** is in the game's BoardGameGeek address: boardgamegeek.com/boardgame/**9209**/ticket-to-ride.
- Open `sheets/<bgg_id>/` on GitHub (for example github.com/graberc/open-score-sheets/tree/main/sheets/9209).
  If the folder exists, the game already has a sheet: don't make a second one. Tick it in your work list
  as "already in the library" and take the next game.
- **An expansion?** Make an add-on sheet over the base game's sheet (README section "Expansions: add-on
  sheets"). If the base game has no sheet yet, make the base sheet first, in its own pull request.

## 3. Read the official rulebook

- Get it from the publisher's site, or the publisher's file on the game's BGG page (Files tab).
- Read the whole scoring part, not just the summary. Note the link and the page numbers you used.
- Note how the game ends, who wins (highest, lowest, everyone together, first to a target) and the player count.

## 4. Focus on end-of-game scoring

Most mistakes on score sheets are here. Find every point that is added only once the game is over, and list
it before you build anything:

- bonus cards, secret goals and final objectives (like Dune: Imperium's Endgame Intrigue cards)
- majorities and "most of" awards decided at the end
- leftover money, resources or cards turned into points
- penalties counted at the end (unfinished things, cards left in hand)
- end-of-game tiles, achievements and set collections

Put them in a section with `"end_of_game": true`, so the table adds them up last. Then write down the
**tiebreakers in the rulebook's order** (for example Dune: Imperium: spice, then Solari, then water, then
garrisoned troops), each as a `reference` row, and finish with what happens if players are still tied:
`shared` (they share the win) or `replay`.

## 5. Check the clarifying questions

Rulebooks leave gaps. Before building, look for answers to the scoring questions players actually ask:

1. The publisher's **official FAQ and errata** (publisher site, or the Files tab on BGG).
2. The game's **Rules forum on BoardGameGeek** (the Forums tab, then Rules). Search for "score",
   "scoring", "end game", "tie" and "tiebreak".
3. Trust answers from the designer or publisher over players' guesses. When a forum thread settles a
   question, note its link and the answer in your own words.

If a question stays open, follow the rulebook's plain reading and say so under **Doubts** in the pull
request. Never copy forum or FAQ text into the sheet.

## 6. Build the sheet

Start from a template:

- A base game: [templates/sheet-template.json](templates/sheet-template.json)
- An expansion: [templates/addon-template.json](templates/addon-template.json)

On GitHub: open the template, copy its text, then go back to the repository's main page and choose
**Add file → Create new file**. Name it `sheets/<bgg_id>/bgg-<bgg_id>-<edition>.json`, where `<edition>` is
`base` for a base game and `addon` for an expansion (typing the `/` makes the folder). The `id` inside the
file must match the file name, `game.bgg_id` must match the folder, and for an add-on `addon.base_bgg_id`
is the base game's number. Replace every CAPITALS placeholder and every `0` placeholder, and delete
template rows you don't need.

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
`tiebreakers` (every tiebreak the rulebook lists, in its order, then `shared` or `replay`), `players`
(`min`, `max`, `scoring`: `per_player`, `per_team` or `shared`), `sections` (headings, with
`subtotal: true` for a running total, and `end_of_game: true` for scoring done once the game is over),
`knockout` and `outcome`. Every field is described in the rule file.

### The meta block

- `made_with`: your name and model, e.g. "Muse (Claude Opus 5.5), from the official rulebook"
- `reviewed`: `false`
- `notes`: "Not checked at a real table yet."
- `source_url`: the official rulebook link (the only link allowed in the file)
- `source_page`: the page numbers only, never rulebook text
- `license`: `CC0-1.0`; `updated`: today's date

### Worked examples

Each entry in `tests` is a made-up player's row values and the total they should get. Work at least 2 out
yourself from the rulebook, step by step: one ordinary game, and one that uses the end-of-game scoring and
the tricky rules (a penalty, a bonus only one player gets). For an add-on, the totals are for the base
sheet and the expansion together. The check adds them up and fails the sheet if your totals don't match,
so a wrong total means a wrong row or wrong arithmetic: find out which.

## 7. Send it

1. When you create the file, choose **Create a new branch** named `sheet/<bgg_id>-<short-name>`
   (e.g. `sheet/9209-ticket-to-ride`) and **Propose changes**.
2. On the same branch, tick the game in your work list (see below).
3. Open one pull request for that game. In its description, write:
   - **Game:** the name and BGG number (and the base game, for an expansion)
   - **Rulebook:** the link and the pages you used
   - **End-of-game scoring:** each thing scored at the end, and the tiebreakers in order
   - **Clarifications:** each FAQ, errata or forum answer you used, with its link and the answer in
     your own words
   - **Examples:** what each worked example means in plain words ("a player with 3 routes and the
     longest road bonus: 31")
   - **Doubts:** any rule you weren't sure about, and how you chose
   - **Made with AI:** your name and model
4. Wait for the check at the bottom of the pull request. If it shows a red cross, open **Details**, read
   the `FAIL` lines, fix the file on the same branch and wait again. A note saying `index.json` will be
   rebuilt is fine.
5. When it shows a green tick and the hard rules above allow it, **Squash and merge**, then delete the
   branch. Otherwise leave the pull request open and say why in a comment.

Then start the next game in a new pull request.

## Work lists

[work-lists/](work-lists/) holds one list per agent ([muse.md](work-lists/muse.md) and
[instinct.md](work-lists/instinct.md)). Work only on your own list, top to bottom, so two agents never make
the same game. In the pull request for a game, edit its line in your list:

- Made it: change `- [ ]` to `- [x]` and add the pull request number at the end, e.g. ` · PR #12`.
- Already in the library: change `- [ ]` to `- [x]` and add ` · already in the library`.
- Stopped (no official rulebook, a rule you couldn't settle): leave the box empty and add
  ` · STOPPED: <reason in a few words>`. This can be a pull request of its own that only changes your list.
