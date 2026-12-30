# PineMaster Asset

The free stickers, pictures, music, templates and models of the PineMaster video editor that are not inside the app.
The app shows them in its Asset Store and in its own pages when there is internet, downloads one when it is first used,
and keeps it on the phone.

## Add an asset

1. Open [`assets`](assets) and go to the folder of its kind, then to a category (or make a new one).
2. **Add file → Upload files**, drop the file in, **Commit changes**.
3. A minute later the [Catalog](../../actions/workflows/catalog.yml) run has checked it and written `catalog.json`.
   A green tick: it is in the app within about ten minutes, with no app update. A red cross: open it to read what to put right;
   until then the app keeps the last good list.

The file's name is the name people see, the folder's name is its category.

| Folder | Files | Largest | Where in the app |
|---|---|---|---|
| `assets/stickers/<Category>/` | `.png` `.webp`, see-through background, square, 512 px | 5 MB | Stickers: each category is a pack |
| `assets/images/<Category>/` | `.jpg` `.png` `.webp` | 15 MB | Stock pictures |
| `assets/videos/<Category>/` | `.mp4` `.webm` | 60 MB | Stock videos |
| `assets/music/<Category>/` | `.m4a` `.mp3` `.ogg` `.wav` | 25 MB | Music |
| `assets/sfx/<Category>/` | the same | 5 MB | Sound effects |
| `assets/fonts/<Category>/` | `.ttf` `.otf` | 20 MB | Text fonts |
| `assets/filters/<Category>/` | `.json`: `{"look": "saturate(1.2) contrast(1.05)"}` | | Filters |
| `assets/seeds/<Category>/` | `.pine`, made by PineMaster's own program | 1 MB | Seed |
| `assets/templates/<Category>/<Name>/` | `template.json` `film.mp4` `music.m4a` `cover.jpg` | | Templates |
| `models/` | `.onnx` | 95 MB | AI models, not shown in the Store |

To change one, upload a file with the same name. To take one away, delete it; phones that have it keep it.

### More about an asset

A file beside it with `.json` added to its name, such as `Momo.png.json`. All of it is optional, except a font's licence:

```json
{"credit": "Who made it", "license": "CC0", "source": "https://…", "featured": true, "group": "display"}
```

`featured` puts it in the Store's banner. `group` is for fonts: `sans`, `serif`, `display`, `hand`, `ne`, `ar`, `ko`, `ja`, `zh-s` or `zh-t`.

### Seeds

A Seed is PineMaster's own kind of media: not a picture, video, sound or sticker, but something that grows over the video and
moves with its music. A `.pine` file is locked, and only PineMaster can open it. Everything else here is ordinary files.

## What must not be put here

Anyone can download everything in this repository. So: no PRO assets, nothing made by others without a licence that allows it,
no private photos, no keys or passwords.

## Check on a computer

```
pip install -r tools/requirements.txt
python tools/build_catalog.py --check
```

## Licences

The stickers, pictures, tunes, sounds, filters and templates here now were made for PineMaster. The words on stickers are drawn with
Anton, Pacifico and Bangers (SIL Open Font License).

`models/silueta.onnx` (Remove Background, 44 MB, SHA-256 `75da6c8d2f8096ec743d071951be73b4a8bc7b3e51d9a6625d63644f90ffeedb`)
is a smaller version of [U-2-Net](https://github.com/xuebinqin/U-2-Net) (Apache License 2.0), as published by
[rembg](https://github.com/danielgatis/rembg) (MIT License), unchanged. Both licences are in `models/`. The app has its address and SHA-256
fixed: do not move or change it, give another model a new name.
