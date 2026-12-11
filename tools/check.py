#!/usr/bin/env python3
"""Check every Open Score Sheet in sheets/ and (re)build index.json.

Uses only the Python standard library, so anyone can run it:

    python3 tools/check.py            # check all sheets, fail if index.json is out of date
    python3 tools/check.py --write    # check all sheets and rewrite index.json

For each sheet it checks the required fields, the block rules and the file
location, then adds up every worked example in "tests" and compares the total.
"""
import ast
import hashlib
import json
import os
import re
import subprocess
import math
import operator
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORMAT = "open-score-sheet/0.1"
TYPES = {"points", "count", "table", "sets", "majority", "check", "per_round", "formula"}
NEEDS = {"count": "value", "table": "table", "sets": "table", "majority": "places", "formula": "expr"}
WINS = {"highest", "lowest", "cooperative", "none"}
MAINTAINERS = {"graberc"}  # GitHub accounts allowed to mark a sheet as verified
BLOCKED = ROOT / "tools" / "blocked-words.sha256"
# Longest text allowed in each place, so sheets stay short and readable on a phone.
LIMITS = {"label": 100, "title": 60, "name": 120, "edition": 200, "notes": 300, "author": 80, "made_with": 120}
LEET = str.maketrans("013457@$!", "oieastasi")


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
        for k in b.get("kinds", []):
            yield f"block '{b.get('id')}' kind", "label", k
    for s in sheet.get("sections", []):
        yield "section title", "title", s.get("title", "")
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
        words = re.findall(r"[a-z]+", text.lower().translate(LEET))
        if any(word_hash(w) in blocked for w in words):
            errors.append(f"{where} has a word on the blocked list; please reword it")
    return errors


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


def majority_points(block, mine, others):
    places, ties = block["places"], block.get("ties", "split_down")
    better = sum(1 for o in others if o > mine)
    tied = sum(1 for o in others if o == mine)
    if better >= len(places):
        return 0
    if tied == 0 or ties == "all_get":
        return places[better]
    if ties == "none_get":
        return 0
    shared = places[better:better + tied + 1]
    return math.floor(sum(shared) / (tied + 1))


def block_score(block, values, others):
    bid, kind = block["id"], block["type"]
    v = values.get(bid, 0)
    if kind == "points":
        return raw(v)
    if kind == "count":
        return raw(v) * block["value"]
    if kind == "table":
        return lookup(block["table"], raw(v))
    if kind == "sets":
        counts = v if isinstance(v, list) else [v]
        full = min(counts) if len(counts) == len(block["kinds"]) else 0
        return lookup(block["table"], full)
    if kind == "check":
        return block.get("value", 0) if v else 0
    if kind == "per_round":
        return raw(v)
    if kind == "majority":
        return majority_points(block, raw(v), [raw(o.get(bid, 0)) for o in others])
    if kind == "formula":
        return formula(block["expr"], {k: raw(x) for k, x in values.items()})
    raise ValueError(f"unknown block type {kind}")


def total(sheet, values, others=()):
    return sum(block_score(b, values, others) for b in sheet["blocks"]
               if b.get("counts_toward_total", True))


def check(path):
    errors = []
    try:
        sheet = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return None, [f"not valid JSON: {e}"]
    for key in ("format", "id", "game", "win", "blocks"):
        if key not in sheet:
            errors.append(f"missing '{key}'")
    if errors:
        return sheet, errors
    if sheet["format"] != FORMAT:
        errors.append(f"format must be '{FORMAT}'")
    if sheet["win"] not in WINS:
        errors.append(f"win must be one of {sorted(WINS)}")
    if path.stem != sheet["id"]:
        errors.append(f"file name must be the sheet id: {sheet['id']}.json")
    bgg = sheet["game"].get("bgg_id")
    if bgg is not None and path.parent.name != str(bgg):
        errors.append(f"file must sit in sheets/{bgg}/")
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
    for s in sheet.get("sections", []):
        for bid in s.get("blocks", []):
            if bid not in ids:
                errors.append(f"section '{s.get('title')}' names unknown block '{bid}'")
    for t in sheet.get("tiebreakers", []):
        if "block" in t and t["block"] not in ids:
            errors.append(f"tiebreaker names unknown block '{t['block']}'")
    errors += text_problems(sheet, blocked_hashes())
    if errors:
        return sheet, errors
    tests = sheet.get("tests", [])
    if not tests:
        errors.append("needs at least one worked example in 'tests'")
    for i, t in enumerate(tests, 1):
        for bid in t["values"]:
            if bid not in ids:
                errors.append(f"test {i}: unknown block '{bid}'")
        for b in sheet["blocks"]:
            v = t["values"].get(b["id"])
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                if "min" in b and v < b["min"] or "max" in b and v > b["max"]:
                    errors.append(f"test {i}: '{b['id']}' = {v} is outside its min/max")
        try:
            got = total(sheet, t["values"], t.get("others", []))
        except Exception as e:  # noqa: BLE001
            errors.append(f"test {i}: could not add up: {e}")
            continue
        if abs(got - t["total"]) > 1e-9:
            errors.append(f"test {i}: adds up to {got:g}, expected {t['total']:g}")
    return sheet, errors


def changed_sheets(base):
    """Sheets added or changed since the given git commit (used on pull requests)."""
    out = subprocess.run(["git", "diff", "--name-only", "--diff-filter=AM", f"{base}...HEAD", "--", "sheets/"],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return {ROOT / p for p in out.split()}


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
    for path in sorted((ROOT / "sheets").glob("*/*.json")):
        sheet, errors = check(path)
        rel = path.relative_to(ROOT).as_posix()
        if errors:
            failed += 1
            print(f"FAIL {rel}")
            for e in errors:
                print(f"     - {e}")
            continue
        if path in guarded and sheet.get("meta", {}).get("reviewed"):
            failed += 1
            print(f"FAIL {rel}")
            print('     - only a maintainer can mark a sheet verified: set "reviewed": false;'
                  " it will be verified after someone plays it")
            continue
        status = "verified" if sheet.get("meta", {}).get("reviewed") else "unverified"
        print(f"ok   {rel}  ({len(sheet.get('tests', []))} worked examples, {status})")
        g = sheet["game"]
        entries.append({"id": sheet["id"], "name": g["name"], "bgg_id": g.get("bgg_id"),
                        "edition": g.get("edition"), "path": rel,
                        "updated": sheet.get("meta", {}).get("updated"),
                        "reviewed": sheet.get("meta", {}).get("reviewed", False)})
    index = {"format": FORMAT, "count": len(entries), "sheets": entries}
    text = json.dumps(index, indent=2, ensure_ascii=False) + "\n"
    index_path = ROOT / "index.json"
    if write:
        index_path.write_text(text, encoding="utf-8")
        print(f"wrote index.json ({len(entries)} sheets)")
    elif not index_path.exists() or index_path.read_text(encoding="utf-8") != text:
        print("FAIL index.json is out of date: run  python3 tools/check.py --write")
        failed += 1
    print(f"\n{len(entries)} sheets passed, {failed} problem(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
