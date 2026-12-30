# PineMaster Asset

Files that the PineMaster video editor downloads when they are first needed.

| File | Used for | Size | SHA-256 |
|---|---|---|---|
| `models/silueta.onnx` | Remove Background | 44 MB | `75da6c8d2f8096ec743d071951be73b4a8bc7b3e51d9a6625d63644f90ffeedb` |

`silueta.onnx` is a smaller version of [U-2-Net](https://github.com/xuebinqin/U-2-Net) (Apache License 2.0), as published by [rembg](https://github.com/danielgatis/rembg) (MIT License). It is unchanged. Both licences are in `models/`.

The app checks the SHA-256 of what it downloads. Give a changed model a new file name.
