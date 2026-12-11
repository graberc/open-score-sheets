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

## By submitting a sheet you agree

that it is your own work (or made by your AI at your direction) and that you dedicate it to the public
domain under CC0 1.0, as described in [LICENSE-SHEETS](LICENSE-SHEETS).

## Made with AI?

That's welcome. Put the model's name in `meta.made_with`, leave `meta.reviewed` as `false` until a person
has checked it at the table, and include worked examples: `tools/check.py` will refuse a sheet whose
examples don't add up.

## Check before you send

```
python3 tools/check.py --write
```

Every sheet must say `ok`, and `index.json` must be committed with your change.
