"""python tools/test_tools.py: the tools, tried in a folder of their own."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import assets
import build_catalog
import database


def entry(kind, name, category="A", added="2026-01-01"):
    return {"id": f"hub-{kind}-{name}", "kind": kind, "category": category, "name": name, "url": f"assets/{name}?v=0", "size": 5, "meta": {}, "added": added}


class Database(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.db = Path(self.dir.name) / "db"
        self.addCleanup(self.dir.cleanup)

    def index(self):
        return json.loads((self.db / "index.json").read_text(encoding="utf-8"))

    def test_only_the_kind_that_changed_is_new(self):
        old = [entry("music", "One"), entry("sfx", "Pop")]
        database.write(self.db, old, {})
        first = self.index()
        database.write(self.db, [entry("music", "Two"), *old], {})
        second = self.index()
        self.assertEqual(first["kinds"]["sfx"], second["kinds"]["sfx"])
        self.assertNotEqual(first["kinds"]["music"]["file"], second["kinds"]["music"]["file"])
        self.assertNotEqual(first["revision"], second["revision"])
        self.assertTrue((self.db.parent / first["kinds"]["music"]["file"]).exists(), "a phone may still have the old index")
        self.assertEqual([], database.check(self.db))
        gone = database.write(self.db, [entry("music", "Three"), *old], {})
        self.assertEqual([first["kinds"]["music"]["file"][3:]], gone)

    def test_nothing_new_writes_nothing(self):
        database.write(self.db, [entry("music", "One")], {})
        before = (self.db / "index.json").stat().st_mtime_ns
        self.assertEqual([], database.write(self.db, [entry("music", "One")], {}))
        self.assertEqual(before, (self.db / "index.json").stat().st_mtime_ns)

    def test_a_spoilt_file_is_noticed(self):
        database.write(self.db, [entry("music", "One")], {})
        f = self.db.parent / self.index()["kinds"]["music"]["file"]
        f.write_bytes(f.read_bytes()[:-9])
        self.assertEqual(1, len([w for w in database.check(self.db) if "not the file" in w]))


class Manager(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name).resolve()
        assets.ASSETS = self.root / "assets"
        assets.ASSETS.mkdir()
        (self.root / "in.m4a").write_bytes(b"sound")

    def run_it(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assets.main(list(args))
        return out.getvalue()

    def test_add_find_move_remove(self):
        self.run_it("add", str(self.root / "in.m4a"), "--to", "music/Travel", "--name", "Open Road", "--tags", "car trip", "--license", "CC0")
        self.assertIn("music/Travel/Open Road.m4a", self.run_it("find", "TRIP"))
        self.assertEqual("", self.run_it("find", "trip", "--kind", "sfx"))
        self.run_it("move", "music/Travel/Open Road.m4a", "music/Vlog/Long Road.m4a")
        self.assertTrue((assets.ASSETS / "music/Vlog/Long Road.m4a.json").exists())
        self.assertIn("music: 1", self.run_it("stats"))
        self.run_it("remove", "music/Vlog/Long Road.m4a")
        self.assertEqual([], list((assets.ASSETS / "music/Vlog").iterdir()))

    def test_never_outside(self):
        for wrong in (["remove", "../in.m4a"], ["add", str(self.root / "in.m4a"), "--to", "../../x"], ["add", str(self.root / "in.m4a"), "--to", "music"]):
            with self.assertRaises(SystemExit):
                self.run_it(*wrong)
        self.assertTrue((self.root / "in.m4a").exists())


class Rules(unittest.TestCase):
    def test_motion(self):
        good = {"kind": "Walk", "power": 60, "pace": 50, "chains": "Leg/twin/0.5,0.5,0.5,0.7,0.5,0.9;Arm/behind/0.5,0.3,0.6,0.5"}
        self.assertEqual(good, build_catalog.motion(good))
        plane = {"kind": "Fly", "turn": "Follow", "props": "0.5,0.2,1.4,0.1,-9,0.06,0.05,4", "flames": "0.5,0.7,0.5,1,0.3"}
        self.assertEqual(plane, build_catalog.motion(plane))
        for wrong in ({"kind": "Moonwalk"}, {**plane, "kind": "Float"}, {**plane, "props": "0.5,0.2"}, {**plane, "turn": "Over"}, {"kind": "Walk"}, {**good, "chains": "Fin//0,0,1,1"}, {**good, "chains": "Leg//0,0,2,1"}, {**good, "chains": "Leg//0,0,1"}, {"kind": "Wheels"}):
            with self.assertRaises(ValueError):
                build_catalog.motion(wrong)

    def test_light(self):
        good = {"kind": "Strike", "color": "#FFC24A", "power": 62, "size": 42, "detail": 55, "speed": 40, "flash": 25, "seed": 184}
        self.assertEqual(build_catalog.light(good)["color2"], "#FFC24A")
        for wrong in ({"kind": "Moon"}, {"color": "red"}, {"power": 101}, {"speed": True}, {"seed": -1}):
            with self.assertRaises(ValueError):
                build_catalog.light({**good, **wrong})

    def test_pen(self):
        good = {"kind": "Galaxy", "color": "#6A4DFF", "color2": "#FF5CC8", "size": 24, "detail": 60}
        self.assertEqual(build_catalog.pen(good), good)
        self.assertEqual(build_catalog.pen({k: v for k, v in good.items() if k != "color2"})["color2"], "#6A4DFF")
        for wrong in ({"kind": "Eraser"}, {"kind": "Moon"}, {"color": "blue"}, {"size": 0}, {"size": 61}, {"detail": True}):
            with self.assertRaises(ValueError):
                build_catalog.pen({**good, **wrong})

    def test_tags(self):
        self.assertEqual(["rain", "loop"], build_catalog.tags({"tags": ["Rain", "loop", "rain"]}))
        self.assertEqual(["rain", "loop"], build_catalog.tags({"tags": "rain, loop"}))
        for wrong in ({"tags": 5}, {"tags": ["x" * 40]}, {"tags": ["a%d" % i for i in range(30)]}):
            with self.assertRaises(ValueError):
                build_catalog.tags(wrong)


if __name__ == "__main__":
    unittest.main()
