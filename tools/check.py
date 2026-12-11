#!/usr/bin/env python3
"""Check every Open Score Sheet in sheets/ and (re)build index.json.

Uses only the Python standard library, so anyone can run it:

    python3 tools/check.py            # check all sheets, fail if index.json is out of date
    python3 tools/check.py --write    # check all sheets and rewrite index.json
    python3 tools/check.py --block-word WORD   # add a word to the blocked list

An add-on sheet (format 0.3) is for an expansion: it names its base game's sheet
and lists the rows it adds, changes and hides. The checker lays it over the base
sheet and checks the combined sheet, the same way an app shows it.

For each sheet it checks the required fields, the block rules, the text and the
file location, then works out every worked example in "tests" (totals, section
subtotals, results and score bands) and compares them with the expected answers.
It is also a short, readable reference for how an app should add up a sheet.
"""
import ast
import copy
import hashlib
import json
import math
import operator
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORMATS = {"open-score-sheet/0.1", "open-score-sheet/0.2", "open-score-sheet/0.3", "open-score-sheet/0.4"}
CURRENT = "open-score-sheet/0.4"
ADDON_FORMATS = {"open-score-sheet/0.3", "open-score-sheet/0.4"}
TYPES = {"points", "count", "table", "sets", "majority", "check", "per_round", "formula", "reference"}
NEEDS = {"count": "value", "table": "table", "sets": "table", "majority": "places", "formula": "expr"}
WINS = {"highest", "lowest", "cooperative", "none"}
WIN_TYPES = WINS | {"target", "rounds_won", "best_round", "last_standing"}
RESULTS = {"won", "lost", "no_winner", "shared"}
TIES = {"split_down", "all_get", "skip_next", "none_get"}
MAINTAINERS = {"graberc"}  # GitHub accounts allowed to mark a sheet as verified
BLOCKED = ROOT / "tools" / "blocked-words.sha256"
# Longest text allowed in each place, so sheets stay short and readable on a phone.
LIMITS = {"label": 100, "title": 60, "name": 120, "edition": 200, "notes": 300, "author": 80,
          "made_with": 120, "icon": 60}
ICON = re.compile(r"^[a-z0-9-]+/[a-z0-9-]+$")  # game-icons.net "artist/icon", e.g. lorc/crossed-swords
LEET = str.maketrans("013457@$!", "oieastasi")


# ---------- text checks -------------------------------------------------------------------------

def word_hash(word):
    return hashlib.sha256(word.encode()).hexdigest()


def blocked_hashes():
    if not BLOCKED.exists():
        return set()
    return {ln.split()[0] for ln in BLOCKED.read_text().splitlines() if ln.strip() and not ln.startswith("#")}


def texts(sheet):
    """Every piece of text a player could see, as (where, kind, text)."""
    g = sheet.get("game", {})
    yield "game name", "name", g.get("name", "")
    yield "game edition", "edition", g.get("edition", "")
    for b in sheet.get("blocks", []):
        yield f"block '{b.get('id')}' label", "label", b.get("label", "")
        if "icon" in b:
            yield f"block '{b.get('id')}' icon", "icon", b["icon"]
        for k in b.get("kinds", []):
            yield f"block '{b.get('id')}' kind", "label", k
    for s in sheet.get("sections", []):
        yield "section title", "title", s.get("title", "")
    win = sheet.get("win")
    for w in win if isinstance(win, list) else []:
        yield "win condition label", "label", w.get("label", "")
    ko = sheet.get("knockout")
    if isinstance(ko, dict):
        yield "knockout label", "label", ko.get("label", "")
    out = sheet.get("outcome", {})
    for r in out.get("lose_reasons", []):
        yield "lose reason", "label", r
    for band in out.get("bands", []):
        yield "score band", "label", band.get("label", "")
    m = sheet.get("meta", {})
    for key in ("notes", "author", "made_with"):
        yield f"meta {key}", key, m.get(key, "")


def text_problems(sheet, blocked):
    errors = []
    for where, kind, text in texts(sheet):
        if not isinstance(text, str):
            continue
        if len(text) > LIMITS[kind]:
            errors.append(f"{where} is {len(text)} characters; keep it under {LIMITS[kind]}")
        if re.search(r"https?://|www\.|@[a-z0-9-]+\.[a-z]", text, re.I):
            errors.append(f"{where} has a link or email address; only meta.source_url may hold a link")
        if re.search(r"\d{3}[\s.-]?\d{3}[\s.-]?\d{4}", text):
            errors.append(f"{where} looks like it has a phone number")
        words = re.findall(r"[a-z]+", text.lower().translate(LEET))
        if any(word_hash(w) in blocked for w in words):
            errors.append(f"{where} has a word on the blocked list; please reword it")
    return errors


# ---------- adding up ---------------------------------------------------------------------------

def lookup(table, n):
    n = int(n)
    if n < 0:
        return 0
    return table[min(n, len(table) - 1)]


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.USub: operator.neg}
_FUNCS = {"floor": math.floor, "ceil": math.ceil, "max": max, "min": min,
          "when": lambda cond, yes, no: yes if cond else no}
_CMP = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
        ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge}


def formula(expr, names):
    """Safely work out a small formula: numbers, block ids, + - * / ( ), comparisons
    (== != < <= > >=), floor/ceil/max/min, and when(condition, then, otherwise)."""
    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.Name):
            if node.id not in names:
                raise ValueError(f"formula uses unknown block '{node.id}'")
            return names[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.operand))
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in _CMP:
            return 1 if _CMP[type(node.ops[0])](ev(node.left), ev(node.comparators[0])) else 0
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS:
            return _FUNCS[node.func.id](*[ev(a) for a in node.args])
        raise ValueError(f"formula has something not allowed: {ast.dump(node)[:60]}")
    return ev(ast.parse(expr, mode="eval"))


def raw(v):
    if isinstance(v, bool):
        return 1 if v else 0
    if isinstance(v, list):
        return sum(v)
    return v or 0


def entered(block, values):
    """What the player entered, or the row's default when they left it alone."""
    return values.get(block["id"], block.get("default", 0))


def majority_points(block, mine, others):
    """Your points for 'most of something' (or 'fewest', with "order": "fewest")."""
    places = block.get("places_by_players", {}).get(str(len(others) + 1), block["places"])
    ties = block.get("ties", "split_down")
    if block.get("order") == "fewest":
        mine, others = -mine, [-o for o in others]
    better = sum(1 for o in others if o > mine)
    tied = sum(1 for o in others if o == mine)
    if ties == "all_get":  # tied players share a place and the next player is not pushed down
        better = len({o for o in others if o > mine})
    if better >= len(places):
        return 0
    if tied == 0 or ties in ("all_get", "skip_next"):
        return places[better]
    if ties == "none_get":
        return 0
    shared = places[better:better + tied + 1]
    return math.floor(sum(shared) / (tied + 1))


def block_score(block, values, others):
    kind = block["type"]
    v = entered(block, values)
    if kind == "reference":
        return 0
    if kind == "points":
        return -abs(raw(v)) if block.get("subtracts") else raw(v)
    if kind == "count":
        n = raw(v)
        if block.get("per"):
            n = math.floor(n / block["per"])
        return n * block["value"]
    if kind == "table":
        return lookup(block["table"], raw(v))
    if kind == "sets":
        counts = v if isinstance(v, list) else [v]
        full = min(counts) if len(counts) == len(block["kinds"]) else 0
        return lookup(block["table"], full)
    if kind == "check":
        if v is False:  # an explicit "no": the missed value (e.g. a failed Tichu call)
            return block.get("missed", 0)
        return block.get("value", 0) if v else 0  # left blank scores nothing
    if kind == "per_round":
        return raw(v)
    if kind == "majority":
        return majority_points(block, raw(v), [raw(entered(block, o)) for o in others])
    if kind == "formula":
        names = {b["id"]: raw(entered(b, values)) for b in values.get("__blocks__", [])}
        names.update({k: raw(x) for k, x in values.items() if k != "__blocks__"})
        return formula(block["expr"], names)
    raise ValueError(f"unknown block type {kind}")


def counts(block):
    return block["type"] != "reference" and block.get("counts_toward_total", True)


def score_blocks(sheet, blocks, values, others=()):
    values = dict(values, __blocks__=sheet["blocks"])
    return sum(block_score(b, values, others) for b in blocks if counts(b))


def total(sheet, values, others=(), out=False):
    ko = sheet.get("knockout")
    if out and isinstance(ko, dict) and ko.get("scores_zero"):
        return 0
    return score_blocks(sheet, sheet["blocks"], values, others)


def band_for(sheet, score):
    for band in sheet.get("outcome", {}).get("bands", []):
        if band.get("min", -math.inf) <= score <= band.get("max", math.inf):
            return band["label"]
    return None


# ---------- checking one sheet ------------------------------------------------------------------

def win_problems(sheet):
    win = sheet["win"]
    if isinstance(win, str):
        return [] if win in WINS else [f"win must be one of {sorted(WINS)}, or a list of win conditions"]
    if not isinstance(win, list) or not win:
        return ["win must be a word or a list of win conditions"]
    errors = []
    for w in win:
        if w.get("type") not in WIN_TYPES:
            errors.append(f"win condition type must be one of {sorted(WIN_TYPES)}")
        if w.get("type") == "target" and not isinstance(w.get("target"), (int, float)):
            errors.append("a 'target' win condition needs a target score")
    return errors


def structure_problems(sheet, path):
    errors = []
    if sheet["format"] not in FORMATS:
        errors.append(f"format must be one of {sorted(FORMATS)}")
    errors += win_problems(sheet)
    if path.stem != sheet["id"]:
        errors.append(f"file name must be the sheet id: {sheet['id']}.json")
    bgg = sheet["game"].get("bgg_id")
    if bgg is not None and path.parent.name != str(bgg):
        errors.append(f"file must sit in sheets/{bgg}/")
    if not sheet["blocks"] and "outcome" not in sheet:
        errors.append("a sheet needs at least one block, or an outcome (for a game with no points)")
    ids = set()
    for b in sheet["blocks"]:
        bid = b.get("id", "?")
        if bid in ids:
            errors.append(f"block id '{bid}' used twice")
        ids.add(bid)
        if b.get("type") not in TYPES:
            errors.append(f"block '{bid}': type must be one of {sorted(TYPES)}")
        elif b["type"] in NEEDS and NEEDS[b["type"]] not in b:
            errors.append(f"block '{bid}': a {b['type']} block needs '{NEEDS[b['type']]}'")
        if not b.get("label"):
            errors.append(f"block '{bid}': needs a label")
        if "icon" in b and not ICON.match(str(b["icon"])):
            errors.append(f"block '{bid}': icon must be a game-icons.net name like 'lorc/crossed-swords'")
        if "ties" in b and b["ties"] not in TIES:
            errors.append(f"block '{bid}': ties must be one of {sorted(TIES)}")
        if "chips" in b and not all(isinstance(c, (int, float)) for c in b["chips"]):
            errors.append(f"block '{bid}': chips must be numbers")
        if b.get("per") is not None and not (isinstance(b["per"], (int, float)) and b["per"] > 0):
            errors.append(f"block '{bid}': per must be a number above 0")
        if "end_of_game" in b and not isinstance(b["end_of_game"], bool):
            errors.append(f"block '{bid}': end_of_game must be true or false")
    section_ids = set()
    for s in sheet.get("sections", []):
        if "id" in s:
            section_ids.add(s["id"])
        if "end_of_game" in s and not isinstance(s["end_of_game"], bool):
            errors.append(f"section '{s.get('title')}': end_of_game must be true or false")
        for bid in s.get("blocks", []):
            if bid not in ids:
                errors.append(f"section '{s.get('title')}' names unknown block '{bid}'")
    for t in sheet.get("tiebreakers", []):
        if "block" in t and t["block"] not in ids:
            errors.append(f"tiebreaker names unknown block '{t['block']}'")
    out = sheet.get("outcome", {})
    if any(r not in RESULTS for r in out.get("results", [])):
        errors.append(f"outcome results must be from {sorted(RESULTS)}")
    return errors, ids, section_ids


def test_problems(sheet, ids, section_ids):
    errors = []
    tests = sheet.get("tests", [])
    if not tests:
        errors.append("needs at least one worked example in 'tests'")
    out = sheet.get("outcome", {})
    sections = {s["id"]: s for s in sheet.get("sections", []) if "id" in s}
    blocks = {b["id"]: b for b in sheet["blocks"]}
    for i, t in enumerate(tests, 1):
        for bid in t["values"]:
            if bid not in ids:
                errors.append(f"test {i}: unknown block '{bid}'")
        for b in sheet["blocks"]:
            v = t["values"].get(b["id"])
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                if "min" in b and v < b["min"] or "max" in b and v > b["max"]:
                    errors.append(f"test {i}: '{b['id']}' = {v} is outside its min/max")
        if t.get("out") and not sheet.get("knockout"):
            errors.append(f"test {i}: a player is out, but the sheet has no knockout switch")
        if "result" in t and t["result"] not in out.get("results", RESULTS):
            errors.append(f"test {i}: result '{t['result']}' is not one of the sheet's outcome results")
        if "reason" in t and t["reason"] not in out.get("lose_reasons", []):
            errors.append(f"test {i}: reason '{t['reason']}' is not one of the sheet's lose reasons")
        try:
            got = total(sheet, t["values"], t.get("others", []), t.get("out", False))
            for sid, want in t.get("subtotals", {}).items():
                if sid not in sections:
                    errors.append(f"test {i}: unknown section '{sid}'")
                    continue
                sub = score_blocks(sheet, [blocks[b] for b in sections[sid]["blocks"]], t["values"],
                                   t.get("others", []))
                if abs(sub - want) > 1e-9:
                    errors.append(f"test {i}: section '{sid}' adds up to {sub:g}, expected {want:g}")
        except Exception as e:  # noqa: BLE001
            errors.append(f"test {i}: could not add up: {e}")
            continue
        if "total" in t and abs(got - t["total"]) > 1e-9:
            errors.append(f"test {i}: adds up to {got:g}, expected {t['total']:g}")
        if "band" in t and band_for(sheet, got) != t["band"]:
            errors.append(f"test {i}: score {got:g} falls in band '{band_for(sheet, got)}', expected '{t['band']}'")
    return errors


# ---------- expansion add-ons --------------------------------------------------------------------

REPLACES = ("win", "tiebreakers", "outcome", "knockout")  # an add-on's own value replaces the base's


def find_sheet(sheet_id):
    hits = list((ROOT / "sheets").glob(f"*/{sheet_id}.json"))
    return hits[0] if hits else None


def apply_addon(base, addon):
    """Lay an add-on over its base sheet. Returns (combined sheet, problems).

    This is exactly what an app does when a player turns an expansion on:
    hide rows, change rows, add the new rows (and sections) at the end, and take
    the add-on's players, win, tiebreakers, outcome and knockout where it gives them.
    """
    errors = []
    a = addon["addon"]
    sheet = copy.deepcopy(base)
    for k in ("format", "id", "game", "meta", "tests"):
        if k in addon:
            sheet[k] = copy.deepcopy(addon[k])
    sheet.pop("$schema", None)
    sheet["players"] = {**base.get("players", {}), **addon.get("players", {})}
    for k in REPLACES:
        if k in addon:
            sheet[k] = copy.deepcopy(addon[k])
    base_ids = {b["id"] for b in base.get("blocks", [])}
    hides = set(a.get("hides", []))
    for bid in sorted(hides - base_ids):
        errors.append(f"add-on hides '{bid}', but the base sheet has no such row")
    changes = {}
    for c in a.get("changes", []):
        bid = c.get("id")
        if bid not in base_ids:
            errors.append(f"add-on changes '{bid}', but the base sheet has no such row")
        elif bid in hides:
            errors.append(f"add-on both changes and hides '{bid}'")
        else:
            changes[bid] = c
    blocks = []
    for b in sheet.get("blocks", []):
        if b["id"] in hides:
            continue
        blocks.append({**b, **changes.get(b["id"], {})})
    for b in a.get("adds", []):
        if b.get("id") in base_ids:
            errors.append(f"add-on adds '{b.get('id')}', but the base sheet already has a row with that id")
        blocks.append(copy.deepcopy(b))
    sheet["blocks"] = blocks
    sections = []
    for s in sheet.get("sections", []):
        sections.append({**s, "blocks": [x for x in s.get("blocks", []) if x not in hides]})
    sheet["sections"] = sections + copy.deepcopy(a.get("sections", []))
    if not sheet["sections"]:
        del sheet["sections"]
    for t in sheet.get("tiebreakers", []):
        if t.get("block") in hides:
            errors.append(f"tiebreaker uses '{t['block']}', which the add-on hides: give the add-on its own tiebreakers")
    return sheet, errors


def addon_problems(addon):
    errors = [f"missing '{k}'" for k in ("format", "id", "game", "addon", "tests") if k not in addon]
    if errors:
        return None, errors
    if addon["format"] not in ADDON_FORMATS:
        errors.append("an add-on sheet needs format open-score-sheet/0.3 or newer")
    if "blocks" in addon:
        errors.append("an add-on lists rows under addon.adds / changes / hides, not 'blocks'")
    a = addon["addon"]
    if not any(a.get(k) for k in ("adds", "changes", "hides")) and "players" not in addon:
        errors.append("an add-on must add, change or hide at least one row, or change the player count")
    base_path = find_sheet(a.get("base", ""))
    if base_path is None:
        return None, errors + [f"base sheet '{a.get('base')}' is not in the library"]
    base = json.loads(base_path.read_text(encoding="utf-8"))
    if "addon" in base:
        return None, errors + ["the base sheet is itself an add-on: point at the base game's sheet"]
    bgg = base["game"].get("bgg_id")
    if a.get("base_bgg_id") is not None and a["base_bgg_id"] != bgg:
        errors.append(f"addon.base_bgg_id is {a['base_bgg_id']}, but the base sheet is for BGG game {bgg}")
    sheet, more = apply_addon(base, addon)
    return sheet, errors + more


def check(path):
    try:
        sheet = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return None, [f"not valid JSON: {e}"]
    if "addon" in sheet:
        combined, errors = addon_problems(sheet)
        if combined is None or errors:
            return sheet, errors
        more, ids, section_ids = structure_problems(combined, path)
        more += text_problems(combined, blocked_hashes())
        if more:
            return sheet, more
        return sheet, test_problems(combined, ids, section_ids)
    errors = [f"missing '{k}'" for k in ("format", "id", "game", "win", "blocks") if k not in sheet]
    if errors:
        return sheet, errors
    errors, ids, section_ids = structure_problems(sheet, path)
    errors += text_problems(sheet, blocked_hashes())
    if errors:
        return sheet, errors
    return sheet, test_problems(sheet, ids, section_ids)


# ---------- whole library -----------------------------------------------------------------------

def changed_sheets(base):
    """Sheets added or changed since the given git commit (used on pull requests)."""
    out = subprocess.run(["git", "diff", "--name-only", "--diff-filter=AM", f"{base}...HEAD", "--", "sheets/"],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return {ROOT / p for p in out.split()}


# What someone who isn't a maintainer may change in a pull request: sheets (no deleting) and the work lists.
# Everything else (this checker, the format, templates, docs, GitHub settings) only a maintainer changes.
OPEN_PATHS = ("sheets/", "work-lists/", "index.json")


def outside_changes(base):
    """Files a non-maintainer's pull request may not touch: deletions of sheets, and anything outside OPEN_PATHS."""
    out = subprocess.run(["git", "diff", "--name-status", f"{base}...HEAD"],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout
    bad = []
    for line in out.splitlines():
        status, *paths = line.split("\t")
        for path in paths:
            if not path.startswith(OPEN_PATHS):
                bad.append(f"{path}: only a maintainer can change this file")
            elif status.startswith("D") and path.startswith("sheets/"):
                bad.append(f"{path}: only a maintainer can delete a sheet")
    return sorted(set(bad))


def main():
    if "--block-word" in sys.argv:
        word = sys.argv[sys.argv.index("--block-word") + 1].lower().translate(LEET)
        with BLOCKED.open("a") as f:
            f.write(word_hash(word) + "\n")
        print("added to the blocked list (stored only as a fingerprint, not the word itself)")
        return 0
    write = "--write" in sys.argv
    # On a pull request, GitHub tells us who sent it. Only maintainers may mark a sheet verified.
    author, base = os.environ.get("PR_AUTHOR"), os.environ.get("PR_BASE")
    guarded = changed_sheets(base) if author and base and author not in MAINTAINERS else set()
    entries, failed = [], 0
    if author and base and author not in MAINTAINERS:
        for problem in outside_changes(base):
            failed += 1
            print(f"FAIL {problem}")
    for path in sorted((ROOT / "sheets").glob("*/*.json")):
        sheet, errors = check(path)
        rel = path.relative_to(ROOT).as_posix()
        if errors:
            failed += 1
            print(f"FAIL {rel}")
            for e in errors:
                print(f"     - {e}")
            continue
        meta = sheet.get("meta", {})
        if path in guarded and meta.get("reviewed"):
            failed += 1
            print(f"FAIL {rel}")
            print('     - only a maintainer can mark a sheet verified: set "reviewed": false;'
                  " it will be verified after someone plays it")
            continue
        # Every sheet in the library passes its worked examples, so it is at least "checked".
        badge = "verified" if meta.get("reviewed") else "checked"
        print(f"ok   {rel}  ({len(sheet.get('tests', []))} worked examples, {badge})")
        g = sheet["game"]
        entry = {"id": sheet["id"], "name": g["name"], "bgg_id": g.get("bgg_id"),
                 "edition": g.get("edition"), "path": rel, "format": sheet["format"],
                 "kind": "addon" if "addon" in sheet else "sheet",
                 "updated": meta.get("updated"), "badge": badge,
                 "reviewed": meta.get("reviewed", False)}
        if "addon" in sheet:
            entry["base"] = sheet["addon"]["base"]
        entries.append(entry)
    index = {"format": CURRENT, "count": len(entries), "sheets": entries}
    text = json.dumps(index, indent=2, ensure_ascii=False) + "\n"
    index_path = ROOT / "index.json"
    if write:
        index_path.write_text(text, encoding="utf-8")
        print(f"wrote index.json ({len(entries)} sheets)")
    elif not index_path.exists() or index_path.read_text(encoding="utf-8") != text:
        if base:
            # A pull request needn't rebuild it: GitHub rebuilds index.json on main after the merge.
            print("note index.json will be rebuilt automatically after this is merged")
        else:
            print("FAIL index.json is out of date: run  python3 tools/check.py --write")
            failed += 1
    print(f"\n{len(entries)} sheets passed, {failed} problem(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
