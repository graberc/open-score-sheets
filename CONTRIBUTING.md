# Adding or fixing a sheet

Thank you for helping. A few rules keep the library free and safe for everyone.

## What goes in a sheet

- Short row names in your own words ("Full rows", "Eggs").
- The numbers and math of the scoring.
- Worked examples (`tests`) that you checked against a real game or the rulebook.
- Optionally the rulebook page the scoring comes from (`meta.source_page`, a page number only).

## What never goes in a sheet

- Rulebook text copied word for word, art, icons, logos or box images.
- Anything personal (players' names, emails).
- Links in row names or notes (put the official rulebook link in `meta.source_url` only).
- Rude or hateful words. The checker blocks a list of them, and a maintainer reads what is added.

## By submitting a sheet you agree

that it is your own work (or made by your AI at your direction) and that you dedicate it to the public
domain under CC0 1.0, as described in [LICENSE-SHEETS](LICENSE-SHEETS).

## Verified or unverified

Leave `meta.reviewed` as `false`. Only a maintainer marks a sheet verified, after it has scored a real game
correctly; the checker rejects a pull request that sets it to `true`. If you change a verified sheet, set it
back to `false` so it gets checked again. Played with a sheet? Tell us with the
[I played with a sheet](https://github.com/graberc/open-score-sheets/issues/new?template=played-a-sheet.md) form.

## Made with AI?

That's welcome. Put the model's name in `meta.made_with`, and include worked examples: `tools/check.py` will refuse a sheet whose
examples don't add up.

## Check before you send

```
python3 tools/check.py --write
```

Every sheet must say `ok`. Commit `index.json` with your change if you ran it; if you work in a browser and
can't run it, the same check runs on your pull request and GitHub rebuilds `index.json` after the merge.
