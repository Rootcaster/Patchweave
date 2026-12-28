"""What an animation moves: the garments of the mod, with their own weights."""
import numpy as np


def worn(s, shape_name, X, quick):
    """{part: (points, names of the bones, weights)}, the skin, and whether this skin is the one of the pack."""
    k = s.T.src_view; return {p.id: (X[p.id], list(p.bone_weights), np.stack(list(p.bone_weights.values()), 1)) for p in s.T.part_list}, [(k['P'], k['T'], k['bone_names'], k['W'])] if len(k['P']) else [], True
