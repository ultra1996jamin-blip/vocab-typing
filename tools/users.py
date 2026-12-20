"""data/users.json helpers.  python tools/users.py add <id> <이름>
                            python tools/users.py assign <id> <unit> [<unit> ...]   (unit goes to that user only)
                            python tools/users.py show"""
import json, sys
from pathlib import Path
F = Path(__file__).resolve().parent.parent / "data/users.json"

def load(): return json.loads(F.read_text(encoding="utf-8")) if F.exists() else {"users": []}
def save(d): F.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")

def assign(uid, units):
    d = load(); u = next((x for x in d["users"] if x["id"] == uid), None)
    if not u: sys.exit(f"unknown user {uid!r}; known: {[x['id'] for x in d['users']]}")
    for x in units:
        if str(x) not in map(str, u["units"]): u["units"].append(str(x))
    save(d)

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["add"]:
        d = load(); d["users"].append({"id": a[1], "name": a[2], "units": []}); save(d)
    elif a[:1] == ["assign"]: assign(a[1], a[2:])
    else: print(json.dumps(load(), ensure_ascii=False, indent=1))
