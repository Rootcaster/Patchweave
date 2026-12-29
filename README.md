<p align="center"><img src="patchweave/patchweave.svg" width="96" alt=""></p>

# Patchweave

**English** · [Français](README.fr.md) · [Deutsch](README.de.md)

[Website](https://rootcaster.github.io/Patchweave/) · [Download](https://github.com/Rootcaster/Patchweave/releases)

Patchweave puts **your own pictures on the clothes of your Final Fantasy XIV mods**: a logo on a shirt, a drawing on a sleeve, a patch on a jacket. Give it a picture file, drag it on the garment, and it creates a new Penumbra pack (`.pmp`) with every size of your body. You do not need Blender or any 3D knowledge.

> [!WARNING]
> **Still in development, with bugs.** Look at the result in motion before using it.
>
> If a picture looks wrong, [send me the link to the mod](https://github.com/Rootcaster/Patchweave/issues/new?template=mod.yml). Give the link to its page, not the file.

## What you need

- Final Fantasy XIV and [Penumbra](https://github.com/xivdev/Penumbra).
- A **modded garment**: a `.pmp`, `.ttmp2` or `.zip` file, or a mod already installed in Penumbra. To decorate a garment of the game, first fit it to your body with [Gearweave](https://github.com/Rootcaster/Gearweave), then open the pack it created.
- A picture: PNG, JPEG, WebP, BMP or GIF. A PNG keeps its transparent background; a JPEG is a full rectangle.

Patchweave contains no mod, no body and no game file.

## Install

Download the latest version from the [releases page](https://github.com/Rootcaster/Patchweave/releases/latest):

| System | File |
|---|---|
| Windows | `Patchweave.exe` |
| Linux | `Patchweave-x86_64.AppImage` or `Patchweave.flatpak` |

The Windows program is not signed, so SmartScreen may warn you.

## Put a picture on a garment

1. **First start.** Check the two folders Patchweave found: your Penumbra mods and the game.
2. **Open a mod**, then choose the body you play with. Only the bodies of that mod are offered.
3. **Choose the garment.**
4. **Add a picture**, or drop the file into the window. Drag it on the garment. A corner changes its size, the round handle turns it, and a click on the fabric moves it there.
5. **Look at it** from every side, on the other sizes, and with an animation.
6. **Export the pack** and import it into Penumbra. Enable it instead of the original mod, or give it a higher priority.

In Penumbra, the group **Pictures** has one box per picture. The other options of the mod are still there.

## Settings of a picture

- **Size** from 1 to 80 cm, rotation, opacity, mirror.
- **Finish**: fabric, matte embroidery, glossy vinyl or metallic.
- **Folds of the fabric**: how much of the ribs, seams and folds show through. At 0 %, the picture looks smooth, like a print.
- **Sharp edges** suit logos and drawings. **Soft edges** keep glows and blurred outlines, but may look wrong in front of water or some effects.
- **Only on the fabric under its centre**: leaves buttons, straps and collars alone.
- Duplicate a picture, copy it to the other side, as it is or mirrored, or put it in front of the others. A project holds up to 24 pictures.

You can undo everything, and your projects are saved by themselves.

## Limits

- One body at a time, with all its sizes.
- A picture has no dye: it keeps its own colours whatever the dye of the garment.
- Near a sleeve, a picture may run from the body onto the sleeve if both are the same fabric. Make it smaller or move it.
- The game limits the number of materials of a garment. If there are too many pictures on it, Patchweave tells you.
- A pack made by Patchweave can be opened again, but its pictures can only be changed in the project they come from.
- The extra settings of TexTools mods (`.meta` files in a `.ttmp2`) are not kept. If something is missing, import the mod into Penumbra and open it from there.

The original mod is never changed, and an existing pack is never overwritten. Everything runs on your computer. None of your files leave it. Once a day, Patchweave asks GitHub whether there is a new version: you can turn this off in the settings. The Flatpak has no internet access, so it never asks.

## Run from source

Python 3.12 or newer:

```bash
pip install -r requirements.txt
python -m patchweave
```

What changed in each version: [CHANGELOG.md](CHANGELOG.md).

## Respect the authors

The pack contains the files of the original mod. Keep it for yourself, unless its author allows sharing. The same goes for the pictures: use your own, or those you are allowed to use.

## Transparency

Patchweave is made by vibe coding, with Claude and Codex.

## Licence

[MIT](LICENSE), © 2026 RootCaster. Python, NumPy, PyOpenGL, Pillow and Qt for Python (LGPL) each have their own licence.

Fan project, not affiliated with Square Enix, Penumbra or the authors of the mods. FINAL FANTASY XIV © SQUARE ENIX.
