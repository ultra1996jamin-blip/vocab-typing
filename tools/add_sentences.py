#!/usr/bin/env python3
"""Add (or update) one unit's sentences in data/sentences.json from a TSV file.

TSV columns, tab-separated, one sentence per line (a header line starting with "no" is skipped):
    no  en  ko
    1   The gondola moved slowly along the canal.   곤돌라가 운하를 따라 천천히 움직였다.
- no : number in the book (blank = next number)
- en : the English sentence exactly as printed (curly quotes and … are normalised)
- ko : Korean translation (optional but shown under the sentence)

usage:
    python tools/add_sentences.py --unit IL3-L4 sentences.tsv
    python tools/add_sentences.py --unit IL3-L4 sentences.tsv --replace
    python tools/add_sentences.py --unit IL3-L4 sentences.tsv --dry-run
The unit name should match the word unit it belongs to (e.g. the same IL3-L4 used in words.json).
Audio is made by:  python tools/gen_kokoro.py heart michael   (sentences are included automatically)
"""
import argparse, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "data/sentences.json"
FIELDS = ["unit", "no", "en", "ko"]
EN_OK = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ',.?!;:\-\"()%$&/]*$")
SUBS = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-", "\u2026": "...", "\u00a0": " "}


def unit_key(u):
    if str(u).isdigit():
        return (0, int(u), "")
    return (1, 0, [(0, int(t), "") if t.isdigit() else (1, 0, t) for t in re.split(r"(\d+)", str(u))])


def norm(en):
    for a, b in SUBS.items():
        en = en.replace(a, b)
    return re.sub(r"\s+", " ", en).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tsv")
    ap.add_argument("--unit", required=True)
    ap.add_argument("--replace", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--owner", help="user id in data/users.json who studies this unit (see tools/users.py)")
    a = ap.parse_args()
    unit = int(a.unit) if a.unit.isdigit() else a.unit

    rows, errors = [], []
    for ln, line in enumerate(Path(a.tsv).read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        cols = [c.strip() for c in line.split("\t")] + ["", "", ""]
        if ln == 1 and cols[0].lower() in ("no", "번호"):
            continue
        no, en, ko = cols[:3]
        en = norm(en)
        if not EN_OK.match(en):
            errors.append(f"line {ln}: unexpected characters in {en!r}")
        if not any(c.isalpha() for c in en) or len(en.split()) < 2:
            errors.append(f"line {ln}: looks too short for a sentence: {en!r}")
        if len(en) > 140:
            errors.append(f"line {ln}: longer than 140 characters ({len(en)})")
        rows.append({"no": int(no) if no.isdigit() else None, "en": en, "ko": ko})
    if errors:
        sys.exit("\n".join(["ERRORS:"] + errors + ["nothing written"]))

    data = json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else []
    others = [x for x in data if x["unit"] != unit]
    mine = [] if a.replace else [x for x in data if x["unit"] == unit]
    by_en = {x["en"].lower(): x for x in mine}
    added = updated = 0
    for r in rows:
        k = r["en"].lower()
        if k in by_en:
            by_en[k].update({"ko": r["ko"] or by_en[k]["ko"], "no": r["no"] or by_en[k]["no"]}); updated += 1
        else:
            no = r["no"] or (max([x["no"] for x in mine] + [0]) + 1)
            x = {"unit": unit, "no": no, "en": r["en"], "ko": r["ko"]}
            mine.append(x); by_en[k] = x; added += 1
    merged = sorted(others + mine, key=lambda x: (unit_key(x["unit"]), x["no"]))
    print(f"unit {unit}: +{added} added, {updated} updated, {len(mine)} sentences in unit, {len(merged)} total")
    warns = [f"empty Korean translation: {x['en'][:40]}" for x in mine if not x["ko"]]
    if warns:
        print("WARNINGS:\n" + "\n".join(warns))
    if a.dry_run:
        print("(dry run, nothing written)")
        return
    FILE.write_text("[\n" + ",\n".join(json.dumps({f: x.get(f, "") for f in FIELDS}, ensure_ascii=False) for x in merged) + "\n]\n",
                    encoding="utf-8")
    if a.owner:
        sys.path.insert(0, str(Path(__file__).resolve().parent)); import users; users.assign(a.owner, [a.unit])
    mf = ROOT / "data/audio/manifest.json"
    for v in (json.loads(mf.read_text(encoding="utf-8"))["voices"] if mf.exists() else []):
        miss = [x for x in merged if x["en"].lower() not in v["words"]]
        if miss:
            print(f"voice {v['id']}: {len(miss)} sentences without audio")
    print("next: python tools/gen_kokoro.py heart michael   (then push; reload the app, no build)")


if __name__ == "__main__":
    main()
