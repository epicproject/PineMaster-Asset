"""The database the app reads: db/index.json, and one file for each kind of asset.

    db/index.json              small, asked for often: which files there are, their SHA-256, how many assets, which categories
    db/<kind>-<sha256>.json    every asset of one kind; its name changes when anything in it does

A phone gets the index, then only the kinds that are new to it, and checks each against the SHA-256 in the index. So a
new song costs it the list of songs and not the code of every effect, and a list that is cut short is never used.
The kinds of the index before are kept beside the new ones for a while, because GitHub may serve an old index for some minutes.
"""
import hashlib
import json

VERSION = 2
FIELDS = ("id", "category", "name", "url", "cover", "size", "added", "meta")  # and in this order; the kind is said once


def packed(data):
    return (json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def build(assets, models):
    """{file name: its bytes} for all of db/. `assets` are the entries of catalog.json, newest first."""
    out, kinds = {}, {}
    for kind in sorted({a["kind"] for a in assets}):
        rows = [a for a in assets if a["kind"] == kind]
        body = packed({"version": VERSION, "kind": kind, "assets": [{f: a[f] for f in FIELDS if a.get(f) not in (None, "", {})} for a in rows]})
        sha = hashlib.sha256(body).hexdigest()
        name = f"{kind}-{sha[:16]}.json"
        out[name] = body
        categories = {}
        for a in rows:
            categories[a["category"]] = categories.get(a["category"], 0) + 1
        kinds[kind] = {"file": f"db/{name}", "sha256": sha, "size": len(body), "count": len(rows), "newest": rows[0]["added"], "categories": dict(sorted(categories.items()))}
    index = {"version": VERSION, "count": len(assets), "bytes": sum(a["size"] for a in assets), "kinds": kinds, "models": models}
    index["revision"] = hashlib.sha256(packed(index)).hexdigest()[:16]
    out["index.json"] = (json.dumps(index, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    return out


def write(folder, assets, models):
    """Writes db/ and gives the names of the files taken away: those neither the new index nor the one before it names."""
    folder.mkdir(exist_ok=True)
    new = build(assets, models)
    old = folder / "index.json"
    before = old.read_bytes() if old.exists() else b""
    if before == new["index.json"]:
        return []
    keep = set(new) | ({k["file"].split("/")[-1] for k in json.loads(before)["kinds"].values()} if before else set())
    gone = [f for f in folder.glob("*.json") if f.name not in keep]
    for f in gone:
        f.unlink()
    for name, body in new.items():
        (folder / name).write_bytes(body)
    return [f.name for f in gone]


def check(folder, assets=None):
    """What is wrong with the db/ on the disk; an empty list if nothing is."""
    wrong = []
    index = json.loads((folder / "index.json").read_text(encoding="utf-8"))
    ids, total = set(), 0
    for kind, k in index["kinds"].items():
        f = folder / k["file"].split("/")[-1]
        body = f.read_bytes() if f.exists() else b""
        if hashlib.sha256(body).hexdigest() != k["sha256"] or len(body) != k["size"]:
            wrong.append(f"{f.name}: is not the file the index names")
            continue
        rows = json.loads(body)["assets"]
        total += len(rows)
        if len(rows) != k["count"] or sum(k["categories"].values()) != k["count"]:
            wrong.append(f"{kind}: the index counts {k['count']}, the file has {len(rows)}")
        for a in rows:
            if a["id"] in ids:
                wrong.append(f"{a['id']}: is there twice")
            ids.add(a["id"])
    if index["count"] != total:
        wrong.append(f"the index counts {index['count']} assets, the files have {total}")
    if assets is not None and ids != {a["id"] for a in assets}:
        wrong.append("db/ and catalog.json do not have the same assets")
    return wrong
