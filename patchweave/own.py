"""What is particular to this program: its colours, its measures and its sentences. The names below are read by the files shared with the other programs of the series."""
ZOOM = .06, 3.1       # height of the picture, closest and farthest
VIEW = .80, 1.85, 1.       # 3D views before a garment is opened: height of the centre, height of the picture, size of the original compared with the result
BRUSHES = (); BRUSH = 3.; TOOLS = {}; TIME = 1., 1.       # no brush here
SHAPE_KEYS = True       # keep the spare vertices with which the game flattens a garment below another
PALETTE = ('#0e1a2b', '#1c293e', '#3c6eb7', '#92bcf9')       # window, fields, selection, outline of the boxes
BONES = 'c0201', 'c0201'       # replaced by the race of the garment
SAY = dict(       # sentences of the window that are not the same in every program
    setup='Put your own pictures on the garments of your mods. To show the garments in their real colours and to play animations, the program reads the files of the game. Nothing leaves your computer.',
    mods_folder='<b>Your Penumbra mod folder</b> (to open the mods already installed)',
    read_bodies='Save and continue',
    home='‹  Library',
    delete_pack='Delete the created pack…',
    delete_hint='Only the pack created by Patchweave. The original mod is never touched.',
    removed='The original mod and the packs already created stay on your computer.',
    trash='They go to the trash. The original mod, the project in this list and what is already installed in Penumbra are not touched.',
    textures='The real colours of the mod. The skin stays plain, and dyes are not shown.',
    start='Add a picture, then drag it on the garment.',
    no_projects='Your projects will appear here after your first picture.', resume='Resume a project', edit='{n} change', edits='{n} changes',
    advice='The pictures follow the fabric. Stop the animation to change them.',
    created='<b>{pack}</b> is ready.<br><br>1. Import it into Penumbra.<br>2. Enable it instead of the original mod, or give it a higher priority.<br>3. Choose the same options as before. Each picture has its own box in “Pictures”.<br><br>Try the outfit while moving.',
)
