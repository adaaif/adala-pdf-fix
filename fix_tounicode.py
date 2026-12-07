#!/usr/bin/env python3
"""Vérifie et répare le texte qu'on copie d'un PDF arabe dont le « لا » sort retourné (« الطالق » pour « الطلاق »).

    pip install pikepdf
    python3 fix_tounicode.py --verifier fichier.pdf [autre.pdf dossier/ ...]
    python3 fix_tounicode.py entree.pdf sortie.pdf
    python3 fix_tounicode.py --dossier entree/ sortie/

Word écrit une ligne arabe glyphe par glyphe, dans l'ordre où l'œil la voit, et relie un glyphe qui dessine deux
lettres (le lam-alif) à ses deux lettres dans l'ordre de lecture. Les programmes qui copient le texte retournent la
ligne lettre par lettre pour la remettre dans l'ordre : la paire en sort retournée.

Ce script écrit la paire dans l'autre sens dans les tables ToUnicode du fichier. La page est dessinée comme avant,
aucun glyphe ne bouge : seul change ce que rendent une copie ou une recherche. Un fichier déjà réparé est reconnu
et laissé tel quel.

--verifier sort avec le code 1 si un fichier au moins est à réparer : on peut en faire la dernière étape avant
de publier un fichier.

Pas essayé avec Adobe Reader : à vérifier sur une copie avant de l'adopter.

3adala.com, 2026. Licence MIT.
"""
import re
import shutil
import sys
from pathlib import Path

HEX = re.compile(rb'<([0-9A-Fa-f]+)>')
LAM = 0x0644
ALIFS = {0x0622, 0x0623, 0x0625, 0x0627, 0x0671}


def arabic(unit):
    return 0x0600 <= unit <= 0x06FF or 0xFB50 <= unit <= 0xFDFF or 0xFE70 <= unit <= 0xFEFF


def units(text):
    return [int(text[i:i + 4], 16) for i in range(0, len(text), 4)]


def written(values):
    return b''.join(b'%04X' % value for value in values)


def turned(text):
    """Les lettres d'un glyphe dans l'autre sens, s'il en dessine plusieurs et qu'elles sont toutes arabes."""
    values = units(text)
    if len(values) < 2 or not all(arabic(value) for value in values):
        return None
    return written(reversed(values))


def targets(cmap):
    """Ce que chaque ligne d'une table ToUnicode donne à ses glyphes."""
    for block in re.findall(rb'beginbfchar(.*?)endbfchar', cmap, flags=re.S):
        for line in block.split(b'\n'):
            found = HEX.findall(line)
            if len(found) == 2:
                yield found[1]
    for block in re.findall(rb'beginbfrange(.*?)endbfrange', cmap, flags=re.S):
        for line in block.split(b'\n'):
            found = HEX.findall(line)
            if len(found) >= 3:
                yield from found[2:]


def direction(cmap):
    """Combien de lam-alif la table écrit dans l'ordre de lecture (à réparer), et combien dans l'autre (réparés)."""
    reading = done = 0
    for text in targets(cmap):
        if len(text) % 4 or len(text) != 8:
            continue
        first, second = units(text)
        if first == LAM and second in ALIFS:
            reading += 1
        elif first in ALIFS and second == LAM:
            done += 1
    return reading, done


def fix(cmap):
    count = 0

    def chars(block):
        nonlocal count
        lines = []
        for line in block.group(2).split(b'\n'):
            found = HEX.findall(line)
            if len(found) == 2 and (new := turned(found[1])):
                line = b'<' + found[0] + b'> <' + new + b'>'
                count += 1
            lines.append(line)
        return block.group(1) + b'\n'.join(lines) + block.group(3)

    def ranges(block):
        nonlocal count
        lines = []
        for line in block.group(2).split(b'\n'):
            found = HEX.findall(line)
            if b'[' in line and len(found) >= 3:
                new = [turned(text) or text for text in found[2:]]
                if new != found[2:]:
                    count += sum(a != b for a, b in zip(new, found[2:]))
                    line = b'<' + found[0] + b'> <' + found[1] + b'> [' + b' '.join(b'<' + t + b'>' for t in new) + b']'
            elif len(found) == 3 and turned(found[2]):
                low, high, first = int(found[0], 16), int(found[1], 16), units(found[2])
                each = [b'<' + written(reversed(first[:-1] + [first[-1] + k])) + b'>' for k in range(high - low + 1)]
                line = b'<' + found[0] + b'> <' + found[1] + b'> [' + b' '.join(each) + b']'
                count += len(each)
            lines.append(line)
        return block.group(1) + b'\n'.join(lines) + block.group(3)

    cmap = re.sub(rb'(beginbfchar)(.*?)(endbfchar)', chars, cmap, flags=re.S)
    cmap = re.sub(rb'(beginbfrange)(.*?)(endbfrange)', ranges, cmap, flags=re.S)
    return cmap, count


def tables(pdf):
    """Les tables ToUnicode des polices du fichier, chacune une fois."""
    import pikepdf
    seen = set()
    for obj in pdf.objects:
        if not isinstance(obj, pikepdf.Dictionary) or obj.get('/Type') != '/Font':
            continue
        table = obj.get('/ToUnicode')
        if table is None or table.objgen in seen:
            continue
        seen.add(table.objgen)
        yield table


TO_REPAIR, REPAIRED, NOTHING, MIXED = 'à réparer', 'déjà dans le bon sens', 'rien à réparer', 'deux sens dans le même fichier'


def state(pdf):
    """L'état d'un fichier ouvert, et le nombre de lam-alif qui le disent."""
    reading = done = 0
    for table in tables(pdf):
        a, b = direction(table.read_bytes())
        reading, done = reading + a, done + b
    if reading and done:
        return MIXED, reading + done
    if reading:
        return TO_REPAIR, reading
    return (REPAIRED, done) if done else (NOTHING, 0)


def check(source):
    import pikepdf
    with pikepdf.open(source) as pdf:
        return state(pdf)


def repair(source, target):
    """Écrit le fichier réparé. Rend l'état trouvé et le nombre de glyphes changés (0 si rien n'a été écrit)."""
    import pikepdf
    with pikepdf.open(source) as pdf:
        found, _ = state(pdf)
        if found != TO_REPAIR:
            return found, 0
        total = 0
        for table in tables(pdf):
            new, count = fix(table.read_bytes())
            if count:
                table.write(new)
                total += count
        pdf.save(target)
    return found, total


def files(paths):
    for path in map(Path, paths):
        yield from sorted(path.rglob('*.pdf')) if path.is_dir() else [path]


def main(args):
    if args[:1] == ['--verifier'] and len(args) > 1:
        bad = 0
        for path in files(args[1:]):
            found, count = check(path)
            bad += found in (TO_REPAIR, MIXED)
            print(f'{path}: {found}' + (f' ({count} lam-alif)' if count else ''))
        return 1 if bad else 0
    if args[:1] == ['--dossier'] and len(args) == 3:
        source, target = Path(args[1]), Path(args[2])
        if target.resolve() == source.resolve():
            sys.exit('Le dossier de sortie doit être un autre dossier : les originaux ne sont jamais écrasés.')
        for path in files([source]):
            out = target / path.relative_to(source)
            out.parent.mkdir(parents=True, exist_ok=True)
            found, count = repair(path, out)
            if not count:
                shutil.copyfile(path, out)                # le dossier de sortie est complet
            print(f'{path}: ' + (f'{count} glyphes remis dans le bon sens' if count else f'{found}, copié tel quel'))
        return 0
    if len(args) == 2 and not args[0].startswith('--'):
        if Path(args[0]).resolve() == Path(args[1]).resolve():
            sys.exit('Le fichier de sortie doit être un autre fichier : l’original n’est jamais écrasé.')
        found, count = repair(args[0], args[1])
        print(f'{args[0]}: ' + (f'{count} glyphes remis dans le bon sens' if count else f'{found}, rien écrit'))
        return 0
    sys.exit(__doc__)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
