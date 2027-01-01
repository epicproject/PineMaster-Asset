"""Makes the database the PineMaster app reads (db/, see database.py) from what is in assets/ and models/, and catalog.json,
the same as one list, which older versions of the app read.

    python tools/build_catalog.py           checks everything and writes db/, catalog.json and thumbs/
    python tools/build_catalog.py --check   checks only

An asset is a file: assets/<kind>/<Category>/<Name>.<ext>. A template is a folder: assets/templates/<Category>/<Name>/.
If anything is wrong nothing is written, so the app keeps the last good list.
"""
import datetime
import hashlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import database

ROOT = Path(__file__).resolve().parent.parent
MB = 1024 * 1024
KINDS = {  # folder: (kind in the app, allowed endings, largest size in MB)
    "stickers": ("sticker", {".png", ".webp"}, 5),
    "png": ("png", {".png", ".webp"}, 8),
    "object": ("object", {".png", ".webp"}, 8),
    "images": ("image", {".jpg", ".jpeg", ".png", ".webp"}, 15),
    "videos": ("video", {".mp4", ".webm"}, 60),
    "music": ("music", {".m4a", ".mp3", ".ogg", ".wav"}, 25),
    "sfx": ("sfx", {".m4a", ".mp3", ".ogg", ".wav"}, 5),
    "fonts": ("font", {".ttf", ".otf"}, 20),
    "filters": ("filter", {".json"}, 1),
    "seeds": ("seed", {".pine"}, 1),
    "effects": ("effect", {".json"}, 1),
    "transitions": ("transition", {".json"}, 1),
    "textstyles": ("textstyle", {".json"}, 1),
    "luts": ("lut", {".cube"}, 4),
    "shapes": ("shape", {".json"}, 1),
    "lights": ("light", {".json"}, 1),
    "pens": ("pen", {".json"}, 1),
}
COVERED = {"effect", "transition", "textstyle", "lut", "shape", "light", "pen"}  # each has its picture beside it: <Name>.webp
IN_LIST = {"filter", "effect", "transition", "textstyle", "shape", "light", "pen"}  # what they are is in the list itself, there is no file to download
OPENING = {"effect": "vec3 fx(vec2 uv) {", "transition": "vec3 design(vec2 uv) {"}
LOOP = re.compile(r"for \(int (\w+) = (-?\d+); \1 (<=?) (-?\d+); \1\+\+\)")
STYLE = {  # what a text effect may set, and what it must be
    **dict.fromkeys(("color", "outlineColor", "shadowColor", "glowColor", "backgroundColor", "extrudeColor", "outline2Color"), "colour"),
    **dict.fromkeys(("bold", "italic", "outlineOn", "shadowOn", "glowOn", "backgroundOn"), "switch"),
    **dict.fromkeys(("outlineWeight", "shadowAngle", "shadowDistance", "shadowSize", "shadowSpread", "glowSize", "glowSpread", "extrude", "outline2", "letterSpacing"), "number"),
    "gradient": "colours", "font": "font",
}
PARTS = ("Arm", "Leg", "Tail", "Wing", "Head", "Other")
MOTIONS = ("Wind", "Wheels", "Roll", "Float", "Swim", "Flag", "Swing", "Alive", "Walk", "Fly")  # the order of the app's own list
LIGHTS = (  # what the app's light engine can draw
    "Strike", "Storm", "Arc", "Plasma", "Ring", "Sparks", "Rays", "Flare", "Beams", "Aurora", "Fire", "Bokeh",
    "Web", "Energy", "Vortex", "Border", "Laser", "Neon", "Fireworks", "Stars", "Meteors", "Leak", "Siren", "Shock",
)
COLOUR = re.compile(r"^#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})$")
TEMPLATE_FILES = ("template.json", "film.mp4", "music.m4a", "cover.jpg")
FONT_GROUPS = {"sans", "serif", "display", "hand", "ne", "ar", "ko", "ja", "zh-s", "zh-t"}
LOOK = re.compile(r"^\s*((saturate|grayscale|sepia|brightness|contrast|hue-rotate|invert)\(-?[\d.]+(deg|%)?\)\s*)+$")
NAME = re.compile(r"^[^\\/:*?\"<>|#%\x00-\x1f]{1,60}$")
problems, notes = [], []


def rel(path):
    return path.relative_to(ROOT).as_posix()


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def address(path):
    """Where the file is, with the start of its SHA-256: a changed file is a new address, and the app checks what it gets."""
    return quote(rel(path)) + "?v=" + digest(path)[:16]


def slug(text):
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    clean = re.sub(r"[^a-z0-9]+", "-", plain).strip("-")
    return clean if clean and plain.strip() == text.lower().strip() else (clean + "-" + hashlib.sha1(text.encode()).hexdigest()[:8]).strip("-")


def good_name(path, text):
    if not NAME.match(text) or ".." in text or text != text.strip():
        problems.append(f"{rel(path)}: use a shorter, plain name")
        return False
    return True


def details(path):
    """What the file beside the asset says about it: {"credit", "license", "source", "tags", ...}."""
    side = path.with_suffix(path.suffix + ".json")
    if not side.exists():
        return {}
    try:
        data = json.loads(side.read_text(encoding="utf-8"))
        assert isinstance(data, dict)
        return data
    except (ValueError, AssertionError):
        problems.append(f"{rel(side)}: is not a JSON object")
        return {}


def paid(path, data):
    if data.get("pro") or data.get("premium"):
        problems.append(f"{rel(path)}: PRO assets must not be put here, this repository is public and anyone could take them")


def picture(path, target, kind):
    """Checks that a picture opens and makes its small copy."""
    from PIL import Image

    sticker, cut = kind == "sticker", kind in ("png", "object")
    with Image.open(path) as im:
        im.load()
        if cut and im.convert("RGBA").getchannel("A").getextrema()[0] > 0:
            raise ValueError("has no see-through background")
        if max(im.size) > 6000:
            problems.append(f"{rel(path)}: is larger than 6000 pixels")
        if sticker and im.mode not in ("RGBA", "LA", "PA") and "transparency" not in im.info:
            notes.append(f"{rel(path)}: has no see-through background")
        small = im.convert("RGBA" if sticker or cut else "RGB")
        small.thumbnail((240, 240) if sticker else (360, 360) if cut else (480, 480))
        if sticker:  # the app shows stickers in squares: none of a wide one may be cut off
            if getattr(im, "n_frames", 1) > 1:
                notes.append(f"{rel(path)}: moves, but the app will show it still")
            square = Image.new("RGBA", (240, 240))
            square.paste(small, ((240 - small.width) // 2, (240 - small.height) // 2))
            small = square
        save(small, target)


def save(small, target):
    if "--check" in sys.argv:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    small.save(target, quality=82, method=6)


def sound_or_film(path, target=None):
    """The length in seconds; for a film also its small picture."""
    import av

    with av.open(str(path)) as box:
        if not (box.streams.video if target else box.streams.audio):
            raise ValueError("has no picture" if target else "has no sound")
        seconds = (box.duration or 0) / 1_000_000
        if target:
            for i, frame in enumerate(box.decode(video=0)):
                if frame.time is None or frame.time >= seconds * 0.3 or i > 400:
                    break
            small = frame.to_image()
            small.thumbnail((480, 480))
            save(small, target)
    if seconds <= 0:
        raise ValueError("has no length")
    return round(seconds, 2)


def shader(code, kind):
    """The code of an effect or transition: only drawing, and never so much of it that a phone would hang."""
    code = str(code).strip()
    if not code.isascii() or len(code) > 8000:
        raise ValueError("the glsl must be plain text of at most 8000 letters")
    if code.count(OPENING[kind]) != 1:
        raise ValueError(f'the glsl needs the function "{OPENING[kind]} ... }}"')
    if code.count("{") != code.count("}") or code.count("(") != code.count(")"):
        raise ValueError("the glsl has a bracket too many or too few")
    if re.search(r"#|\b(while|do|texture2D|gl_\w+|uniform|varying|attribute|precision)\b", code):
        raise ValueError("the glsl may only use what the app gives it (see README)")
    turns = 1
    for m in LOOP.finditer(code):
        turns *= max(1, int(m[4]) - int(m[2]) + (m[3] == "<="))
    if len(re.findall(r"\bfor\b", code)) != len(LOOP.findall(code)) or turns > 400:
        raise ValueError("loops must be written for (int i = 0; i < 8; i++), and not turn too often")
    return code


def style(data):
    """A text effect's settings, checked one by one."""
    for key, value in data.items():
        want = STYLE.get(key)
        good = {
            "colour": lambda: COLOUR.match(value), "switch": lambda: isinstance(value, bool),
            "number": lambda: isinstance(value, (int, float)) and not isinstance(value, bool) and abs(value) <= 360,
            "colours": lambda: 2 <= len(value.split(",")) <= 8 and all(COLOUR.match(c) for c in value.split(",")),
            "font": lambda: isinstance(value, str) and value,
        }.get(want)
        if not good or not good():
            raise ValueError(f"{key} cannot be {value!r}")
    if "font" not in data or "color" not in data:
        raise ValueError("needs a font and a color")
    return data


def outline(data):
    """A shape: one to sixty faces, each an SVG path in a box 100 by 100, darker (below 0) or lighter (above 0) than the fill."""
    faces = data.get("faces")
    if not isinstance(faces, list) or not 1 <= len(faces) <= 60 or len(json.dumps(faces)) > 20000:
        raise ValueError("needs 1 to 60 faces, and at most 20000 letters")
    out = []
    for face in faces:
        path, shade = face.get("d"), face.get("shade", 0)
        if not isinstance(path, str) or not re.fullmatch(r"M[MLHVACQSTZmlhvacqstz\d .,-]+", path):
            raise ValueError("every d must be an SVG path that starts with M")
        if any(abs(float(n)) > 200 for n in re.findall(r"-?\d*\.?\d+", path)):
            raise ValueError("a shape must stay in its box, 100 by 100")
        if not isinstance(shade, (int, float)) or isinstance(shade, bool) or abs(shade) > 1:
            raise ValueError("shade must be from -1 to 1")
        out.append({"d": path, "shade": shade, **({"hole": True} if face.get("hole") is True else {})})
    return {"faces": out, **({"corners": True} if data.get("corners") is True else {})}


def light(data):
    """A light: which kind, its colour or two, and its dials from 0 to 100."""
    if data.get("kind") not in LIGHTS:
        raise ValueError(f"kind must be one of {', '.join(LIGHTS)}")
    out = {"kind": data["kind"]}
    for key in ("color", "color2"):
        value = data.get(key, data.get("color"))
        if not isinstance(value, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
            raise ValueError(f"{key} must be a colour such as #FFC24A")
        out[key] = value
    for key, most in (("power", 100), ("size", 100), ("detail", 100), ("speed", 100), ("flash", 100), ("seed", 99999)):
        value = data.get(key)
        if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= most:
            raise ValueError(f"{key} must be a whole number from 0 to {most}")
        out[key] = value
    return out


PENS = (  # what the app's ink engine can draw (pine::ink::Kind)
    "Pencil", "Soft", "Colour", "Rainbow", "Charcoal", "Pen", "Ball", "Gel", "Fountain", "Calligraphy", "Marker", "Highlighter", "Chisel",
    "Crayon", "Chalk", "Pastel", "Water", "Flat", "Brush", "Oil", "Spray", "Neon", "Glitter", "Fire",
    "Galaxy", "Bolt", "Metal", "Glass", "Vine", "Ribbon", "Stitch", "Rope", "Smoke", "Bulbs",
)


def pen(data):
    """A pen of the drawing page: what it leaves, its colour or two, how thick it starts and how much is in it (0 to 100)."""
    if data.get("kind") not in PENS:
        raise ValueError(f"kind must be one of {', '.join(PENS)}")
    out = {"kind": data["kind"]}
    for key in ("color", "color2"):
        value = data.get(key, data.get("color"))
        if not isinstance(value, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
            raise ValueError(f"{key} must be a colour such as #FFC24A")
        out[key] = value
    for key, least, most in (("size", 1, 60), ("detail", 0, 100)):
        value = data.get(key)
        if not isinstance(value, int) or isinstance(value, bool) or not least <= value <= most:
            raise ValueError(f"{key} must be a whole number from {least} to {most}")
        out[key] = value
    return out


def motion(data):
    """How a living object moves: one of MOTIONS, its sliders from 0 to 100, and its points as fractions of the picture."""
    if not isinstance(data, dict) or data.get("kind") not in MOTIONS:
        raise ValueError(f'needs a "motion" with a "kind": {", ".join(MOTIONS)}')
    out = {"kind": data["kind"]}
    for key, value in data.items():
        if key in ("power", "pace", "detail", "seed"):
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not 0 <= value <= (9999 if key == "seed" else 100):
                raise ValueError(f"{key} must be from 0 to 100")
            out[key] = value
        elif key == "left":
            if not isinstance(value, bool):
                raise ValueError("left must be true or false")
            out[key] = value
        elif key in ("wheels", "limbs", "root"):
            each = {"wheels": 3, "limbs": 4, "root": 2}[key]
            groups = [[float(n) for n in g.split(",")] for g in str(value).split(";")]
            if len(groups) > (1 if key == "root" else 8) or any(len(g) != each or not all(0 <= n <= 1 for n in g) for g in groups):
                raise ValueError(f"{key} must be groups of {each} numbers from 0 to 1, such as {';'.join([','.join(['0.5'] * each)])}")
            out[key] = value
        elif key == "chains":
            chains = [c.split("/") for c in str(value).split(";")]
            points = [[float(n) for n in c[2].split(",")] if len(c) == 3 else [] for c in chains]
            if len(chains) > 8 or any(len(c) != 3 or c[0] not in PARTS or c[1] not in ("", "behind", "twin") or not 4 <= len(p) <= 12 or len(p) % 2 or not all(0 <= n <= 1 for n in p) for c, p in zip(chains, points)):
                raise ValueError("chains must be parts such as Leg/twin/0.5,0.5,0.5,0.7,0.5,0.9")
            out[key] = value
        elif key == "turn":
            if value not in ("Keep", "Face", "Follow"):
                raise ValueError("turn must be Keep, Face or Follow")
            out[key] = value
        elif key in ("props", "flames"):
            most = {"props": (1, 1, 3, 1, 180, 1, 0.9, 12), "flames": (1, 1, 1, 1, 1)}[key]
            groups = [[float(n) for n in g.split(",")] for g in str(value).split(";")]
            if data["kind"] != "Fly" or len(groups) > 4 or any(len(g) != len(most) or not all((-m if m in (180,) else 0) <= n <= m for n, m in zip(g, most)) for g in groups):
                raise ValueError("props must be x,y,radius,flat,tilt,cone,hole,blades and flames x,y,tip x,tip y,width, and it must Fly")
            out[key] = value
        elif key != "kind":
            raise ValueError(f"motion has no {key}")
    if out["kind"] == "Walk" and "chains" not in out:
        raise ValueError('needs its "chains": its legs, from the hip to the foot')
    if out["kind"] == "Wheels" and "wheels" not in out:
        raise ValueError('needs its "wheels": "x,y,radius;…"')
    return out


def tags(data):
    """The words people may look for it by: at most 24, in small letters."""
    words = data.get("tags") or []
    words = words.replace(",", " ").split() if isinstance(words, str) else words
    if not isinstance(words, list) or not all(isinstance(w, str) and 0 < len(w.strip()) <= 30 for w in words):
        raise ValueError('tags must be words: ["rain", "loop"]')
    words = list(dict.fromkeys(w.strip().lower() for w in words))
    if len(words) > 24:
        raise ValueError("has more than 24 tags")
    return words


def table(path):
    """A .cube colour table must have as many colours as it says."""
    size, rows = 0, 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("LUT_3D_SIZE"):
            size = int(line.split()[1])
        elif re.match(r"^-?[\d.]", line):
            rows += len([float(n) for n in line.split()]) == 3
    if not 2 <= size <= 65 or rows != size ** 3:
        raise ValueError(f"is not a whole 3D colour table ({rows} colours for size {size})")


def one(path, kind, endings, limit, category):
    if path.suffix.lower() not in endings:
        problems.append(f"{rel(path)}: a {kind} must be {', '.join(sorted(endings))}")
        return None
    if path.stat().st_size > limit * MB:
        problems.append(f"{rel(path)}: is larger than {limit} MB")
        return None
    if not good_name(path, path.stem):
        return None
    ident = f"hub-{kind}-{slug(category)}-{slug(path.stem)}"
    entry = {"id": ident, "kind": kind, "category": category, "name": path.stem}
    thumb = ROOT / "thumbs" / f"{ident}.webp"
    meta = {}
    try:
        if kind == "filter":
            data = json.loads(path.read_text(encoding="utf-8"))
            paid(path, data)
            look = str(data.get("look", ""))
            if not LOOK.match(look):
                raise ValueError('needs a "look" such as "saturate(1.2) contrast(1.05)"')
            meta["look"] = look.strip()
            entry["size"] = 0
        elif kind in IN_LIST:
            data = json.loads(path.read_text(encoding="utf-8"))
            paid(path, data)
            if kind == "textstyle":
                meta["style"] = style(data)
                data = {}
            elif kind == "shape":
                meta["shape"] = outline(data)
            elif kind == "light":
                meta["light"] = light(data)
            elif kind == "pen":
                meta["pen"] = pen(data)
            else:
                meta["glsl"] = shader(data.get("glsl", ""), kind)
            entry["size"] = 0
        else:
            data = details(path)
            paid(path, data)
            if kind in ("sticker", "image", "png", "object"):
                picture(path, thumb, kind)
                if kind == "object":
                    meta["motion"] = motion(data.get("motion"))
            elif kind == "video":
                meta["duration"] = sound_or_film(path, thumb)
            elif kind in ("music", "sfx"):
                meta["duration"] = sound_or_film(path)
            elif kind == "font":
                if path.read_bytes()[:4] not in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
                    raise ValueError("is not a font the phone can read")
                if not data.get("license"):
                    raise ValueError(f'needs {path.name}.json beside it with its "license"')
                group = data.get("group", "display")
                if group not in FONT_GROUPS:
                    raise ValueError(f"group must be one of {', '.join(sorted(FONT_GROUPS))}")
                meta.update(font=path.stem, sample=path.stem, group=group)
            elif kind == "lut":
                table(path)
            elif kind == "seed":
                # locked: only the app can open it, so only its outside can be checked here
                if path.read_bytes()[:6] != b"PINE\x01\x01" or path.stat().st_size < 60:
                    raise ValueError("is not a locked Seed file")
            entry["url"] = address(path)
            entry["size"] = path.stat().st_size
            if kind in ("sticker", "image", "video", "png", "object") and "--check" not in sys.argv:
                entry["cover"] = address(thumb)
        if kind == "video" and data.get("blend"):
            if data["blend"] not in ("Screen", "Multiply", "Overlay", "Darken", "Lighten"):
                raise ValueError("blend must be Screen, Multiply, Overlay, Darken or Lighten")
            meta["blend"] = data["blend"]
        if kind in COVERED:
            from PIL import Image

            cover = path.with_suffix(".webp")
            if not cover.is_file():
                raise ValueError(f"needs its picture {cover.name} beside it")
            with Image.open(cover) as im:
                im.load()
            entry["cover"] = address(cover)
        if words := tags(data):
            meta["tags"] = words
        if kind == "music" and data.get("bpm"):
            meta["bpm"] = float(data["bpm"])
    except Exception as e:  # a broken file of any sort
        problems.append(f"{rel(path)}: {e}")
        return None
    for key, name in (("credit", "artist"), ("license", "license"), ("source", "source"), ("featured", "featured")):
        if data.get(key):
            meta[name] = data[key]
    entry["meta"] = meta
    return entry


def template(folder, category):
    missing = [n for n in TEMPLATE_FILES if not (folder / n).is_file()]
    if missing:
        problems.append(f"{rel(folder)}: {', '.join(missing)} missing")
        return None
    if not good_name(folder, folder.name):
        return None
    try:
        data = json.loads((folder / "template.json").read_text(encoding="utf-8"))
        paid(folder, data)
        photos, seconds = int(data["photos"]), int(data["seconds"])
        if not 1 <= photos <= 50 or seconds < 1:
            raise ValueError("photos and seconds must be sensible numbers")
        slots = [c["media"] for c in data["file"]["main"]]
        if not slots or any(not re.fullmatch(r"slot:\d+", str(s)) or int(s[5:]) >= photos for s in slots):
            raise ValueError("every main clip must be slot:0 to slot:%d" % (photos - 1))
        for layer in data["file"]["layers"]:
            media = str(layer.get("media") or "")
            if media and media != "music" and not (re.fullmatch(r"photo:\d+", media) and int(media[6:]) < photos):
                raise ValueError(f"a layer has the unknown media {media!r}")
        sound_or_film(folder / "music.m4a")
        meta = {
            "about": str(data["about"]), "photos": photos, "videos": bool(data["videos"]), "duration": seconds,
            "film": address(folder / "film.mp4"), "music": address(folder / "music.m4a"),
        }
        return {
            "id": f"hub-template-{slug(category)}-{slug(folder.name)}", "kind": "template", "category": category, "name": folder.name,
            "url": address(folder / "template.json"), "cover": address(folder / "cover.jpg"),
            "size": sum((folder / n).stat().st_size for n in TEMPLATE_FILES), "meta": meta,
        }
    except Exception as e:
        problems.append(f"{rel(folder)}: {e!r}")
        return None


def folders(path):
    for p in sorted(path.iterdir()) if path.is_dir() else []:
        if p.name.startswith(".") or p.name == "README.md":
            continue
        if p.is_dir():
            yield p
        else:
            problems.append(f"{rel(p)}: must be inside a category folder")


def main():
    found = []
    base = ROOT / "assets"
    for p in folders(base):
        if p.name not in KINDS and p.name != "templates":
            problems.append(f"{rel(p)}: unknown kind; use {', '.join([*KINDS, 'templates'])}")
    for name, (kind, endings, limit) in KINDS.items():
        for category in folders(base / name):
            if not good_name(category, category.name):
                continue
            files = [f for f in sorted(category.iterdir()) if not f.name.startswith(".")]
            for f in files:
                if f.is_dir():
                    problems.append(f"{rel(f)}: a category has no folders inside it")
                elif kind in COVERED and f.suffix == ".webp":
                    if not any(f.with_suffix(e) in files for e in endings):
                        problems.append(f"{rel(f)}: the asset it is the picture of is not there")
                elif f.suffix == ".json" and kind not in IN_LIST:
                    if f.with_suffix("") not in files:
                        problems.append(f"{rel(f)}: the asset it describes is not there")
                elif entry := one(f, kind, endings, limit, category.name):
                    found.append(entry)
    for category in folders(base / "templates"):
        for f in folders(category):
            if entry := template(f, category.name):
                found.append(entry)
    seen = {}
    for e in found:
        if e["id"] in seen:
            problems.append(f"{e['category']}/{e['name']}: there are two of these")
        seen[e["id"]] = e
    models = {}
    for f in sorted((ROOT / "models").glob("*.onnx")):
        if f.stat().st_size > 95 * MB:
            problems.append(f"{rel(f)}: GitHub takes no file above 100 MB in a repository; use Releases")
        models[f.stem] = {"url": rel(f), "size": f.stat().st_size, "sha256": digest(f)}

    for n in notes:
        print("note:", n)
    if problems:
        print(f"\n{len(problems)} to put right, catalog.json is left as it was:")
        for p in problems:
            print(" -", p)
        if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
            Path(summary).write_text("### To put right\n\n" + "\n".join(f"- {p}" for p in problems) + "\n", encoding="utf-8")
        return 1
    target = ROOT / "catalog.json"
    old = {}
    if target.exists():
        old = {a["id"]: a.get("added") for a in json.loads(target.read_text(encoding="utf-8"))["assets"]}
    today = datetime.date.today().isoformat()
    for e in found:
        e["added"] = old.get(e["id"]) or today
    found.sort(key=lambda e: (e["kind"], e["category"], e["name"]))
    found.sort(key=lambda e: e["added"], reverse=True)
    counts = {}
    for e in found:
        counts[e["kind"]] = counts.get(e["kind"], 0) + 1
    print(f"{len(found)} assets:", ", ".join(f"{n} {k}" for k, n in sorted(counts.items())))
    if "--check" not in sys.argv:
        text = json.dumps({"version": 1, "assets": found, "models": models}, ensure_ascii=False, indent=1) + "\n"
        target.write_text(text, encoding="utf-8", newline="\n")
        gone = database.write(ROOT / "db", found, models)
        if wrong := database.check(ROOT / "db", found):
            print("The database is not right:", *wrong, sep="\n - ")
            return 1
        print("db/:", json.loads((ROOT / "db/index.json").read_text(encoding="utf-8"))["revision"], f"({len(gone)} old files taken away)" if gone else "")
        keep = {f"{e['id']}.webp" for e in found if e["kind"] in ("sticker", "image", "video", "png", "object")}
        for t in (ROOT / "thumbs").glob("*.webp"):
            if t.name not in keep:
                t.unlink()
    return 0


if __name__ == "__main__":
    sys.exit(main())
