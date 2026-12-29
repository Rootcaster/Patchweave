"""Check that every displayed text exists in French and German, with the same {…} fields. python check_texts.py"""
import ast, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from patchweave import bodies, help_text, material, motion, own, pack, phrases, project, tools
from patchweave.texts import TEXTS


def used_texts():
    r = {}
    for f in sorted((Path(__file__).parent / 'patchweave').glob('*.py')):
        if f.name == 'texts.py': continue
        for n in ast.walk(ast.parse(f.read_text(encoding='utf-8'))):
            if not isinstance(n, ast.Call): continue
            title = getattr(n.func, 'id', getattr(n.func, 'attr', ''))
            if title in ('txt', 'label', 'make_button', 'slider', 'ch', 'run_job', 'show_outfit', 'line'):
                for a in [*n.args, *[k.value for k in n.keywords if k.arg == 'help_text']]:
                    for c in ([a.body, a.orelse] if isinstance(a, ast.IfExp) else [a]):
                        if isinstance(c, ast.Constant) and isinstance(c.value, str) and (title == 'txt' or len(c.value) > 2): r.setdefault(c.value, f.name)
    for l in (own.SAY.values(), phrases.PHRASES, pack.NAMES.values(), bodies.RACES.values(), tools.DONE.values(), [t for _, t, *_ in material.FINISHES], help_text.ABOUT, [x for g in help_text.GUIDE for x in g], ('Front', 'Back', 'Side', 'Other side', 'Left', 'Up', 'Down', 'Right', 'Another picture, at the same place', 'The same picture on the other half of the body, for example on both sleeves', 'The picture mirrored on the other half of the body, for wings or symmetrical patterns', 'Above the other pictures', 'Replace…', 'Rename', 'Duplicate', 'Copy to the other side', 'Mirror to the other side', 'Bring to front', 'Remove'), [m[0] for m in motion.MOVES]): [r.setdefault(x, 'tables') for x in l]
    [r.pop(x, None) for x in ('Patchweave', 'eyebrow', 'phrase', 'brand', 'body_name', 'warn', 'size', 'angle', 'opacity', 'folds', 'dimension')]
    return r


if __name__ == '__main__':
    k = used_texts(); missing = [x for x in k if x not in TEXTS]; placeholders = lambda t: sorted(re.findall(r'\{(\w*)\}', t)); tags = lambda t: sorted(re.findall(r'</?\w+>', t))
    for x in missing: print('MISSING', k[x], repr(x))
    wrong = [x for x, v in TEXTS.items() if any(placeholders(x) != placeholders(t) or tags(x) != tags(t) or not t.strip() for t in v)]; too_much = [x for x in TEXTS if x not in k]
    for x in wrong: print('FIELDS', repr(x))
    for x in too_much: print('UNUSED', repr(x))
    print(len(k), 'texts,', len(missing), 'missing,', len(wrong), 'inconsistent'); sys.exit(bool(missing or wrong))
