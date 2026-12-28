"""Which body a variant of a mod is made for, read from its name. Nothing has to be installed: the pictures follow the garment of the mod."""
import re
from pathlib import Path
from . import config
from .language import txt
PLACES = 'met', 'top', 'glv', 'dwn', 'sho'; JEWELS = 'ear', 'nek', 'wrs', 'ril', 'rir'
RACES = {'0201': 'Women', '0101': 'Men', '1201': 'Lalafell women', '1101': 'Lalafell men', '0401': 'Highlander women', '0301': 'Highlander men', '0601': 'Elezen women', '0501': 'Elezen men', '0801': 'Miqo’te women', '0701': 'Miqo’te men', '1001': 'Roegadyn women', '0901': 'Roegadyn men', '1401': 'Au Ra women', '1301': 'Au Ra men', '1601': 'Hrothgar women', '1501': 'Hrothgar men', '1801': 'Viera women', '1701': 'Viera men'}
def kind(race): return 'lala' if race[:2] in ('11', '12') else 'woman' if int(race[:2]) % 2 == 0 else 'man'
# name, pattern (on the name in lower case, + and _ replaced by a space). An edit often carries the name of its base too: the first that matches wins
WOMEN = [(n, re.compile(p)) for n, p in (
    ('Lux+ Redux', r'\blux\s+redux'), ('Gersimi', r'\bgersimi\b'), ('LavaBod+', r'lava ?bod|\blava\b|\bla ?rue\b|lavarue|\bomoi\b'), ('Neolithe', r'neolith|neobelly'), ('Muse+', r'\bmuse\b'), ('Dionys', r'\bdionys\b'), ('Tokki', r'\btokki\b'), ('Kräuter', r'kr(ä|a|ae)uter'), ('Lithe+', r'\blithe\b'), ('Bibo+ Nymph', r'\bnymph\b'), ('Bibo+ Yara', r'\byara\b'), ("Wren's Body", r'\bwren'), ('KT+', r'\bkt (body|\W|$)'), ('Yet Another Masc', r'yet another masc|\bya masc\b'), ('TBSE-F', r'\btbse ?-? ?f\b|body se ?-? ?f\b'),
    ('Rox+', r'\brox\b|\bbimbo\b'), ('Citrus+', r'\bcitrus\b'), ('Rosaline', r'\brosaline\b'), ('Rosehip+', r'\brosehip'), ('Uranus Redux', r'\buranus ?re'), ('Uranus', r'\buranus\b|\bjupiter\b'), ('Bibo+ Plush', r'\bplush\b'), ('Bacchante', r'\bbacchante\b'), ('Jupiteresque', r'jupiteresque'), ('Lux+', r'\blux\b'), ('Grande+', r'\bgrande\b'), ('Rue-B', r'\brue ?- ?b\b'), ('Yet Another Rue+', r'yet another rue'), ('Yet Another Belly', r'yet another belly'), ('Yet Another Trickle+', r'yet another trickle'), ('Yet Another Titty', r'yet another titty'), ('Sagii+', r'\bsagii'), ('Dewdrop', r'\bdewdrop\b'), ('Gaia', r'\bgaia\b'),
    ('Mibo+', r'\bmibo\b'), ('Pythia 3', r'\bpythia\b'), ('Tight & Firm 3', r'tight ?(&|and|n) ?firm|\btf ?3\b|\btnf\b|\bt&f'), ('Freyja', r'\bfreyja\b'), ('AB Body', r'\bab body\b'), ('Eve', r'\beve\b'), ('UNF3', r'\bunf ?3\b'), ('Rue+', r'\brue\b|exqbrue'), ('YAB+', r'yet another body|\byab\b'), ('Tre+', r'\btre\b'), ('Bibo+', r'\bbibo\b'))]
MEN = [(n, re.compile(p)) for n, p in (('TBSE-X', r'\btbse ?-? ?x\b'), ('TBSE-Z', r'\btbse ?-? ?z\b'), ('TBSE-H', r'\btbse ?-? ?h\b'), ('TBSE-T', r'\btbse ?-? ?t\b'), ('HR3', r'\bhr ?3\b'), ('TBSE+', r'\btbse\b|the body se'), ('Otopop', r'\botopop\b'))]
LALAFELL = [(n, re.compile(p)) for n, p in (('FluxHD2', r'\bflux ?(hd)? ?2?\b|fluxhd2?'), ('Otopop', r'\botopop\b'), ('Lala Bibo', r'\bbibo\b'))]


def families_in(name, race):
    """Every known body named in this text. “YAB+ & Rue+ L” is made for both; “LaRue” is only one of them."""
    known = dict(woman=WOMEN, man=MEN, lala=LALAFELL)[kind(race)]; whole = name.lower().replace('_', ' ')
    if any(n == 'Tight & Firm 3' and p.search(whole) for n, p in known): return {'Tight & Firm 3'}
    return {f for piece in re.split(r'[&/,|;]|\band\b|\+\s+(?=\w)', whole) if (f := next((n for n, p in known if p.search(piece.replace('+', ' '))), None))}


def label_of(body, races=()):
    """Name shown for (race, body). races: those for which the mod has models; without one for the women, the game dresses every Lalafell with the other."""
    race, family = body; name = txt('Lalafell' if race == '1101' and '1201' not in races and races else RACES[race]); return f'{family} · {name}' if family else name


def ready(): return bool(config.read_data().get('game_dir'))
def run_setup(mods, game_dir, say=print):
    if not (Path(game_dir or '-') / 'game/sqpack/ffxiv').is_dir(): raise ValueError(txt('The game folder is not the right one. Choose the folder that contains “game” and “boot”.'))
    if mods and not Path(mods).is_dir(): raise ValueError(txt('This folder does not exist: {folder}', folder=mods))
    return 0


def menu_order(names): return list(names)
