# Changelog

Notable changes of each published version, newest first. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the numbers follow [Semantic Versioning](https://semver.org/): new features raise the middle number, fixes raise the last one.

Patch notes in English, French and German: [releases](https://github.com/Rootcaster/Patchweave/releases).

## [Unreleased]

## [0.3.2] - 2026-12-30

### Fixed

- On Linux, the window stayed black under Wayland with an NVIDIA graphics card: the program now asks for desktop OpenGL, not OpenGL ES.
- On Linux, when the graphics driver refuses OpenGL 3.3, the program tries OpenGL 3.0, X11, then software drawing. If nothing works, a message says so.

## [0.3.1] - 2026-12-30

### Fixed

- Leaving the outfit page during an animation, to create a pack for example, no longer leaves the outfit frozen in its last pose.
- Models that hold two different addresses for their data are read like in the game, and no longer stop the program with an error (“index … is out of bounds”).

## [0.3.0] - 2026-12-29

### Added

- “Mirror to the other side”: the picture turned over on the other half of the body.
- Finish of a picture: fabric, matte embroidery, glossy vinyl, metallic.
- Open TexTools packs (`.ttmp2` and `.ttmp`), alone or in a `.zip`.
- “Open a mod folder…”.

### Fixed

- When the relief of the garment changes from one size to another, each size gets its own.
- Garments of the game whose path shares its index entry with another one (“type 27491”) are read correctly, without the peak of memory.
- Changing the language saves the open project first, then opens it again.

## [0.2.0] - 2026-12-29

### Added

- “Duplicate” next to each project: a second project with the same corrections, to try others without changing the first one.
- History, on the left of the workshop: click a step to go back to it, or to restore it.

### Fixed

- 3D preview: the textures taken from the game are found even when the game folder is not saved in the settings.

### Changed

- Animations go on while you change a picture.

## [0.1.0] - 2026-12-28

### Added

- First version: pictures (PNG, JPEG, WebP, BMP, GIF) on the garments of a Penumbra mod, for every size of the chosen body.
- Mods opened from a `.pmp`, a `.zip`, or directly from Penumbra.
- Pictures dragged, resized and turned on the garment, with settings for the edges, the opacity and the folds of the fabric.
- 3D preview with the real colours, comparison with the original and animations of the game.
- Pack with one box per picture in Penumbra; every option of the original mod is kept.

[Unreleased]: https://github.com/Rootcaster/Patchweave/compare/v0.3.2...HEAD
[0.3.2]: https://github.com/Rootcaster/Patchweave/releases/tag/v0.3.2
[0.3.1]: https://github.com/Rootcaster/Patchweave/releases/tag/v0.3.1
[0.3.0]: https://github.com/Rootcaster/Patchweave/releases/tag/v0.3.0
[0.2.0]: https://github.com/Rootcaster/Patchweave/releases/tag/v0.2.0
[0.1.0]: https://github.com/Rootcaster/Patchweave/releases/tag/v0.1.0
