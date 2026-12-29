"""One-page guide, in the order of the work."""
from .language import txt
GUIDE = (
    ('Which mod to open', 'Patchweave works on modded garments: a .pmp, .ttmp2 or .zip file, or a mod already installed in Penumbra. For a garment of the game, first fit it to your body with Gearweave, then open the pack it created.',
     'Choose the body you play with. The pictures are put on every size and every version of the garments made for it.'),
    ('Placing a picture', 'Add a PNG, JPEG, WebP, BMP or GIF file, or drop it into the window. A PNG keeps its transparent background; a JPEG is a full rectangle.',
     'Drag the picture on the garment with the left button. A corner changes its size, the round handle turns it. To turn the view, drag beside the picture; the wheel brings it closer.',
     'You can also click the fabric: the selected picture goes there.'),
    ('Settings of a picture', '“Folds of the fabric” sets how much of the ribs, seams and folds show through the picture. At 0 %, it looks smooth, like a print.',
     '“Sharp edges” suits logos and drawings. “Soft edges” keeps glows and blurred outlines, but may look wrong in front of water or some effects. A see-through picture always uses soft edges.',
     'If the picture also covers buttons, a strap or a collar, check “Only on the fabric under its centre”.'),
    ('Before creating the pack', 'Play an animation below the 3D view: the picture follows the fabric. On the left, look at the other sizes of the garment.',
     'The pack keeps every option of the original mod. In Penumbra, the group “Pictures” has one box per picture: uncheck it to hide the picture.'),
    ('Good to know', 'You can always <b>Undo</b>. Patchweave never changes the original mod and never replaces a pack. Your projects are saved by themselves.',
     'A picture has no dye: it keeps its own colours whatever the dye of the garment.',
     'The packs contain the files of the original mod: ask its author before sharing them.'))


def guide(): return '<h2>Patchweave</h2>' + ''.join('<h3>' + txt(t) + '</h3>' + ''.join('<p>' + txt(l) + '</p>' for l in lines) for t, *lines in GUIDE)
def about(): return ''.join('<p>' + txt(line) + '</p>' for line in ABOUT)


ABOUT = ('Your own pictures on the garments of your mods, for every size of your body.', 'Everything stays on your computer. Check the result in motion before using the pack.', 'Open source · MIT license')
