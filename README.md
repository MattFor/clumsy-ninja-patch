# Clumsy Ninja Patch

[![CI](https://github.com/MattFor/clumsy-ninja-patch/actions/workflows/ci.yml/badge.svg)](https://github.com/MattFor/clumsy-ninja-patch/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Patches your own copy of Clumsy Ninja for Android: touch fixes, 60 or 120 frames per second, a free store and a save backup.

![Clumsy Ninja on an Android phone: the ninja with his name under the level bar, the name editor, the outfits, and the gem store](docs/images/showcase.png)

## Features

- Start a new game on Android 13 and later. Without the patch, the game asks for a storage permission that Android never grants.
- Fix the touch offset on a phone with a camera cutout. Without the patch a touch lands above the finger, more so near the bottom.
- Make the camera follow a finger. The game ignores a move shorter than 2% of the screen, so a drag moved the camera in jumps of up to 62 pixels.
- Start in about 3 seconds. A copy at 120 frames per second took a minute to load, and every start and return showed a black screen.
- Come back to the game without a loading screen. After a break of less than 30 minutes, the ninja goes on with what he was doing.
- Lift the limit of 30 frames per second. `--fps 60` and `--fps 120` change the fixed step of the engine in your copy of the package.
- Make the store free with `--free-store`. The game went offline in 2018, and its store refuses every purchase.
- Name the ninja with `--name-editor`. The game has an editor for the name, but no player can open it. The name appears under the level bar and replaces "You" on the belt screen.
- Back up and restore the save. Hold the icon of the game: "Back up save" writes one zip file, and "Restore save" puts it back, on another phone too.
- The tool refuses every other build of the game. It compares the hash of the game library before it changes a byte.
- It signs the result with a key of its own and keeps the key, so a later patched copy installs over the first.
- Measured on a Galaxy S24 Ultra with Android 17 and a 120 Hz display: 30 frames per second before the patch, 118 with `--fps 120`.

## Requirements

- Python 3, a JDK (`keytool`), the Android build-tools (`zipalign`, `apksigner`) and `adb`
- Your own copy of the game, installed on a 64-bit ARM phone with Android 8 or later

## Install

```sh
git clone https://github.com/MattFor/clumsy-ninja-patch
cd clumsy-ninja-patch
./install
```

`./install` links `clumsy-ninja-patch` into `~/.local/bin`. Keep the clone: the link points into it.

## Usage

```sh
adb shell pm path --user 0 com.naturalmotion.clumsyninja    # prints package:/data/app/…/base.apk
adb pull /data/app/…/base.apk
clumsy-ninja-patch base.apk patched.apk --fps 120 --free-store
```

> [!CAUTION]
> Android installs the patched copy only after you remove the original. That deletes the progress made so far.

Long play at 120 frames per second is not tested, and `--fps 60` is not measured on a device. The menus stay at 30 frames per second. `--name-editor` also needs the data file of the game. [docs/details.md](docs/details.md) has the install steps, the save backup, the name editor and how the patch works.

## Removal

```sh
./install --remove
```

This removes the link. The signing key stays in `~/.local/share/clumsy-ninja-patch`.

## License

MIT, see [LICENSE](LICENSE). By [MattFor](https://github.com/MattFor).
