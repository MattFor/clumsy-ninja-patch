# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- A new signing key is readable by your user alone.

## [1.2.0] - 02:05 CET 20-12-2026

### Fixed

- A copy made with `--fps` loaded slowly, up to a minute at 120 frames per second. It now starts in about 3 seconds.
- A return to the game no longer freezes the screen and then shows a black screen for a second.

### Changed

- Every patched copy shows the game sooner after a tap on the icon: half a second of black instead of three.

## [1.1.0] - 23:05 CET 19-12-2026

### Added

- Every patched copy comes back from the home screen without a loading screen after a break of less than 30 minutes.

## [1.0.0] - 21:48 CET 19-12-2026

### Added

- `clumsy-ninja-patch` patches your own copy of Clumsy Ninja 1.33.5 for Android and signs the result with a key that it keeps.
- Every patched copy has a touch fix for phones with a camera cutout: a touch lands under the finger.
- Every patched copy moves the camera with the finger on every frame, not in jumps.
- `--free-store` makes every purchase in the store free.
- `--fps 60` and `--fps 120` lift the limit of 30 frames per second.
- `--debuggable` lets `adb backup` copy the save.
- POSIX `install` script.

[1.2.0]: https://github.com/MattFor/clumsy-ninja-patch/releases/tag/v1.2.0
[1.1.0]: https://github.com/MattFor/clumsy-ninja-patch/releases/tag/v1.1.0
[1.0.0]: https://github.com/MattFor/clumsy-ninja-patch/releases/tag/v1.0.0
