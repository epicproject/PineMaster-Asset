# PineMaster Asset

The free stickers, pictures, music, templates and models of the PineMaster video editor that are not inside the app.
The app shows them in its Asset Store and in its own pages when there is internet, downloads one when it is first used,
and keeps it on the phone.

## Add an asset

1. Open [`assets`](assets) and go to the folder of its kind, then to a category (or make a new one).
2. **Add file → Upload files**, drop the file in, **Commit changes**.
3. A minute later the [Catalog](../../actions/workflows/catalog.yml) run has checked it and written the database (`db/`).
   A green tick: it is in the app within about ten minutes, with no app update. A red cross: open it to read what to put right;
   until then the app keeps the last good list.

The file's name is the name people see, the folder's name is its category.

| Folder | Files | Largest | Where in the app |
|---|---|---|---|
| `assets/stickers/<Category>/` | `.png` `.webp`, see-through background, square, 512 px | 5 MB | Stickers: each category is a pack |
| `assets/png/<Category>/` | `.png` `.webp`, one person or thing cut out, see-through background, trimmed, about 1000 px | 8 MB | PNG: each category is a button |
| `assets/object/<Category>/` | the same, and beside it `<file>.json` that says how it moves | 8 MB | Object, under Ready: they move by themselves |
| `assets/images/<Category>/` | `.jpg` `.png` `.webp` | 15 MB | Stock pictures |
| `assets/videos/<Category>/` | `.mp4` `.webm` | 60 MB | Stock videos |
| `assets/music/<Category>/` | `.m4a` `.mp3` `.ogg` `.wav` | 25 MB | Music |
| `assets/sfx/<Category>/` | the same | 5 MB | Sound effects |
| `assets/fonts/<Category>/` | `.ttf` `.otf` | 20 MB | Text fonts |
| `assets/filters/<Category>/` | `.json`: `{"look": "saturate(1.2) contrast(1.05)"}` | | Filters |
| `assets/effects/<Category>/` | `.json`: `{"glsl": "…"}` and its picture `.webp` | | Video effects |
| `assets/transitions/<Category>/` | the same | | Transitions |
| `assets/textstyles/<Category>/` | `.json` and its picture `.webp` | | Text effects, in Preset |
| `assets/shapes/<Category>/` | `.json` and its picture `.webp` | | Shapes: each category is a button of the wheel |
| `assets/lights/<Category>/` | `.json` and its picture `.webp` | | Lightning: each category is a button |
| `assets/pens/<Category>/` | `.json` and its picture `.webp` | | Drawing: the pens in the wooden box (`Magic`, or a group of the app's own) |
| `assets/luts/<Category>/` | `.cube` and its picture `.webp` | 4 MB | LUT |
| `assets/seeds/<Category>/` | `.pine`, made by PineMaster's own program | 1 MB | Seed |
| `assets/templates/<Category>/<Name>/` | `template.json` `film.mp4` `music.m4a` `cover.jpg` | | Templates |
| `models/` | `.onnx` | 95 MB | AI models, not shown in the Store |
| `languages/` | `<code>.json` | 4 MB | What the app says in other languages, chosen in Settings > Language |

To change one, upload a file with the same name. To take one away, delete it; phones that have it keep it.

### More about an asset

A file beside it with `.json` added to its name, such as `Momo.png.json`. All of it is optional, except a font's licence:

```json
{"credit": "Who made it", "license": "CC0", "source": "https://…", "featured": true, "tags": ["rain", "loop"], "group": "display"}
```

`tags` are words the search finds it by, besides its name and category. `featured` puts it in the Store's banner. `group` is for fonts: `sans`, `serif`, `display`, `hand`, `ne`, `ar`, `ko`, `ja`, `zh-s` or `zh-t`.

A video made on black (snow, confetti) gets `{"blend": "Screen"}`: added as a layer, only its light is seen.

### Objects that move

An object is one still picture; the app's engine moves it. `Driving car.webp` has `Driving car.webp.json` beside it:

```json
{"license": "CC0", "motion": {"kind": "Wheels", "power": 65, "pace": 50, "detail": 40, "wheels": "0.21,0.77,0.10;0.79,0.77,0.10"}}
```

`kind` is `Wind`, `Wheels`, `Roll`, `Float`, `Swim`, `Flag`, `Swing`, `Alive`, `Walk` or `Fly`. `power` (how strong), `pace` (how fast, 50 is as in life) and `detail` go from
0 to 100; `"left": true` turns it round. Points are fractions of the picture, x of its width and y of its height: `wheels` are `x,y,radius` (the radius of the
width), `limbs` are an arm, leg or tail from its joint to its far end, `x,y,x,y`, and `root` is where it stands, `x,y`. Several are parted by `;`.
`chains` are parts with joints, `Leg/twin/x,y,x,y,x,y`: `Arm`, `Leg`, `Tail`, `Wing`, `Head` or `Other`; then nothing, `twin` (a second one is hidden behind it, as
in a figure seen from the side) or `behind`; then the joints from the body to the far end. `Walk` needs its legs.
What can `Fly` may have `props`, propellers the engine draws (the picture must be without them): `x,y,radius,flat,tilt,cone,hole,blades`. Seen from the
side a propeller is an ellipse: `radius` is half its length (of the picture's width), `tilt` its turn in degrees and `flat` its other half, 0 to 1 of that;
`cone` is how far its tips stand above the hub, and nothing is drawn within `hole`. `flames` are `x,y,tip x,tip y,width`: that part of the picture licks.
`turn` is how it goes along a way: `Face` (turned round when it goes back), `Follow` (its nose along the line, for a thing seen from above) or `Keep`.

### Effects, transitions, text effects, shapes and LUTs

Each has a picture of the same name beside it (`Snowfall.json`, `Snowfall.webp`, 480 × 320). Their names must differ from the app's own:
of two alike the app's own is used.

An **effect** is the GLSL function `vec3 fx(vec2 uv) { … }`: the colour at `uv` (0, 0 is the top left). It is given `S(q)` (the video's colour at `q`),
`t` (seconds), `p` (0 to 1 over the layer), `amt` (Strength), `size` and `ratio`. A **transition** is `vec3 design(vec2 uv) { … }`, with `A(q)` and `B(q)`
(the two clips), `k` (0 to 1), `size` and `ratio`; at 0 it must be the first clip and at 1 the second. Both may use `PI`, `in01(q)`, `rot(q, angle)`,
and functions of their own written before it. Loops only as `for (int i = 0; i < 8; i++)`, and as few turns as will do: a phone draws this 30 times a second.

A **text effect** sets `font` (one of the app's), `color`, and any of `gradient` (`"#top,#bottom"`), `outlineOn` `outlineColor` `outlineWeight`,
`outline2` `outline2Color` (a second edge), `extrude` `extrudeColor` (depth), `glowOn` `glowColor` `glowSize` `glowSpread`, `shadowOn` `shadowColor`
`shadowDistance` `shadowSize` `shadowAngle`, `bold`, `letterSpacing`.

A **light** is `{"kind": "Strike", "color": "#FFC24A", "color2": "#FF7A2E", "power": 62, "size": 42, "detail": 55, "speed": 40, "flash": 25, "seed": 184}`:
one of the kinds the app's engine draws (`LIGHTS` in `tools/build_catalog.py`), its colours, and dials from 0 to 100. The person can change all of them.

A **pen** is `{"kind": "Galaxy", "color": "#6A4DFF", "color2": "#FF5CC8", "size": 24, "detail": 60}`: what it leaves (`PENS` in
`tools/build_catalog.py`), its colours, how thick it starts (1 to 60) and how much is in it (0 to 100: more stars, closer leaves).
Its picture is the pen standing with its tip up, on a clear ground: 3.2 pixels for one unit, the top 130 units of it.

A **shape** is `{"faces": [{"d": "M50 3L97 90H3Z", "shade": 0}]}`: SVG paths in a box 100 × 100, laid one over the other. The person chooses the
colour; `shade` makes a face darker (down to -1) or lighter (up to 1) than it. `"hole": true` leaves open what is drawn twice, and
`"corners": true` beside `faces` lets its corners be rounded.

### Seeds

A Seed is PineMaster's own kind of media: not a picture, video, sound or sticker, but something that grows over the video and
moves with its music. A `.pine` file is locked, and only PineMaster can open it. Everything else here is ordinary files.

### Languages

`languages/<code>.json` holds `"words"`: the English text on the left, the translation on the right. `{0}`, `{1}` are the parts that
change (a number, a name) and must be in the translation too, in any order; `{0:t}` also translates that part. To correct a word,
change it there and make `version` one higher both in that file and in `languages/index.json`, which lists the languages with their own name, their
hello and the file's size in bytes. Phones that use the language get the newer version the next time Settings > Language is opened.

## What must not be put here

Anyone can download everything in this repository. So: no PRO assets, nothing made by others without a licence that allows it,
no private photos, no keys or passwords.

## How the app reads it

```
db/index.json               3 KB: which kinds there are, their files with SHA-256 and size, categories with counts, the models
db/<kind>-<checksum>.json   every asset of one kind: name, category, address, size, day it was added, tags and more
assets/ thumbs/ models/     the files themselves; every address ends in ?v= and the start of the file's SHA-256
catalog.json                the same as one list, for older versions of the app
```

The app asks for the index, then only for the kinds that have changed since, and checks every file it gets against its
checksum: a file that is damaged or cut short is never used, and the last good list stays. With no internet it shows what is
already on the phone. A file that was moved here is found again by its checksum, so old projects keep working.
All of this is made by the Catalog run ([`tools/database.py`](tools/database.py)): never change `db/` by hand.

## Look after it on a computer

```
python tools/assets.py stats                              how many of each kind and category
python tools/assets.py find rain --kind sfx               look for one
python tools/assets.py add song.m4a --to music/Travel --name "Open Road" --tags "car trip"
python tools/assets.py move "music/Travel/Open Road.m4a" music/Vlog
python tools/assets.py remove "sfx/Funny/Boing.m4a"
python tools/assets.py doubles                            the same file twice
```

Then commit and push.

## Check on a computer

```
pip install -r tools/requirements.txt
python tools/test_tools.py
python tools/build_catalog.py --check
```

## Licences

The tunes and sound effects were composed and worked out by PineMaster's own program, with nothing sampled and nothing copied; use them freely (CC0).
The words and tune of "Happy Birthday to You" are in the public domain. The stickers, PNG cut-outs, living objects, pictures, videos, tunes, sounds, effects, transitions, text effects, shapes, lights, pens, LUTs, filters and templates here now were made for PineMaster. The words on stickers and in
pictures are drawn with free fonts: Anton, Pacifico, Bangers, Fredoka, Laila, Baloo 2 and the others the app has (SIL Open Font License, or Apache License 2.0).

Six objects in `object/Travel` (Passenger plane, Plane from above, Helicopter, Propeller plane, Fighter jet, Rocket) are cut out of public domain photos by
NASA, the U.S. Coast Guard, the U.S. Navy and the U.S. Air Force; the `.json` beside each gives its source. Names and emblems were painted over. None of
them has anything to do with PineMaster or recommends it.

`models/silueta.onnx` (Remove Background, 44 MB, SHA-256 `75da6c8d2f8096ec743d071951be73b4a8bc7b3e51d9a6625d63644f90ffeedb`)
is a smaller version of [U-2-Net](https://github.com/xuebinqin/U-2-Net) (Apache License 2.0), as published by
[rembg](https://github.com/danielgatis/rembg) (MIT License), unchanged. Both licences are in `models/`. The app has its address and SHA-256
fixed: do not move or change it, give another model a new name.

`models/joints-person.onnx` (27 MB, SHA-256 `5b2437830cf77e2c31d15da920e64ea020f9a7edc1e7aa23779ee64e4e10f618`) and `models/joints-animal.onnx` (27 MB, SHA-256
`524027e5ce3a979be2b687e462544a00376610544e53536fa78ced928d7659a6`) find the joints of a person and of an animal for Object. They are RTMPose-m (body, 17 points of COCO; and
AP-10K, 17 points of animals) of [MMPose](https://github.com/open-mmlab/mmpose/tree/main/projects/rtmpose) (Apache License 2.0, in `models/LICENSE-mmpose.txt`),
as OpenMMLab publishes them for ONNX, changed only by storing their numbers in half precision, which makes them half as large. The
animal one was taught with the pictures of [AP-10K](https://github.com/AlexTheBad/AP-10K) (CC BY 4.0).

`models/cut-eye.onnx` (20 MB, SHA-256 `7e51461902dafcc09dd98567861f955f9850220d66d5ec2a5ef6bb4997c515a8`) and `models/cut-hand.onnx` (21 MB, SHA-256
`c3b36e61049bded8514b2899c2df6eff365266533ff8a8d482623a169dc228bb`) cut out the thing that is tapped (Cut Out). They are [EdgeTAM](https://github.com/facebookresearch/EdgeTAM)
of Meta (Apache License 2.0, in `models/LICENSE-EdgeTAM.txt`), exported to ONNX in two parts and stored in smaller numbers.

`models/find-see.onnx` (45 MB, SHA-256 `9ca337c0e70e43a4e3ebbc06da189c00589b2c04888d57939417bf6089158bce`), `models/find-say.onnx` (38 MB, SHA-256
`1929010d50de417264ae1eb931764c44049c90e183a958936ff4c1bba029f51a`) and `models/find-words.bin` (0.3 MB, SHA-256 `589a874d55886a30a7a270b7457a3fad5cae98355ddce8896f9b61a24fad4260`) find
a moment in footage by what is seen in it (Find). They are [TinyCLIP](https://github.com/microsoft/Cream/tree/main/TinyCLIP) ViT-40M/32 Text-19M of Microsoft
(MIT License, in `models/LICENSE-TinyCLIP.txt`; [weights](https://huggingface.co/wkcn/TinyCLIP-ViT-40M-32-Text-19M-LAION400M)), exported to ONNX in two parts and stored in 8 and 4 bits. The word list is
made by `tools/find_words.py` from the model's tokenizer and `tools/find_words.txt`.
