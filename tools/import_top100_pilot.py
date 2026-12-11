#!/usr/bin/env python3
"""One-time import of Chris Graber's "BGG Top 100 scoring pilot" (schema score-sheet/v0.53)
into Open Score Sheet files. Kept so the conversion can be re-run if the pilot is updated.

    python3 tools/import_top100_pilot.py <path to BGG-Top100-Scoring-Pilot-v0.1.json>
    python3 tools/check.py --write

Only competitive sheets scored per player are imported. Each sheet becomes
sheets/<bgg_id>/bgg-<bgg_id>-top100.json, marked "reviewed": false.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = "https://raw.githubusercontent.com/graberc/open-score-sheets/main/schema/open-score-sheet-0.1.json"
NOTE = "Not checked at a real table yet. Made with AI from the rulebook; its worked examples add up."
OUTCOMES = {"shared_victory": "shared"}


def lit(v):
    if isinstance(v, bool):
        return "1" if v else "0"
    return repr(v)


def expr(n):
    if not isinstance(n, dict):
        return lit(n)
    if "field" in n:
        return n["field"]
    op, a = n["op"], n["args"]
    if op == "add":
        return "(" + " + ".join(expr(x) for x in a) + ")"
    if op == "multiply":
        return "(" + " * ".join(expr(x) for x in a) + ")"
    if op == "floor_divide":
        return f"floor({expr(a[0])} / {expr(a[1])})"
    if op == "maximum":
        return "max(" + ", ".join(expr(x) for x in a) + ")"
    if op == "if_equal":
        return f"when({expr(a[0])} == {expr(a[1])}, {expr(a[2])}, {expr(a[3])})"
    raise ValueError(f"unknown op {op}")


def fields_in(n, out):
    if isinstance(n, dict):
        if "field" in n:
            out.append(n["field"])
        for x in n.get("args", []):
            fields_in(x, out)
    return out


def num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def convert(g):
    fields = {f["id"]: f for f in g["fields"]}
    terms = g["total"]["args"] if g["total"].get("op") == "add" else [g["total"]]
    direct, checks, counts, formulas = set(), {}, {}, []
    for t in terms:
        if "field" in t:
            direct.add(t["field"])
        elif t.get("op") == "multiply" and len(t["args"]) == 2 and \
                sum(isinstance(x, dict) and "field" in x for x in t["args"]) == 1 and sum(num(x) for x in t["args"]) == 1:
            f = next(x["field"] for x in t["args"] if isinstance(x, dict) and "field" in x)
            if f in counts or f in direct:
                formulas.append(t)
            else:
                counts[f] = next(x for x in t["args"] if num(x))
        elif t.get("op") == "if_equal" and "field" in t["args"][0] and \
                fields[t["args"][0]["field"]]["type"] == "boolean" and t["args"][1] in (True, 1) and \
                num(t["args"][2]) and t["args"][3] == 0 and t["args"][0]["field"] not in checks:
            checks[t["args"][0]["field"]] = t["args"][2]
        else:
            formulas.append(t)

    order = [fid for s in g["sheet"].get("sections", []) for fid in s.get("field_order", [])]
    order += [fid for fid in fields if fid not in order]
    blocks = []
    for fid in order:
        f = fields[fid]
        b = {"id": fid, "label": f["label"]}
        if f["type"] == "boolean":
            b["type"] = "check"
            b["value"] = checks.get(fid, 1)
            counted = fid in checks
        elif fid in counts:
            b["type"] = "count"
            b["value"] = counts[fid]
            counted = True
        else:
            b["type"] = "points"
            counted = fid in direct
        if "minimum" in f:
            b["min"] = f["minimum"]
        if "maximum" in f:
            b["max"] = f["maximum"]
        if not counted:
            b["counts_toward_total"] = False
        blocks.append(b)
    for i, t in enumerate(formulas, 1):
        used = list(dict.fromkeys(fields_in(t, [])))
        label = "Score" if len(terms) == 1 else "Points from " + ", ".join(fields[u]["label"] for u in used)
        if len(label) > 80:
            label = label[:77] + "..."
        blocks.append({"id": f"calc_{i}" if len(formulas) > 1 else "calc", "label": label,
                       "type": "formula", "expr": expr(t)})

    sections = []
    for s in g["sheet"].get("sections", []):
        ids = [x for x in s.get("field_order", []) if x in fields]
        if ids:
            sections.append({"title": s["title"], "blocks": ids})
    calc_ids = [b["id"] for b in blocks if b["type"] == "formula"]
    if calc_ids:
        sections.append({"title": "Calculated", "blocks": calc_ids})

    ties = []
    for t in g.get("tiebreakers", []):
        if "field" in t:
            ties.append({"block": t["field"], "order": "least" if t.get("direction") == "ascending" else "most"})
        elif t.get("outcome") in OUTCOMES:
            ties.append({"outcome": OUTCOMES[t["outcome"]]})

    src = g["sources"][0] if g.get("sources") else {}
    meta = {"author": "Chris Graber", "made_with": "AI (BGG Top 100 scoring pilot, score-sheet v0.53)",
            "license": "CC0-1.0", "updated": "2026-12-11", "reviewed": False, "notes": NOTE}
    if src.get("pdf_page"):
        meta["source_page"] = f"PDF page {src['pdf_page']}" + (f", {src['section']}" if src.get("section") else "")
    if src.get("url"):
        meta["source_url"] = src["url"]

    subj = g["sheet"]["subject"]
    sheet = {"$schema": SCHEMA, "format": "open-score-sheet/0.1", "id": f"bgg-{g['bgg_id']}-top100",
             "game": {"name": g["name"], "bgg_id": g["bgg_id"], "edition": g["edition_scope"]},
             "players": {k: v for k, v in (("min", subj.get("minimum")), ("max", subj.get("maximum")))
                         if v is not None} | {"scoring": "per_player"},
             "win": "highest", "blocks": blocks}
    if sections:
        sheet["sections"] = sections
    if ties:
        sheet["tiebreakers"] = ties
    sheet["tests"] = [{"values": {k: v for k, v in t["inputs"].items() if v is not None},
                       "total": t["expected_total"]} for t in g["test_cases"]]
    sheet["meta"] = meta
    return sheet


def main():
    pilot = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    n = 0
    for g in pilot["games"]:
        if g.get("mode") != "competitive_total" or g["sheet"]["subject"].get("repeat") != "players":
            continue
        sheet = convert(g)
        out = ROOT / "sheets" / str(g["bgg_id"]) / f"{sheet['id']}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(sheet, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        n += 1
    print(f"wrote {n} sheets")


if __name__ == "__main__":
    main()
