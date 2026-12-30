"""Looks after the assets: finds, adds, moves and removes them, and says what there is.

    python tools/assets.py stats                                  how many of each kind and category, and how large
    python tools/assets.py find rain loop --kind sfx              those with all these words in their name, category or tags
    python tools/assets.py add song.m4a --to music/Travel --name "Open Road" --tags "car trip" --credit "Me" --license CC0
    python tools/assets.py tag "music/Travel/Open Road.m4a" car trip road
    python tools/assets.py move "music/Travel/Open Road.m4a" music/Vlog      also: a new name, "music/Vlog/Long Road.m4a"
    python tools/assets.py remove "sfx/Funny/Boing.m4a"
    python tools/assets.py doubles                                the same file twice

Nothing goes to GitHub by itself: look at `git status`, then commit and push. The Catalog run then makes the database.
"""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
KEEP = {".json", ".webp"}  # beside an asset these belong to it


def files():
    """Every asset: (its file or, for a template, its folder; the files that belong to it)."""
    for kind in sorted(p for p in ASSETS.iterdir() if p.is_dir()):
        for category in sorted(p for p in kind.iterdir() if p.is_dir()):
            inside = sorted(category.iterdir())
            if kind.name == "templates":
                yield from ((t, sorted(t.iterdir())) for t in inside if t.is_dir())
                continue
            for f in inside:
                side = f.suffix == ".json" and f.with_suffix("") in inside
                cover = f.suffix == ".webp" and any(f.with_suffix(e) in inside for e in (".json", ".cube"))
                if f.is_file() and not side and not cover:
                    yield f, beside(f)


def beside(f):
    """The asset's file, what is said about it, and its picture."""
    more = [f.with_suffix(f.suffix + ".json")] + ([f.with_suffix(".webp")] if f.suffix in (".json", ".cube") else [])
    return [f, *(m for m in more if m.exists())]


def about(f):
    side = f / "template.json" if f.is_dir() else f if f.suffix == ".json" else f.with_suffix(f.suffix + ".json")
    return json.loads(side.read_text(encoding="utf-8")) if side.exists() else {}


def say(f, data):
    side = f if f.suffix == ".json" else f.with_suffix(f.suffix + ".json")
    side.write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def place(text, there=True):
    """A path below assets/, and never one outside it."""
    p = (ASSETS / text).resolve()
    if ASSETS.resolve() not in p.parents:
        sys.exit(f"{text}: is not in assets/")
    if there and not p.exists():
        sys.exit(f"{text}: there is no such asset")
    return p


def rel(p):
    return p.relative_to(ASSETS).as_posix()


def size(n):
    return f"{n / 1e6:.1f} MB" if n >= 1e5 else f"{n / 1e3:.0f} KB"


def stats(_):
    rows = {}
    for f, all_ in files():
        kind, category = rel(f).split("/")[:2]
        rows.setdefault(kind, {}).setdefault(category, []).append(sum(a.stat().st_size for a in all_))
    for kind, groups in rows.items():
        print(f"{kind}: {sum(map(len, groups.values()))}, {size(sum(map(sum, groups.values())))}")
        print("   " + ", ".join(f"{c} {len(l)}" for c, l in groups.items()))
    print(f"All: {sum(len(l) for g in rows.values() for l in g.values())}")


def find(a):
    words = [w.lower() for w in a.words]
    for f, _ in files():
        if a.kind and not rel(f).startswith(a.kind + "/"):
            continue
        tags = about(f).get("tags") or []
        text = " ".join([rel(f), *(tags if isinstance(tags, list) else [str(tags)])]).lower()
        if all(w in text for w in words):
            print(rel(f), "·", " ".join(tags) if isinstance(tags, list) else tags)


def add(a):
    source = Path(a.file)
    if not source.is_file():
        sys.exit(f"{a.file}: there is no such file")
    target = place(f"{a.to}/{(a.name or source.stem)}{source.suffix.lower()}", there=False)
    if len(rel(target).split("/")) != 3:
        sys.exit("--to must be kind/Category, such as music/Travel")
    if target.exists():
        sys.exit(f"{rel(target)}: is there already")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    data = {k: v for k, v in (("credit", a.credit), ("license", a.license), ("source", a.source), ("tags", (a.tags or "").split())) if v}
    if data and target.suffix != ".json":
        say(target, data)
    print("Added", rel(target))


def tag(a):
    f = place(a.asset)
    say(f, {**about(f), "tags": a.words})
    print(rel(f), "·", " ".join(a.words))


def move(a):
    f, to = place(a.asset), place(a.to, there=False)
    if not (f.is_dir() or to.suffix == f.suffix):
        to = to / f.name
    if len(rel(to).split("/")) != 3 or rel(to).split("/")[0] != rel(f).split("/")[0]:
        sys.exit("an asset stays in its kind: give kind/Category, or kind/Category/Name with its ending")
    if to.exists():
        sys.exit(f"{rel(to)}: is there already")
    to.parent.mkdir(parents=True, exist_ok=True)
    for one in [f] if f.is_dir() else beside(f):
        one.rename(to if one == f else to.parent / (to.stem + one.name[len(f.stem):]))
    print(rel(f), "->", rel(to))


def remove(a):
    f = place(a.asset)
    for one in sorted(f.iterdir()) if f.is_dir() else beside(f):
        one.unlink()
        print("Removed", rel(one))
    if f.is_dir():
        f.rmdir()


def doubles(_):
    seen = {}
    for f, all_ in files():
        if f.is_file():
            seen.setdefault(hashlib.sha256(f.read_bytes()).hexdigest(), []).append(rel(f))
    twice = [l for l in seen.values() if len(l) > 1]
    print("\n".join(" = ".join(l) for l in twice) or "None")


def main(args=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(required=True)
    c = sub.add_parser("stats"); c.set_defaults(do=stats)
    c = sub.add_parser("find"); c.add_argument("words", nargs="*"); c.add_argument("--kind"); c.set_defaults(do=find)
    c = sub.add_parser("add"); c.add_argument("file"); c.add_argument("--to", required=True)
    for o in ("name", "tags", "credit", "license", "source"):
        c.add_argument("--" + o)
    c.set_defaults(do=add)
    c = sub.add_parser("tag"); c.add_argument("asset"); c.add_argument("words", nargs="+"); c.set_defaults(do=tag)
    c = sub.add_parser("move"); c.add_argument("asset"); c.add_argument("to"); c.set_defaults(do=move)
    c = sub.add_parser("remove"); c.add_argument("asset"); c.set_defaults(do=remove)
    c = sub.add_parser("doubles"); c.set_defaults(do=doubles)
    a = p.parse_args(args)
    a.do(a)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
